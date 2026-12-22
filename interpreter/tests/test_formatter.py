import os
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from lira import arch, arch_ser_yaml, ir_ser_txt

from lira_interp.tools._shared import instruction_inputs, load_arch
from lira_interp.tools.formatter import FormatterContext, FormatterState, format_instruction


EXAMPLE = Path(__file__).resolve().parents[2] / "tests/integration/reference.yaml"


class FormatterIntegration(unittest.TestCase):
    def run_cli(self, *arguments):
        return subprocess.run([sys.executable, "-m", "lira_interp", *arguments],
                              env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                              text=True, capture_output=True)

    def test_architecture_syntax_selection_and_cli(self):
        cases = [
            ("add", [7, 5, 3], "add x3, x5, x7"),
            ("beq", [-16, 5, 7], "beq x5, x7, -16"),
            ("jalr", [-4, 5, 3], "jalr x3, -4(x5)"),
            ("sh", [8, 5, 7], "sh x7, 8(x5)"),
            ("lh", [8, 5, 3], "lh x3, 8(x5)"),
            ("lhu", [8, 5, 3], "lhu x3, 8(x5)"),
            ("ecall", [], "ecall"),
            ("beq", ["0xffffffff", 5, 7], "beq x5, x7, -1"),
        ]
        for name, operands, expected in cases:
            with self.subTest(instruction=name, operands=operands):
                arguments = ["format", str(EXAMPLE), name]
                if operands:
                    arguments.extend(["--inputs", *map(str, operands)])
                result = self.run_cli(*arguments)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected + "\n")

    def test_formatter_failures(self):
        for arguments, message in [
            (("missing",), "missing"),
            (("add", "--inputs", "1"), "expects 3 operands"),
            (("add", "--inputs", "1", "2", "4294967296"), "does not fit 32 bits"),
            (("add", "--inputs", "1", "2", "32"), "index out of range"),
            (("add", "--inputs", "1", "2", "3", "--dyn-const", "VL=8:4", "--dyn-const", "VL=8:2"),
             "duplicate dynamic constant"),
        ]:
            with self.subTest(arguments=arguments):
                result = self.run_cli("format", str(EXAMPLE), *arguments)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        debug = self.run_cli("run", "--help")
        self.assertNotIn("--dyn-const", debug.stdout)

    def test_arch_roundtrip_and_execution_contract(self):
        architecture = load_arch(EXAMPLE)
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            path = Path(directory) / "arch.yaml"
            arch_ser_yaml.write_arch(architecture, path)
            restored = load_arch(path)
            self.assertEqual(restored, architecture)

        instruction = architecture.instructions[0]
        context = FormatterContext({},
                                   {operation.name: operation for operation in architecture.operations},
                                   snippets={snippet.name: snippet.seq for snippet in architecture.snippets},
                                   string_tables={table.name: table.values for table in architecture.tables_str})
        inputs = instruction_inputs(instruction, [7, 5, 3])
        state = FormatterState()
        self.assertIsNone(format_instruction(context, instruction, state, inputs))
        self.assertEqual(state.output_string, "add x3, x5, x7")

        snippets = dict(context.snippets)
        alias = arch.InstructionSyntax("alias", "syntax_cond_true", "syntax_rd_rs1_rs2")
        alternatives = replace(instruction, syntaxes=[alias, *instruction.syntaxes])
        format_instruction(context, alternatives, state, inputs)
        self.assertEqual(state.output_string, "alias x3, x5, x7")
        snippets["false"] = ir_ser_txt.deserialize_statement_seq("1 no = const 0\n= output 0 no\n")
        fallback = replace(instruction, syntaxes=[replace(alias, condition="false"), *instruction.syntaxes])
        fallback_context = replace(context, snippets=snippets)
        format_instruction(fallback_context, fallback, state, inputs)
        self.assertEqual(state.output_string, "add x3, x5, x7")
        cases = [
            ("syntax_cond_true", "1 matches = const 0\n= output 0 matches\n", "no matching syntax"),
            ("syntax_cond_true", "8 matches = const 1\n= output 0 matches\n", "signature mismatch"),
            ("syntax_cond_true", "1 matches = const 1\n= output 0 matches\n= output 1 matches\n", "signature mismatch"),
            ("syntax_rd_rs1_rs2", "32 value = const 1\n= output 0 value\n", "zero outputs"),
        ]
        for name, source, error in cases:
            with self.subTest(name=name, source=source):
                snippets[name] = ir_ser_txt.deserialize_statement_seq(source)
                candidate = FormatterContext(context.dyn_consts, context.ops, snippets=snippets,
                                             string_tables=context.string_tables)
                with self.assertRaisesRegex(ValueError, error):
                    format_instruction(candidate, instruction, FormatterState(), inputs)
                snippets[name] = context.snippets[name]

    def test_dynamic_constants_in_architecture_snippet(self):
        architecture = load_arch(EXAMPLE)
        snippet = next(item for item in architecture.snippets if item.name == "syntax_no_operands")
        snippet.seq = ir_ser_txt.deserialize_statement_seq("""32 count = dyn_const VL
= format dec count
1VL 8 indices = index 1
8 first = extract_first _ indices
= string :
= format dec first
""")
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            path = Path(directory) / "arch.yaml"
            arch_ser_yaml.write_arch(architecture, path)
            result = self.run_cli("format", str(path), "ecall", "--dyn-const", "VL=32:4")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "4:0\n")
            missing = self.run_cli("format", str(path), "ecall")
            self.assertEqual(missing.returncode, 1)
            self.assertIn("VL", missing.stderr)


if __name__ == "__main__":
    unittest.main()
