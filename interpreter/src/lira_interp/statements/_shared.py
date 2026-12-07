from typing import Callable, Sequence

from ..utils.signatures import ValueType, check_types, signature_of
from ..utils.value import BV, Value


def lanewise(shape: int, output_widths: Sequence[int], inputs: list[Value],
             callback: Callable[[list[BV]], list[BV]]) -> list[Value]:
    lanes = [[] for _ in output_widths]
    expected = tuple(ValueType(width, 1) for width in output_widths)
    for index in range(shape):
        result = callback([value[index] for value in inputs])
        check_types(signature_of(result), expected)
        for output, value in zip(lanes, result):
            output.append(value)
    return [Value(width, tuple(values)) for width, values in zip(output_widths, lanes)]
