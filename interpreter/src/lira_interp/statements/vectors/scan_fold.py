from ...utils.signatures import Signature
from ...stmt import Statement, register
from ...utils.value import Value
from ..op import ContextOp, prepare_operation


class _StatementScanFold(Statement):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        ContextOp.verify(context)

    def prepare_operation(self, context, signature, state_dim):
        operation = context.ops[self.spec]
        if not 1 <= state_dim < len(signature.inputs):
            raise ValueError(f"{self.kind} requires initial state and at least one vector input")
        state = signature.inputs[:state_dim]
        vectors = signature.inputs[state_dim:]
        self.inner_lanes = state[0].lanes
        self.vector_lanes = vectors[0].lanes
        if (self.vector_lanes % self.inner_lanes
                or any(value.lanes != self.inner_lanes for value in state)
                or any(value.lanes != self.vector_lanes for value in vectors)):
            raise ValueError(f"{self.kind} requires a positive state shape dividing the vector shape")
        if tuple(value.width for value in state) != tuple(operation.outputs[:state_dim]):
            raise ValueError(f"{self.kind} operation must preserve the state widths")
        self.state_dim = state_dim
        self.operation_outputs = tuple(operation.outputs)
        scalar_signature = Signature.lanewise(
            (value.width for value in signature.inputs), operation.outputs, 1)
        self.operation = prepare_operation(context, self.spec, scalar_signature)

    def run_steps(self, inputs, collect_outputs):
        accumulators = [list(value.values) for value in inputs[:self.state_dim]]
        vectors = inputs[self.state_dim:]
        emitted = ([[] for _ in self.operation_outputs[self.state_dim:]]
                   if collect_outputs else [])
        for offset in range(0, self.vector_lanes, self.inner_lanes):
            for inner in range(self.inner_lanes):
                args = [lanes[inner] for lanes in accumulators]
                args.extend(value[offset + inner] for value in vectors)
                results = self.operation(args)
                for accumulator, result in zip(accumulators, results):
                    accumulator[inner] = result
                for output, result in zip(emitted, results[self.state_dim:]):
                    output.append(result)
        return accumulators, emitted


@register("fold.op")
class StatementFoldOp(_StatementScanFold):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        state_dim = len(signature.outputs)
        self.prepare_operation(context, signature, state_dim)
        if (self.shape != self.inner_lanes
                or self.outputs_types != self.operation_outputs[:state_dim]):
            raise ValueError("fold.op outputs must match the final state signature")

    def _execute(self, state, inputs):
        accumulators, _ = self.run_steps(inputs, collect_outputs=False)
        return [Value(width, tuple(lanes)) for width, lanes in zip(self.outputs_types, accumulators)]


@register("scan.op")
class StatementScanOp(_StatementScanFold):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        operation = context.ops[self.spec]
        state_dim = len(operation.outputs) - len(signature.outputs)
        self.prepare_operation(context, signature, state_dim)
        if (self.shape != self.vector_lanes
                or self.outputs_types != self.operation_outputs[state_dim:]):
            raise ValueError("scan.op outputs must match the operation's non-state outputs")

    def _execute(self, state, inputs):
        _, emitted = self.run_steps(inputs, collect_outputs=True)
        return [Value(width, tuple(lanes)) for width, lanes in zip(self.outputs_types, emitted)]
