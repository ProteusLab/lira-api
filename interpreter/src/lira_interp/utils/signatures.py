from dataclasses import dataclass
from typing import Iterable

from .value import BV, Value


@dataclass(frozen=True)
class ValueType:
    width: int
    lanes: int

    def __post_init__(self):
        if not isinstance(self.width, int) or self.width <= 0:
            raise ValueError("bit width must be a positive integer")
        if not isinstance(self.lanes, int) or self.lanes <= 0:
            raise ValueError("lane count must be a positive integer")


def signature_of(values: Iterable[Value | BV]) -> tuple[ValueType, ...]:
    return tuple(ValueType(value.width, 1) if isinstance(value, BV)
                 else ValueType(value.bit_width, len(value)) for value in values)


def check_types(actual: Iterable[ValueType], expected: Iterable[ValueType]):
    actual, expected = tuple(actual), tuple(expected)
    if actual != expected:
        raise ValueError(f"signature mismatch: got {actual}, expected {expected}")


@dataclass(frozen=True)
class Signature:
    inputs: tuple[ValueType, ...]
    outputs: tuple[ValueType, ...]

    def __post_init__(self):
        object.__setattr__(self, "inputs", tuple(self.inputs))
        object.__setattr__(self, "outputs", tuple(self.outputs))

    @classmethod
    def lanewise(cls, inputs: Iterable[int], outputs: Iterable[int], lanes: int) -> "Signature":
        return cls(tuple(ValueType(width, lanes) for width in inputs),
                   tuple(ValueType(width, lanes) for width in outputs))

    def conditional(self, lanes: int) -> "Signature":
        return Signature((ValueType(1, lanes), *self.outputs, *self.inputs), self.outputs)

    def require_counts(self, inputs: int, outputs: int):
        if len(self.inputs) != inputs or len(self.outputs) != outputs:
            raise ValueError(f"expected {inputs} inputs and {outputs} outputs")

    def require_lanes(self, lanes: int):
        if any(value.lanes != lanes for value in (*self.inputs, *self.outputs)):
            raise ValueError(f"all values must have {lanes} lanes")

    def check(self, expected: "Signature"):
        check_types(self.inputs, expected.inputs)
        check_types(self.outputs, expected.outputs)

    def check_inputs(self, values: Iterable[Value]):
        check_types(signature_of(values), self.inputs)

    def check_outputs(self, values: Iterable[Value]):
        check_types(signature_of(values), self.outputs)
