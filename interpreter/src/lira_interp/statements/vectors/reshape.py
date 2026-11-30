from ...stmt import Statement, register
from ...utils.value import BV, Value


class _StatementReshape(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(1, 1)
        if signature.inputs[0].width != signature.outputs[0].width:
            raise ValueError(f"{self.kind}: input and output widths must match")


@register("broadcast")
class StatementBroadcast(_StatementReshape):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        if signature.inputs[0].lanes != 1:
            raise ValueError("broadcast requires a scalar input")

    def _execute(self, state, inputs):
        source, = inputs
        return [Value(source.bit_width, (source[0],) * self.shape)]


@register("extract_first")
class StatementExtractFirst(_StatementReshape):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        if signature.inputs[0].lanes < self.shape:
            raise ValueError("extract_first cannot increase the lane count")

    def _execute(self, state, inputs):
        source, = inputs
        return [Value(source.bit_width, source.values[:self.shape])]


class _StatementExtend(_StatementReshape):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        if signature.inputs[0].lanes > self.shape:
            raise ValueError(f"{self.kind} cannot reduce the lane count")

    def extend(self, source, fill):
        return [Value(source.bit_width, source.values + (fill,) * (self.shape - len(source)))]


@register("extend_zero")
class StatementExtendZero(_StatementExtend):
    def _execute(self, state, inputs):
        source, = inputs
        return self.extend(source, BV(source.bit_width, 0))


@register("extend_ones")
class StatementExtendOnes(_StatementExtend):
    def _execute(self, state, inputs):
        source, = inputs
        return self.extend(source, BV(source.bit_width, (1 << source.bit_width) - 1))
