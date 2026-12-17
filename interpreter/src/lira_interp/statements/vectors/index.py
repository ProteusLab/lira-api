from ...stmt import Statement, register
from ...utils.value import BV, Value


@register("index")
class StatementIndex(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(0, 1)
        self.stride = int(self.spec, 10)
        if self.stride < 0:
            raise ValueError("index stride must be nonnegative")

    def _execute(self, state, inputs):
        width = self.outputs_types[0]
        mask = (1 << width) - 1
        return [Value(width, tuple(BV(width, (lane * self.stride) & mask) for lane in range(self.shape)))]
