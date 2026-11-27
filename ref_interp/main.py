import argparse
import logging

from .program import ProgramError, execute_program, format_result, parse_program


def _parse_inputs(tokens):
    inputs = []
    for token in tokens:
        try:
            inputs.append([int(token, 0)])
        except ValueError:
            raise ProgramError(0, f"invalid input value {token!r}") from None
    return inputs


def dump(outputs):
    """Print the program results to stdout."""
    for line in format_result(outputs):
        print(line)


def main(argv=None):
    logging.basicConfig(
        level=logging.WARNING, format="lira_ref: %(levelname)s: %(message)s"
    )
    parser = argparse.ArgumentParser(
        prog="lira_ref", description="LIRA reference interpreter"
    )
    parser.add_argument("program", metavar="PROGRAM", help="textual LIRA IR program")
    parser.add_argument(
        "--inputs",
        nargs="+",
        metavar="VALUE",
        default=[],
        help="Input values (scalars)",
    )
    parser.add_argument(
        "--dump",
        action="store_true",
        help="Print the program results to stdout",
    )
    args = parser.parse_args(argv)

    if not str(args.program).endswith(".lira"):
        logging.error(
            "%s: unsupported file extension, only *.lira programs are supported",
            args.program,
        )
        return 1

    try:
        with open(args.program, encoding="utf-8") as f:
            source = f.read()
    except OSError as exc:
        logging.error("%s: %s", args.program, exc.strerror)
        return 1

    try:
        program = parse_program(source)
        inputs = _parse_inputs(args.inputs)
        outputs = execute_program(program, inputs)
    except ProgramError as exc:
        logging.error("line %s: %s", exc.line, exc.message)
        return 1
    if args.dump:
        dump(outputs)
    return 0
