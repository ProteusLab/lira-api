from ...stmt import Statement, register
from ...utils.value import Value


@register("gather")
class StatementGather(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(3, 1)
        source, index, default = signature.inputs
        output, = signature.outputs
        if index.lanes != self.shape or default != output or source.width != output.width:
            raise ValueError("gather requires matching source/default widths and output-shaped indices/defaults")

    def _execute(self, state, inputs):
        source, index, default = inputs
        lanes = tuple(source[item.value] if item.value < len(source) else default[lane]
                      for lane, item in enumerate(index.values))
        return [Value(source.bit_width, lanes)]
