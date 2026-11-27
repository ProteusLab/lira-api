from python.lira import ir, ir_std

from .context import StmtExecCtx
from .semantics import SemanticRef
from .values import Value


def statement_lanes(shape: ir.Shape) -> int:
    if shape.lanes_mult is not None:
        raise ValueError(
            f"shape multiplier {shape.lanes_mult!r} is not supported "
            "(dynamic constants are not available)"
        )
    return shape.lanes_base


def execute_statement_sequence(
    stmts: ir.StatementSeq,
    snippet_inputs: list[Value],
    snippet_outputs: dict[int, Value],
    values: dict[str, Value],
    check_outputs: bool = True,
) -> None:
    for stmt in stmts:
        stmt_kind = ir_std.StmtKind(stmt.kind)
        stmt_shape = statement_lanes(stmt.shape)
        stmt_inputs = [values[name] for name in stmt.inputs]
        ctx = StmtExecCtx(
            stmt_shape,
            stmt.specifier,
            stmt_inputs,
            stmt.outputs_types,
            snippet_inputs,
            snippet_outputs,
        )

        stmt_outputs = SemanticRef(ctx).eval(stmt_kind)

        if stmt_kind is not ir_std.StmtKind.OUTPUT:
            assert len(stmt_outputs) == len(stmt.outputs), (
                f"kind {stmt_kind.value!r}: expected {len(stmt.outputs)} outputs, "
                f"got {len(stmt_outputs)}"
            )

        for name, ty, value in zip(stmt.outputs, stmt.outputs_types, stmt_outputs):
            if (
                stmt_kind is not ir_std.StmtKind.OUTPUT
                and stmt_kind is not ir_std.StmtKind.FOLD
            ):
                assert (
                    len(value) == stmt_shape
                ), f"kind {stmt_kind.value!r}: shape {len(value)} != {stmt_shape}"

            assert value.bit_width == ty and all(
                lane.width == ty for lane in value.values
            ), f"kind {stmt_kind.value!r}: type {value.bit_width} != {ty}"

            assert all(
                0 <= lane.value <= (1 << ty) - 1 for lane in value.values
            ), f"kind {stmt_kind.value!r}: lane out of range for a {ty}-bit type"

            values[name] = value

    if check_outputs and snippet_outputs:
        assert all(
            i in snippet_outputs for i in range(max(snippet_outputs) + 1)
        ), "not all snippet outputs are initialized"
