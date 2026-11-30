from ...stmt import Statement, register
from ...utils.value import Value


@register("cvi")
class StatementConditionalVectorInsert(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(4, 1)
        base, condition, value, index = signature.inputs
        output, = signature.outputs
        if (base != output or condition.width != 1 or value.width != base.width
                or not condition.lanes == value.lanes == index.lanes):
            raise ValueError("cvi requires an output-shaped base and equal-shaped condition/value/index inputs")

    def _execute(self, state, inputs):
        base, condition, value, index = inputs
        lanes = list(base.values)
        for lane, enabled in enumerate(condition.values):
            if enabled.value and index[lane].value < len(lanes):
                lanes[index[lane].value] = value[lane]
        return [Value(base.bit_width, tuple(lanes))]
