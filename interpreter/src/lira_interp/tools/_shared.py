"""Input parsing shared by tool frontends."""

import argparse

from ..utils.value import BV, Value


def parse_input(text: str) -> Value:
    """Read WIDTH:INTEGER or WIDTH:[INTEGER,...] without consulting the program."""
    try:
        width_text, payload = text.split(":", 1)
        width = int(width_text)
        if payload.startswith("[") and payload.endswith("]"):
            tokens = payload[1:-1].split(",") if payload[1:-1].strip() else []
        else:
            tokens = [payload]
        return Value(width, tuple(BV(width, int(token.strip(), 0)) for token in tokens))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid input {text!r}: {exc}") from exc
