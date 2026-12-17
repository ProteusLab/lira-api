from dataclasses import dataclass
from typing import ClassVar

from lira import ir

from .context import Context, State
from .utils.signatures import Signature, ValueType, check_types
from .utils.value import Value


_STATEMENTS: dict[str, type["Statement"]] = {}


def register(kind: str):
    def decorate(cls):
        if kind in _STATEMENTS:
            raise ValueError(f"statement kind already registered: {kind!r}")
        _STATEMENTS[kind] = cls
        return cls
    return decorate


def resolve_shape(context: Context, shape: ir.Shape) -> int:
    lanes = shape.lanes_base
    if shape.lanes_mult is not None:
        lanes *= int(context.dyn_consts[shape.lanes_mult])
    if not isinstance(lanes, int) or lanes <= 0:
        raise ValueError("resolved shape must be a positive integer")
    return lanes


@dataclass(init=False)
class Statement:
    shape: int
    kind: str
    spec: str
    signature: Signature
    registry: ClassVar[dict[str, type["Statement"]]] = _STATEMENTS

    def __new__(cls, context: Context, stmt: ir.Statement, signature: Signature):
        if cls is Statement:
            try:
                cls = _STATEMENTS[stmt.kind]
            except KeyError:
                raise ValueError(f"unknown statement kind: {stmt.kind!r}") from None
        return object.__new__(cls)

    def __init__(self, context: Context, stmt: ir.Statement, signature: Signature):
        self.kind = stmt.kind
        self.spec = stmt.specifier
        self.shape = resolve_shape(context, stmt.shape)
        self.signature = signature
        signature.require_counts(len(stmt.inputs), len(stmt.outputs))
        check_types(signature.outputs, (ValueType(width, self.shape) for width in stmt.outputs_types))

    @property
    def outputs_types(self) -> tuple[int, ...]:
        return tuple(value.width for value in self.signature.outputs)

    def verify_state(self, state: State):
        pass

    def execute(self, state: State, inputs: list[Value]) -> list[Value]:
        self.signature.check_inputs(inputs)
        outputs = self._execute(state, inputs)
        self.signature.check_outputs(outputs)
        return outputs

    def _execute(self, state: State, inputs: list[Value]) -> list[Value]:
        raise NotImplementedError
