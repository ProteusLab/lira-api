import re

from ..stmt import Statement, register
from ..utils.value import BV, Value


def _constant(spec):
    if re.fullmatch(r"0x[0-9a-fA-F]+", spec):
        return int(spec[2:], 16)
    if re.fullmatch(r"0b[01]+", spec):
        return int(spec[2:], 2)
    if re.fullmatch(r"[+-]?[0-9]+", spec):
        return int(spec, 10)
    raise ValueError(f"invalid integer constant: {spec!r}")


@register("const")
class StatementConst(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(0, 1)
        width = self.outputs_types[0]
        self.value = BV(width, _constant(self.spec) & ((1 << width) - 1))

    def _execute(self, state, inputs):
        return [Value(self.value.width, (self.value,) * self.shape)]


@register("dyn_const")
class StatementDynConst(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(0, 1)
        width = self.outputs_types[0]
        self.value = BV(width, int(context.dyn_consts[self.spec]))

    def _execute(self, state, inputs):
        return [Value(self.value.width, (self.value,) * self.shape)]
