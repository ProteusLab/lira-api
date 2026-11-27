from .ir import *

import re


class DeserializeError(ValueError):
    """Raised when textual LIRA IR cannot be deserialized."""


def serialize_shape(shape: Shape) -> str:
    return f'{shape.lanes_base}{shape.lanes_mult if shape.lanes_mult else ""}'

def deserialize_shape(s: str) -> Shape:
    m = re.fullmatch(r'(\d+)(.*)', s)
    if m is None:
        raise DeserializeError(f"invalid shape: {s!r}")
    return Shape(int(m.group(1)), m.group(2) or None)

def serialize_statement(stmt: Statement) -> str:
    shape_str = serialize_shape(stmt.shape)
    out_parts = [x for typ, name in zip(stmt.outputs_types, stmt.outputs) for x in (str(typ), name)]
    parts = [shape_str] + out_parts + ['=', stmt.kind, stmt.specifier] + stmt.inputs
    return " ".join(parts)

def deserialize_statement(s: str) -> Statement:
    s = s.strip()
    if s.endswith(";"):
        s = s[:-1].rstrip()
    m = re.match(r'^(\w+)\s+(.*?)\s*=\s*(\w+)\s+(\S+)\s*(.*)$', s)
    if m is None:
        raise DeserializeError(
            f"malformed statement: {s!r} "
            "(expected: <lanes> <bits> <name> = <kind> <specifier> <inputs...>)"
        )
    shape_str, outputs_str, kind, specifier, inputs_str = m.groups()
    shape = deserialize_shape(shape_str)
    pairs = outputs_str.split()
    if len(pairs) % 2:
        raise DeserializeError(
            f"expected <width> <name> output pairs in statement: {s!r}"
        )
    try:
        outputs_types = [int(pairs[i]) for i in range(0, len(pairs), 2)]
    except ValueError as exc:
        raise DeserializeError(f"invalid bit width: {exc}") from exc
    outputs = [pairs[i+1] for i in range(0, len(pairs), 2)]
    inputs = inputs_str.split() if inputs_str else []
    return Statement(shape, outputs, outputs_types, kind, specifier, inputs)

def serialize_statement_seq(seq: StatementSeq) -> str:
    return ''.join(f'{serialize_statement(s)};\n' for s in seq.stmts)

def deserialize_statement_seq(s: str) -> StatementSeq:
    raw_stmts = [part.strip() for part in s.split(";") if part.strip()]
    return StatementSeq([deserialize_statement(raw) for raw in raw_stmts])
