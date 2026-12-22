import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class PackageInterface(unittest.TestCase):
    def run_python(self, *arguments, stdin=None):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, *arguments], env=env,
                              text=True, capture_output=True, input=stdin)

    def test_core_import_does_not_activate_optional_handlers(self):
        result = self.run_python("-c", """
import sys
import lira_interp as interpreter
assert not interpreter.Statement.registry
assert not any(name.startswith('lira_interp.tools.') for name in sys.modules)
assert callable(interpreter.execute)
assert not hasattr(interpreter, "prepare")
""")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_standalone_command_help(self):
        help_result = self.run_python("-m", "lira_interp", "--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("run", help_result.stdout)
        run_help = self.run_python("-m", "lira_interp", "run", "--help")
        self.assertEqual(run_help.returncode, 0, run_help.stderr)
        self.assertIn("--inputs", run_help.stdout)
        self.assertIn("--snippet", run_help.stdout)

    def test_debug_run_vectors_snippets_and_print(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            folder = Path(directory)
            helper = folder / "helper.lira"
            helper.write_text("""# Shared vector arithmetic
3 8 a = input 0
3 8 b = input 1
3 8 sum = op.g add a b
1 = output 0 sum
""", encoding="utf-8")
            program = folder / "main.lira"
            program.write_text("""3 8 a = input 0
3 8 b = input 1
3 8 sum = snippet helper a b
3 = debug.print dec sum
1 8 scalar = input 2
1 = debug.print dec scalar
1 = output 0 sum
1 = output 1 scalar
""", encoding="utf-8")
            arguments = ("-m", "lira_interp", "run", str(program), "--inputs",
                         "8:[1, 2, 0xff]", "8:[3,4,0]", "8:0xfe",
                         "--snippet", str(helper))
            result = self.run_python(*arguments)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout,
                             "> [4, 6, -1]\n> -2\noutput[0] = [4, 6, 255]\noutput[1] = [254]\n")
            duplicate = self.run_python(*arguments, "--snippet", str(helper))
            self.assertEqual(duplicate.returncode, 1)
            self.assertIn("duplicate snippet name", duplicate.stderr)

    def test_debug_reports_invalid_inputs_and_programs(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            program = Path(directory) / "main.lira"
            program.write_text("1 8 x = input 0\n1 = output 0 x\n", encoding="utf-8")
            for token in ("8:[]", "0:1", "8:256", "8:[1,]", "42"):
                with self.subTest(token=token):
                    result = self.run_python("-m", "lira_interp", "run", str(program),
                                             "--inputs", token)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("invalid input", result.stderr)
            mismatch = self.run_python("-m", "lira_interp", "run", str(program),
                                      "--inputs", "16:1")
            self.assertEqual(mismatch.returncode, 1)
            self.assertIn("signature mismatch", mismatch.stderr)
            program.write_text("1 = unknown _\n", encoding="utf-8")
            unknown = self.run_python("-m", "lira_interp", "run", str(program))
            self.assertEqual(unknown.returncode, 1)
            self.assertIn("unknown statement kind", unknown.stderr)
            program.write_text("= env missing\n", encoding="utf-8")
            missing_context = self.run_python("-m", "lira_interp", "run", str(program))
            self.assertEqual(missing_context.returncode, 1)
            self.assertIn("context requires envs", missing_context.stderr)
            self.assertNotIn("Traceback", missing_context.stderr)
            program.write_text("invalid syntax\n", encoding="utf-8")
            syntax = self.run_python("-m", "lira_interp", "run", str(program))
            self.assertEqual(syntax.returncode, 1)
            self.assertIn("expected standalone '='", syntax.stderr)

    def test_debug_scan(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as directory:
            program = Path(directory) / "main.lira"
            program.write_text("""1 8 scalar = debug.scan dec
1 = debug.print dec scalar
3 8 vector = debug.scan dec
3 = debug.print dec vector
1 = output 0 scalar
1 = output 1 vector
""", encoding="utf-8")
            command = ("-m", "lira_interp", "run", str(program))
            result = self.run_python(*command, stdin="-128\n[0, 127, -1]\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "> -128\n> [0, 127, -1]\n"
                             "output[0] = [128]\noutput[1] = [0, 127, 255]\n")
            for invalid in ("128\n", "-129\n", "x\n", "0\n[1,2]\n", "0\n1,2,3\n", ""):
                with self.subTest(stdin=invalid):
                    failure = self.run_python(*command, stdin=invalid)
                    self.assertEqual(failure.returncode, 1, failure.stderr)
                    self.assertIn("lira-interp:", failure.stderr)
                    self.assertNotIn("Traceback", failure.stderr)

    def test_operation_semantics_cannot_use_debug_io(self):
        result = self.run_python("-c", """
from lira import arch, ir_ser_txt
from lira_interp.execute import execute
from lira_interp.context import State
from lira_interp.tools.debug import DebugContext
from lira_interp.statements import standard

program = ir_ser_txt.deserialize_statement_seq('''
1 8 x = const 42
1 8 y = op identity x
1 = output 0 y
''')
operation = arch.Operation('identity', [], [8], [8], semantic_func='body')
for kind, statement in [('debug.print', '1 = debug.print dec x'),
                        ('debug.scan', '1 8 scanned = debug.scan dec')]:
    body = ir_ser_txt.deserialize_statement_seq(
        '1 8 x = input 0\\n' + statement + '\\n1 = output 0 x\\n')
    context = DebugContext({}, {'identity': operation}, snippets={'body': body})
    try:
        execute(context, State(), program)
    except ValueError as exc:
        assert str(exc) == kind + ' requires a debug context'
    else:
        raise AssertionError('operation semantics allowed debug I/O')
""")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
