"""Functional checks for the alternative interpreter; run with the LIRA venv."""
from types import SimpleNamespace
import unittest

from lira import ir
from lira.arch import Operation

from lira_interp.context import Context, State
from lira_interp.execute import execute
from lira_interp.stmt import Statement, register
from lira_interp.utils.value import BV, Value

import lira_interp.statements.op
import lira_interp.tools.formatter
from lira_interp.statements.env import EnvironmentFunction


def value(width, *lanes):
    return Value(width, tuple(BV.from_int(lane & ((1 << width) - 1), width) for lane in lanes))


def stmt(kind, spec, inputs=(), outputs=(), shape=1, mult=None):
    return ir.Statement(ir.Shape(shape, mult), [name for name, _ in outputs],
                        [width for _, width in outputs], kind, spec, list(inputs))


def operation_sequence(name, widths, output_width, shape=1, kind="op.g"):
    return ir.StatementSeq([
        *[stmt("input", str(i), outputs=[(f"a{i}", width)], shape=shape)
          for i, width in enumerate(widths)],
        stmt(kind, name, [f"a{i}" for i in range(len(widths))], [("r", output_width)], shape),
        stmt("output", "_", ["r"]),
    ])


class InterpreterIntegration(unittest.TestCase):
    def test_vector_execution_with_dynamic_shape(self):
        seq = operation_sequence("add", [8, 8], 8)
        for raw in seq.stmts[:-1]:
            raw.shape = ir.Shape(2, "VL")
        ctx = Context({"VL": BV(8, 2)})
        for left, right, expected in [((255, 1, 2, 3), (2, 3, 4, 5), (1, 4, 6, 8)),
                                      ((0, 0, 0, 0), (9, 8, 7, 6), (9, 8, 7, 6))]:
            arguments = [value(8, *left), value(8, *right)]
            state = State()
            outputs = execute(ctx, state, seq, arguments)
            self.assertEqual(outputs[0], value(8, *expected))

    def test_explicit_input_bounds(self):
        for invalid in (-1, 256):
            with self.assertRaises(ValueError):
                BV.from_int(invalid, 8)

    def test_native_edge_cases(self):
        cases = [
            ("div_s", [8, 8, 8], [-7, 3, 99], 8, -2),
            ("div_s", [8, 8, 8], [-128, -1, 99], 8, -128),
            ("div_u", [8, 8, 8], [12, 0, 99], 8, 99),
            ("rem_s", [8, 8], [-7, 3], 8, -1),
            ("rem_s", [8, 8], [-7, 0], 8, -7),
            ("lsl", [8, 8], [1, 255], 8, 0),
            ("lsr", [8, 8], [255, 255], 8, 0),
            ("asr", [8, 8], [-128, 255], 8, -1),
            ("rol", [8, 8], [129, 8], 8, 129),
            ("ror", [8, 8], [129, 1], 8, 192),
            ("insert", [8, 4, 8], [255, 0, 4], 8, 15),
            ("insert", [8, 4, 8], [1, 15, 255], 8, 1),
            ("orr_shifted", [8, 4, 8], [1, 15, 4], 8, 241),
            ("concat_hi_lo", [4, 8], [10, 188], 12, 2748),
            ("extract", [16, 16], [0xABCD, 4], 8, 0xBC),
            ("extend_sign", [8], [-1], 32, -1),
            ("extend_sign", [8], [-1], 8, -1),
            ("extend_zero", [8], [255], 8, 255),
            ("select", [1, 8, 8], [0, 2, 3], 8, 3),
            ("add_s_overflow", [8, 8], [127, 1], 1, 1),
            ("add_u_overflow", [8, 8], [255, 1], 1, 1),
            ("sub_s_overflow", [8, 8], [-128, 1], 1, 1),
            ("sub_u_overflow", [8, 8], [0, 1], 1, 1),
            ("cnt", [8], [255], 8, 8),
            ("clz", [8], [0], 8, 8),
            ("ctz", [8], [0], 8, 8),
            ("rev", [8], [128], 8, 1),
        ]
        for name, widths, args, out, expected in cases:
            with self.subTest(operation=name, args=args):
                arguments = [value(width, arg) for width, arg in zip(widths, args)]
                state = State()
                outputs = execute(Context({}), state, operation_sequence(name, widths, out), arguments)
                self.assertEqual(outputs[0], value(out, expected))

    def test_pure_operation_snippet_and_capability_rejection(self):
        snippet = operation_sequence("xor", [8, 8], 8)
        ctx = SimpleNamespace(dyn_consts={},
                              ops={"custom": Operation("custom", [], [8, 8], [8],
                                                       semantic_func="body")},
                              snippets={"body": snippet},
                              envs={"effect": EnvironmentFunction((), (), lambda state, args: [])})
        seq = operation_sequence("custom", [8, 8], 8, shape=2, kind="op")
        arguments = [value(8, 0xAA, 0xFF), value(8, 0xFF, 0)]
        state = State()
        outputs = execute(ctx, state, seq, arguments)
        self.assertEqual(outputs[0], value(8, 0x55, 0xFF))
        for forbidden in [stmt("env", "effect"), stmt("format", "dec", ["a0"])]:
            ctx.ops["custom"].inputs = [8]
            ctx.snippets["body"] = ir.StatementSeq([
                stmt("input", "0", outputs=[("a0", 8)]), forbidden,
                stmt("output", "_", ["a0"]),
            ])
            with self.subTest(kind=forbidden.kind), self.assertRaises(AttributeError):
                execute(ctx, State(), operation_sequence("custom", [8], 8, kind="op"), [value(8, 1)])

    def test_conditional_environment_only_calls_active_lanes(self):
        def effect(state, args):
            state.calls.append(args[0].value)
            return [BV.from_int(args[0].value + 1, 8)]
        ctx = SimpleNamespace(dyn_consts={}, ops={}, envs={"effect": EnvironmentFunction((8,), (8,), effect)})
        arguments = [value(1, 1, 0, 1), value(8, 10, 20, 30), value(8, 1, 2, 3)]
        state = State()
        state.calls = []
        seq = ir.StatementSeq([
            stmt("input", "0", outputs=[("cond", 1)], shape=3),
            stmt("input", "1", outputs=[("fallback", 8)], shape=3),
            stmt("input", "2", outputs=[("arg", 8)], shape=3),
            stmt("cond.env", "effect", ["cond", "fallback", "arg"], [("r", 8)], 3),
            stmt("output", "_", ["r"]),
        ])
        outputs = execute(ctx, state, seq, arguments)
        self.assertEqual(outputs[0], value(8, 2, 20, 4))
        self.assertEqual(state.calls, [1, 3])

    def test_formatting(self):
        arguments = [value(8, -7)]
        state = State()
        state.output_string = "number="
        seq = ir.StatementSeq([
            stmt("input", "0", outputs=[("n", 8)]),
            stmt("format", "dec", ["n"]),
        ])
        execute(Context({}), state, seq, arguments)
        self.assertEqual(state.output_string, "number=-7")

    def test_unknown_statement_rejected(self):
        with self.assertRaises(ValueError):
            execute(Context({}), State(), ir.StatementSeq([stmt("unregistered", "_")]))

    def test_runtime_signature_failure(self):
        seq = operation_sequence("add", [8, 8], 8)
        with self.assertRaises(ValueError):
            execute(Context({}), State(), seq, [value(8, 1), value(16, 2)])
        seq = operation_sequence("eq", [8, 16], 1)
        with self.assertRaises(ValueError):
            execute(Context({}), State(), seq, [value(8, 1), value(16, 2)])

    def test_named_operation_and_mandatory_registry(self):
        declared = Operation("sum_bytes", [], [8, 8], [8], semantic_base="add")
        ctx = SimpleNamespace(dyn_consts={}, ops={"sum_bytes": declared}, snippets={})
        seq = operation_sequence("sum_bytes", [8, 8], 8, kind="op")
        arguments = [value(8, 255), value(8, 2)]
        state = State()
        outputs = execute(ctx, state, seq, arguments)
        self.assertEqual(outputs[0], value(8, 1))
        with self.assertRaises(AttributeError):
            execute(Context({}), State(), operation_sequence("add", [8, 8], 8, kind="op"),
                    [value(8, 1), value(8, 2)])
        with self.assertRaises(KeyError):
            execute(SimpleNamespace(dyn_consts={}, ops={}), State(), seq, [value(8, 1), value(8, 2)])
        with self.assertRaises(ValueError):
            execute(ctx, State(), operation_sequence("sum_bytes", [16, 16], 16, kind="op"), [value(16, 1), value(16, 2)])

    def test_bad_conditional_signature_at_initialization(self):
        ctx = SimpleNamespace(dyn_consts={}, ops={},
                              envs={"effect": EnvironmentFunction((8,), (8,), lambda state, args: args)})
        for bad_width, bad_lanes in [(8, 2), (1, 1)]:
            sequence = ir.StatementSeq([
                stmt("input", "0", outputs=[("cond", bad_width)], shape=bad_lanes),
                stmt("input", "1", outputs=[("fallback", 8)], shape=2),
                stmt("input", "2", outputs=[("arg", 8)], shape=2),
                stmt("cond.env", "effect", ["cond", "fallback", "arg"], [("r", 8)], 2),
            ])
            with self.subTest(width=bad_width, lanes=bad_lanes), self.assertRaises(ValueError):
                arguments = [value(bad_width, *([0] * bad_lanes)),
                               value(8, 0, 0), value(8, 0, 0)]
                state = State()
                execute(ctx, state, sequence, arguments)

    def test_statement_requirements_checked_when_reached(self):
        with self.assertRaisesRegex(AttributeError, "envs"):
            execute(Context({}), State(), ir.StatementSeq([stmt("env", "effect")]))

    def test_declared_semantics_priority_and_native_independence(self):
        body = operation_sequence("xor", [8, 8], 8)
        ctx = SimpleNamespace(dyn_consts={},
                              ops={"add": Operation("add", [], [8, 8], [8],
                                                     semantic_base="add", semantic_func="body")},
                              snippets={"body": body})
        arguments = [value(8, 3), value(8, 1)]
        state = State()
        outputs = execute(ctx, state, operation_sequence("add", [8, 8], 8, kind="op"), arguments)
        self.assertEqual(outputs[0], value(8, 2))
        arguments = [value(8, 3), value(8, 1)]
        state = State()
        outputs = execute(ctx, state, operation_sequence("add", [8, 8], 8), arguments)
        self.assertEqual(outputs[0], value(8, 4))
        with self.assertRaises(KeyError):
            execute(SimpleNamespace(dyn_consts={}, ops={}), State(),
                    operation_sequence("add", [8, 8], 8, kind="op"), [value(8, 3), value(8, 1)])
        body.stmts[-1].inputs.append("r")
        with self.assertRaises(ValueError):
            execute(ctx, State(), operation_sequence("add", [8, 8], 8, kind="op"), arguments)

    def test_custom_statement_without_standard_library(self):
        @register("example.identity")
        class Identity(Statement):
            def _execute(self, state, inputs):
                return inputs
        seq = ir.StatementSeq([
            stmt("input", "0", outputs=[("a", 8)]),
            stmt("example.identity", "_", ["a"], [("b", 8)]),
            stmt("output", "_", ["b"]),
        ])
        arguments = [value(8, 42)]
        state = State()
        outputs = execute(Context({}), state, seq, arguments)
        self.assertEqual(outputs[0], value(8, 42))


if __name__ == "__main__":
    unittest.main(verbosity=2)
