import argparse
import sys

from ruamel.yaml.error import YAMLError

from . import debug, formatter


def main(argv=None):
    parser = argparse.ArgumentParser(prog="lira-interp", description="LIRA reference interpreter tools")
    commands = parser.add_subparsers(required=True)
    debug.add_arguments(commands.add_parser("run", help="execute a textual .lira program"))
    formatter.add_arguments(commands.add_parser("format", help="format an instruction from an architecture"))
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (OSError, AttributeError, ValueError, KeyError, IndexError, NotImplementedError, EOFError, YAMLError) as exc:
        print(f"lira-interp: {exc}", file=sys.stderr)
        return 1
    return 0
