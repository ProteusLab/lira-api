from typing import Callable, ClassVar

from python.lira import ir_std

from .context import StmtExecCtx
from .ops import OperationsRef, resolve_operation
from .values import BV, Value, i2bv


def parse_int(s: str) -> int:
    return int(s, 0)


class SemanticRef:
    SUPPORTED_KINDS: ClassVar[frozenset[ir_std.StmtKind]]
    UNSUPPORTED_STANDARD_KINDS: ClassVar[frozenset[ir_std.StmtKind]]

    def __init__(self, ctx: StmtExecCtx) -> None:
        self.ctx = ctx

    def eval(self, kind: ir_std.StmtKind) -> list[Value]:
        handler = getattr(self, kind.value, None)
        if handler is None:
            raise NotImplementedError(f"statement kind: {kind.value!r}")
        return handler()

    def input(self) -> list[Value]:
        ctx = self.ctx
        assert (
            not ctx.stmt_inputs
        ), f"'input' statement takes 0 input value(s), got {len(ctx.stmt_inputs)}"

        input_id = parse_int(ctx.specifier)
        assert input_id < len(ctx.snippet_inputs), f"input {input_id} out of range"
        ty = ctx.stmt_outputs_types[0]
        value = ctx.snippet_inputs[input_id]
        assert (
            len(value) == ctx.shape
        ), "input lane count does not match statement shape"
        return [Value(ty, [BV(ty, lane) for lane in value])]

    def output(self) -> list[Value]:
        ctx = self.ctx
        assert (
            len(ctx.stmt_inputs) == 1
        ), f"'output' statement takes 1 input value(s), got {len(ctx.stmt_inputs)}"
        value = ctx.stmt_inputs[0]
        output_id = parse_int(ctx.specifier)
        ctx.snippet_outputs[output_id] = value
        return []

    def const(self) -> list[Value]:
        ctx = self.ctx
        assert (
            not ctx.stmt_inputs
        ), f"'const' statement takes 0 input value(s), got {len(ctx.stmt_inputs)}"
        ty = ctx.stmt_outputs_types[0]
        value = parse_int(ctx.specifier)
        return [Value(ty, [i2bv(value, ty)] * ctx.shape)]

    def index(self) -> list[Value]:
        ctx = self.ctx
        assert (
            not ctx.stmt_inputs
        ), f"'index' statement takes 0 input value(s), got {len(ctx.stmt_inputs)}"
        ty = ctx.stmt_outputs_types[0]
        return [Value(ty, [i2bv(i, ty) for i in range(ctx.shape)])]

    def replicate(self) -> list[Value]:
        ctx = self.ctx
        assert (
            len(ctx.stmt_inputs) == 1
        ), f"'replicate' statement takes 1 input value(s), got {len(ctx.stmt_inputs)}"
        value = ctx.stmt_inputs[0]
        assert len(value) == 1, "'replicate' input must be scalar"
        return [Value(value.bit_width, value.values * ctx.shape)]

    def extract_first(self) -> list[Value]:
        ctx = self.ctx
        assert len(ctx.stmt_inputs) == 1, (
            f"'extract_first' statement takes 1 input value(s), "
            f"got {len(ctx.stmt_inputs)}"
        )
        value = ctx.stmt_inputs[0]
        assert (
            len(value) >= ctx.shape
        ), "'extract_first' input is shorter than the output"
        return [Value(value.bit_width, value.values[: ctx.shape])]

    def extend_zero(self) -> list[Value]:
        ctx = self.ctx
        assert (
            len(ctx.stmt_inputs) == 1
        ), f"'extend_zero' statement takes 1 input value(s), got {len(ctx.stmt_inputs)}"
        value = ctx.stmt_inputs[0]
        assert len(value) <= ctx.shape, "'extend_zero' input is longer than the output"
        return [
            Value(
                value.bit_width,
                value.values + [BV(value.bit_width, 0)] * (ctx.shape - len(value)),
            )
        ]

    def extend_ones(self) -> list[Value]:
        ctx = self.ctx
        assert (
            len(ctx.stmt_inputs) == 1
        ), f"'extend_ones' statement takes 1 input value(s), got {len(ctx.stmt_inputs)}"
        value = ctx.stmt_inputs[0]
        assert len(value) <= ctx.shape, "'extend_ones' input is longer than the output"
        assert value.bit_width == 1, "'extend_ones' input must be 1-bit"
        return [
            Value(value.bit_width, value.values + [BV(1, 1)] * (ctx.shape - len(value)))
        ]

    def gather(self) -> list[Value]:
        ctx = self.ctx
        assert (
            len(ctx.stmt_inputs) == 3
        ), f"'gather' statement takes 3 input value(s), got {len(ctx.stmt_inputs)}"
        val, idx, on_false = ctx.stmt_inputs

        # NOTE: val may have a different shape;
        # NOTE: idx and on_false must match ctx.shape
        # NOTE: see docs/stmts.md, "Vector semantics", line 445.
        assert len(idx) == len(on_false) == ctx.shape, "'gather' shape mismatch"
        ty = ctx.stmt_outputs_types[0]
        assert val.bit_width == ty, "'gather' width mismatch"
        lanes = []
        for lane in range(ctx.shape):
            i = idx[lane].value
            lanes.append(val[i] if i < len(val) else on_false[lane])
        return [Value(ty, lanes)]

    def cvi(self) -> list[Value]:
        ctx = self.ctx
        assert (
            len(ctx.stmt_inputs) == 4
        ), f"'cvi' statement takes 4 input value(s), got {len(ctx.stmt_inputs)}"
        base, cond, value, index = ctx.stmt_inputs
        assert len(base) == ctx.shape, "'cvi' shape mismatch"
        assert len(cond) == len(value) == len(index), "'cvi' shape mismatch"
        assert (
            base.bit_width == value.bit_width == index.bit_width
        ), "'cvi' width mismatch"
        assert cond.bit_width == 1, "'cvi' condition must be 1-bit"
        base_lanes = list(base.values)
        for lane in range(len(cond)):
            i = index[lane].value
            if cond[lane].value and i < len(base_lanes):
                base_lanes[i] = value[lane]
        return [Value(base.bit_width, base_lanes)]

    def op(self) -> list[Value]:
        ctx = self.ctx
        assert (
            ctx.stmt_inputs
        ), f"'op' statement takes at least one input value, got {len(ctx.stmt_inputs)}"
        op = self._resolve_op()

        def lane_semantic(ctx, lane):
            args = [value[lane] for value in ctx.stmt_inputs]
            return op.eval(args)

        return execute_semantic_lanewise(ctx, lane_semantic, ctx.shape)

    def fold(self) -> list[Value]:
        ctx = self.ctx
        inputs = ctx.stmt_inputs
        width = 0
        while width < len(inputs) and len(inputs[width]) == 1:
            width += 1

        assert (
            0 < width < len(inputs)
        ), "fold needs at least one scalar and one vector input"
        assert (
            width == 1
        ), "fold with several scalar states is not supported (one output per statement)"
        vec_shape = len(inputs[width])
        assert (
            vec_shape == ctx.shape
        ), "'fold' statement shape does not match the vector inputs"
        for value in inputs[width:]:
            assert len(value) == vec_shape, "'fold' inputs have different shapes"

        op = self._resolve_op()
        state = [value[0] for value in inputs[:width]]

        for lane in range(vec_shape):
            result = op.eval(state + [value[lane] for value in inputs[width:]])
            assert len(result) >= width, "'fold' operation has too few outputs"
            state = result[:width]

        return [Value(op.outputs[i], [state[i]]) for i in range(width)]

    def _resolve_op(self) -> OperationsRef:
        ctx = self.ctx
        in_widths = [value.bit_width for value in ctx.stmt_inputs]
        out_width = ctx.stmt_outputs_types[0]

        return resolve_operation(ctx.specifier, out_width, in_widths)


SemanticRef.SUPPORTED_KINDS = frozenset(
    kind for kind in ir_std.StmtKind if hasattr(SemanticRef, kind.value)
)
SemanticRef.UNSUPPORTED_STANDARD_KINDS = (
    frozenset(ir_std.StmtKind) - SemanticRef.SUPPORTED_KINDS
)


def execute_semantic_lanewise(
    ctx: StmtExecCtx,
    semantic: Callable[[StmtExecCtx, int], list[BV]],
    width: int,
) -> list[Value]:
    result = [semantic(ctx, lane) for lane in range(width)]
    return [
        Value(ctx.stmt_outputs_types[i], [result[lane][i] for lane in range(width)])
        for i in range(len(ctx.stmt_outputs_types))
    ]
