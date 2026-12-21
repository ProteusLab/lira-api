"""Vector statement semantics through execution and immutable values."""
from types import SimpleNamespace
import unittest

from lira import ir
from lira.arch import Operation

from lira_interp.context import Context, State
from lira_interp.execute import execute
from lira_interp.utils.value import BV, Value
import lira_interp.statements.vectors


def value(width, *lanes):
    return Value(width, tuple(BV(width, lane) for lane in lanes))


def stmt(kind, spec, inputs=(), outputs=(), shape=1):
    return ir.Statement(ir.Shape(shape, None), [name for name, _ in outputs],
                        [width for _, width in outputs], kind, spec, list(inputs))


def sequence(inputs, body, outputs):
    return ir.StatementSeq([
        *[stmt("input", str(i), outputs=[(name, width)], shape=lanes)
          for i, (name, width, lanes) in enumerate(inputs)],
        *body,
        *[stmt("output", str(i), [name]) for i, name in enumerate(outputs)],
    ])


def accumulator_context():
    body = sequence([("a", 8, 1), ("b", 8, 1), ("x", 8, 1)], [
        stmt("op.g", "add", ["a", "x"], [("next_a", 8)]),
        stmt("op.g", "add", ["b", "x"], [("next_b", 8)]),
        stmt("op.g", "xor", ["next_a", "next_b"], [("emitted", 8)]),
    ], ["next_a", "next_b", "emitted"])
    op = Operation("accumulate", [], [8, 8, 8], [8, 8, 8], semantic_func="step")
    return SimpleNamespace(dyn_consts={}, ops={"accumulate": op}, snippets={"step": body})


class VectorStatements(unittest.TestCase):
    def test_reshape_chain_preserves_sources(self):
        source = value(8, 1, 2, 3)
        seq = sequence([("scalar", 8, 1), ("source", 8, 3)], [
            stmt("broadcast", "_", ["scalar"], [("broadcasted", 8)], 4),
            stmt("extract_first", "_", ["source"], [("first", 8)], 2),
            stmt("extend_zero", "_", ["first"], [("zero", 8)], 4),
            stmt("extend_ones", "_", ["first"], [("ones", 8)], 4),
        ], ["broadcasted", "first", "zero", "ones", "source"])
        arguments = [value(8, 7), source]
        state = State()
        outputs = execute(Context({}), state, seq, arguments)
        self.assertEqual(outputs, [value(8, 7, 7, 7, 7), value(8, 1, 2),
                                   value(8, 1, 2, 0, 0), value(8, 1, 2, 255, 255), source])
        self.assertEqual(source, value(8, 1, 2, 3))

    def test_index_stride_and_modular_width(self):
        seq = sequence([], [stmt("index", "3", outputs=[("indices", 2)], shape=6)], ["indices"])
        state = State()
        outputs = execute(Context({}), state, seq)
        self.assertEqual(outputs[0], value(2, 0, 3, 2, 1, 0, 3))
        seq.stmts[0].specifier = "0"
        self.assertEqual(execute(Context({}), state, seq)[0], value(2, 0, 0, 0, 0, 0, 0))
        for stride in ("-1", "_"):
            with self.subTest(stride=stride), self.assertRaises(ValueError):
                execute(Context({}), State(), sequence([], [
                    stmt("index", stride, outputs=[("indices", 8)], shape=4)], ["indices"]))

    def test_gather_defaults_and_cvi_last_enabled_write(self):
        base = value(8, 10, 20, 30)
        seq = sequence([("base", 8, 3), ("idx", 8, 5), ("defaults", 8, 5),
                        ("enabled", 1, 5), ("updates", 8, 5)], [
            stmt("gather", "_", ["base", "idx", "defaults"], [("picked", 8)], 5),
            stmt("cvi", "_", ["base", "enabled", "updates", "idx"], [("changed", 8)], 3),
        ], ["picked", "changed", "base"])
        arguments = [
            base, value(8, 2, 3, 2, 0, 1), value(8, 90, 91, 92, 93, 94),
            value(1, 1, 1, 1, 0, 1), value(8, 50, 51, 52, 53, 54),
        ]
        state = State()
        outputs = execute(Context({}), state, seq, arguments)
        self.assertEqual(outputs[0], value(8, 30, 91, 30, 10, 20))
        self.assertEqual(outputs[1], value(8, 10, 54, 52))
        self.assertEqual(outputs[2], base)
        self.assertEqual(base, value(8, 10, 20, 30))

    def test_fold_and_scan_multiple_accumulators_with_inner_shape(self):
        seq = sequence([("a", 8, 2), ("b", 8, 2), ("x", 8, 6)], [
            stmt("fold.op", "accumulate", ["a", "b", "x"], [("final_a", 8), ("final_b", 8)], 2),
            stmt("scan.op", "accumulate", ["a", "b", "x"], [("emitted", 8)], 6),
        ], ["final_a", "final_b", "emitted", "a"])
        initial = value(8, 0, 10)
        arguments = [
            initial, value(8, 100, 200), value(8, 1, 2, 3, 4, 5, 6),
        ]
        state = State()
        outputs = execute(accumulator_context(), state, seq, arguments)
        self.assertEqual(outputs[0], value(8, 9, 22))
        self.assertEqual(outputs[1], value(8, 109, 212))
        self.assertEqual(outputs[2], value(8, 1 ^ 101, 12 ^ 202, 4 ^ 104,
                                                16 ^ 206, 9 ^ 109, 22 ^ 212))
        self.assertEqual(outputs[3], initial)

    def test_empty_vectors_are_rejected(self):
        with self.assertRaises(ValueError):
            value(8)
        for kind, outputs, shape in [
            ("fold.op", [("a_out", 8), ("b_out", 8)], 2),
            ("scan.op", [("emitted", 8)], 4),
        ]:
            seq = sequence([("a", 8, 2), ("b", 8, 2), ("x", 8, 0)], [
                stmt(kind, "accumulate", ["a", "b", "x"], outputs, shape),
            ], [])
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                execute(accumulator_context(), State(), seq, [value(8, 0, 0), value(8, 0, 0)])
        with self.assertRaises(ValueError):
            execute(Context({"VL": BV(8, 0)}), State(), ir.StatementSeq([
                ir.Statement(ir.Shape(1, "VL"), ["x"], [8], "input", "0", []),
            ]))

    def test_native_fold_and_wrapping_state(self):
        ctx = SimpleNamespace(dyn_consts={}, ops={"add8": Operation("add8", [], [8, 8], [8], semantic_base="add")}, snippets={})
        seq = sequence([("initial", 8, 1), ("x", 8, 3)], [
            stmt("fold.op", "add8", ["initial", "x"], [("sum", 8)]),
        ], ["sum"])
        arguments = [value(8, 250), value(8, 1, 2, 4)]
        state = State()
        outputs = execute(ctx, state, seq, arguments)
        self.assertEqual(outputs[0], value(8, 1))

    def test_invalid_vector_signatures_fail_at_initialization(self):
        cases = [
            ([('x', 8, 2)], stmt('broadcast', '_', ['x'], [('r', 8)], 3)),
            ([('x', 8, 2)], stmt('extract_first', '_', ['x'], [('r', 8)], 3)),
            ([('x', 8, 3)], stmt('extend_zero', '_', ['x'], [('r', 8)], 2)),
            ([('x', 8, 1)], stmt('extend_ones', '_', ['x'], [('r', 16)], 2)),
            ([('a', 8, 2), ('i', 8, 2), ('d', 16, 2)],
             stmt('gather', '_', ['a', 'i', 'd'], [('r', 8)], 2)),
            ([('a', 8, 2), ('c', 8, 2), ('v', 8, 2), ('i', 8, 2)],
             stmt('cvi', '_', ['a', 'c', 'v', 'i'], [('r', 8)], 2)),
            ([('a', 8, 2), ('c', 1, 2), ('v', 16, 2), ('i', 8, 2)],
             stmt('cvi', '_', ['a', 'c', 'v', 'i'], [('r', 8)], 2)),
            ([('a', 8, 2), ('b', 8, 2), ('x', 8, 5)],
             stmt('fold.op', 'accumulate', ['a', 'b', 'x'], [('r', 8), ('s', 8)], 2)),
            ([('a', 8, 2), ('b', 8, 1), ('x', 8, 6)],
             stmt('scan.op', 'accumulate', ['a', 'b', 'x'], [('r', 8)], 6)),
            ([('a', 8, 0), ('b', 8, 0), ('x', 8, 6)],
             stmt('fold.op', 'accumulate', ['a', 'b', 'x'], [('r', 8), ('s', 8)], 0)),
        ]
        for inputs, raw in cases:
            with self.subTest(kind=raw.kind, inputs=inputs), self.assertRaises(ValueError):
                arguments = [value(width, *([0] * lanes)) for _, width, lanes in inputs]
                state = State()
                execute(accumulator_context(), state, sequence(inputs, [raw], []), arguments)


if __name__ == "__main__":
    unittest.main()
