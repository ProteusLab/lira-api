import argparse
import sys

from . import debug


def main(argv=None):
    parser = argparse.ArgumentParser(prog="lira-interp", description="LIRA reference interpreter tools")
    commands = parser.add_subparsers(required=True)
    debug.add_arguments(commands.add_parser("run", help="execute a textual .lira program"))
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (OSError, AttributeError, ValueError, KeyError, IndexError, NotImplementedError, EOFError) as exc:
        print(f"lira-interp: {exc}", file=sys.stderr)
        return 1
    return 0
