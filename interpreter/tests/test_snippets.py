from types import SimpleNamespace
import unittest

from lira import ir

from lira_interp import BV, Context, State, Value, execute
from lira_interp.statements import constants, env, snippet
from lira_interp.statements.env import EnvironmentFunction


def stmt(kind, spec, ins=(), outs=(), shape=1):
    return ir.Statement(ir.Shape(shape, None), [name for name, width in outs],
                        [width for name, width in outs], kind, spec, list(ins))


class SnippetIntegration(unittest.TestCase):
    def test_constants_and_nested_state_effects(self):
        def update(state, args):
            state.counter += 1
            return [args[0]]
        body = ir.StatementSeq([
            stmt("input", "0", outs=[("x", 8)]),
            stmt("output", "0", ["x"]),
            stmt("env", "update", ["x"], [("y", 8)]),
        ])
        ctx = SimpleNamespace(dyn_consts={"N": BV(16, 1)}, ops={}, snippets={"body": body},
                              envs={"update": EnvironmentFunction((8,), (8,), update)})
        sequence = ir.StatementSeq([
            stmt("const", "-1", outs=[("a", 8)]),
            stmt("dyn_const", "N", outs=[("b", 8)]),
            stmt("snippet", "body", ["a", "b"], [("r", 8)]),
            stmt("output", "0", ["r"]), stmt("output", "1", ["b"]),
        ])
        state = State()
        state.counter = 0
        outputs = execute(ctx, state, sequence)
        self.assertEqual(outputs[0], Value(8, (BV(8, 255),)))
        self.assertEqual(outputs[1], Value(8, (BV(8, 1),)))
        self.assertEqual(state.counter, 1)
        ctx.dyn_consts["N"] = BV(16, 257)
        with self.assertRaisesRegex(ValueError, "fitting its width"):
            execute(ctx, state, sequence)
        ctx.dyn_consts["N"] = BV(16, 1)
        body.stmts[1].inputs.append("x")
        with self.assertRaises(ValueError):
            execute(ctx, state, sequence)

    def test_empty_sequence(self):
        state = State()
        self.assertEqual(execute(Context({}), state, ir.StatementSeq([])), [])

    def test_output_list_order_and_single_declaration(self):
        outputs = execute(Context({}), State(), ir.StatementSeq([
            stmt("input", "0", outs=[("value", 8)]), stmt("const", "9", outs=[("other", 8)]),
            stmt("output", "0", ["other"]), stmt("output", "1", ["value"]), stmt("output", "2", ["other"]),
        ]), [Value(8, (BV(8, 7),))])
        self.assertEqual(outputs, [Value(8, (BV(8, 9),)), Value(8, (BV(8, 7),)), Value(8, (BV(8, 9),))])

    def test_multiple_outputs_by_id(self):
        outputs = execute(Context({}), State(), ir.StatementSeq([
            stmt("const", "9", outs=[("other", 8)]), stmt("const", "7", outs=[("value", 8)]),
            stmt("output", "1", ["value"]), stmt("output", "0", ["other"]),
        ]))
        self.assertEqual(outputs, [Value(8, (BV(8, 9),)), Value(8, (BV(8, 7),))])

    def test_output_errors(self):
        with self.assertRaises(ValueError):
            execute(Context({}), State(), ir.StatementSeq([
                stmt("const", "9", outs=[("a", 8)]),
                stmt("output", "0", ["a"]), stmt("output", "0", ["a"]),
            ]))
        with self.assertRaises(ValueError):
            execute(Context({}), State(), ir.StatementSeq([
                stmt("const", "9", outs=[("a", 8)]),
                stmt("output", "0", ["a"]), stmt("output", "2", ["a"]),
            ]))
        with self.assertRaises(ValueError):
            execute(Context({}), State(), ir.StatementSeq([
                stmt("const", "9", outs=[("a", 8)]),
                stmt("output", "-1", ["a"]),
            ]))


if __name__ == "__main__":
    unittest.main()
