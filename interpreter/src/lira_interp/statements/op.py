from collections.abc import Mapping
from dataclasses import dataclass

from lira import arch, ir

from ..utils import op_std
from ..context import Context, State
from ..utils.extensions import context_requirements
from ..utils.signatures import Signature
from ..stmt import Statement, register
from ..utils.value import Value
from ._shared import lanewise


@context_requirements
class ContextOp:
    ops: Mapping[str, arch.Operation]


@context_requirements
class ContextOpSnippet:
    snippets: Mapping[str, ir.StatementSeq]


@dataclass(frozen=True)
class _OperationContext(Context):
    ops: Mapping[str, arch.Operation]
    snippets: Mapping[str, ir.StatementSeq]


def prepare_operation(context, name, signature: Signature):
    """Resolve a declared scalar operation for op or scan/fold steps."""
    ContextOp.verify(context)
    operation = context.ops[name]
    signature.check(Signature.lanewise(operation.inputs, operation.outputs, 1))
    if operation.semantic_func is None:
        native = op_std.prepare(operation.semantic_base, operation.inputs,
                                operation.outputs)
        if native is None:
            raise ValueError(f"operation {name!r} has no supported semantics")
        return native

    ContextOpSnippet.verify(context)
    seq = context.snippets[operation.semantic_func]
    base_context = _OperationContext(context.dyn_consts, context.ops, context.snippets)

    def run(args):
        from ..execute import execute

        inputs = [Value(arg.width, (arg,)) for arg in args]
        outputs = execute(base_context, State(), seq, inputs)
        signature.check_outputs(outputs)
        return [value[0] for value in outputs]

    return run


@register("op")
class StatementOp(Statement):
    def __init__(self, ctx, stmt, signature: Signature):
        super().__init__(ctx, stmt, signature)
        signature.require_lanes(self.shape)
        scalar_signature = Signature.lanewise(
            (value.width for value in signature.inputs), self.outputs_types, 1)
        self.scalar = prepare_operation(ctx, self.spec, scalar_signature)

    def _execute(self, state, inputs):
        return lanewise(self.shape, self.outputs_types, inputs, self.scalar)


@register("op.g")
class StatementOpG(Statement):
    def __init__(self, ctx, stmt, signature: Signature):
        super().__init__(ctx, stmt, signature)
        signature.require_lanes(self.shape)
        self.scalar = op_std.prepare(
            self.spec, tuple(value.width for value in signature.inputs), self.outputs_types)
        if self.scalar is None:
            raise ValueError(f"unknown native operation: {self.spec!r}")

    def _execute(self, state, inputs):
        return lanewise(self.shape, self.outputs_types, inputs, self.scalar)
