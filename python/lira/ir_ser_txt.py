from .ir import *


class DeserializeError(ValueError):
    """Raised when textual LIRA IR cannot be deserialized."""


def serialize_shape(shape: Shape) -> str:
    return f'{shape.lanes_base}{shape.lanes_mult if shape.lanes_mult else ""}'

def deserialize_shape(s: str) -> Shape:
    prefix = 0
    while prefix < len(s) and s[prefix] in "0123456789":
        prefix += 1
    if not prefix:
        raise DeserializeError(f"invalid shape: {s!r}")
    return Shape(int(s[:prefix]), s[prefix:] or None)


def serialize_statement(stmt: Statement) -> str:
    shape_str = serialize_shape(stmt.shape)
    out_parts = [x for typ, name in zip(stmt.outputs_types, stmt.outputs) for x in (str(typ), name)]
    parts = out_parts + ['=', stmt.kind, stmt.specifier] + stmt.inputs
    if stmt.shape != Shape(1, None):
        parts.insert(0, shape_str)
    return " ".join(parts)

def deserialize_statement(s: str) -> Statement:
    tokens = s.split()
    try:
        equal = tokens.index("=")
    except ValueError:
        raise DeserializeError("expected standalone '='") from None
    left, right = tokens[:equal], tokens[equal + 1:]
    shape = deserialize_shape(left.pop(0)) if len(left) % 2 else Shape(1, None)
    if len(right) < 2:
        raise DeserializeError("expected statement kind and specifier after '='")
    widths = left[::2]
    if any(not width.isascii() or not width.isdecimal() for width in widths):
        raise DeserializeError("expected decimal bit widths")
    outputs_types = [int(width) for width in widths]
    return Statement(shape, left[1::2], outputs_types, right[0], right[1], right[2:])


def serialize_statement_seq(seq: StatementSeq) -> str:
    return ''.join(f'{serialize_statement(s)}\n' for s in seq.stmts)


def deserialize_statement_seq(s: str) -> StatementSeq:
    return StatementSeq([
        deserialize_statement(line) for line in s.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ])
