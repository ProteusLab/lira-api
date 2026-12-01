"""Input parsing and architecture loading shared by tool frontends."""

import argparse
from pathlib import Path

from lira import arch, arch_ser_yaml

from ..utils.value import BV, Value


def load_arch(path: Path) -> arch.Arch:
    return arch_ser_yaml.read_arch(path)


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


def parse_dyn_const(text: str) -> tuple[str, BV]:
    try:
        name, value = text.split("=", 1)
        if not name:
            raise ValueError("dynamic constant needs a name")
        value = parse_input(value)
        if len(value) != 1:
            raise ValueError("dynamic constant must be scalar")
        return name, value[0]
    except (ValueError, argparse.ArgumentTypeError) as exc:
        raise argparse.ArgumentTypeError(f"invalid dynamic constant {text!r}: {exc}") from exc


def instruction_inputs(instruction: arch.Instruction, operands: list[int]) -> list[Value]:
    if len(operands) != len(instruction.operand_sizes):
        raise ValueError(f"instruction {instruction.name!r} expects {len(instruction.operand_sizes)} operands")
    values = []
    for width, number in zip(instruction.operand_sizes, operands):
        if not -(1 << (width - 1)) <= number < (1 << width):
            raise ValueError(f"operand {number} does not fit {width} bits")
        values.append(Value(width, (BV(width, number & ((1 << width) - 1)),)))
    return values
