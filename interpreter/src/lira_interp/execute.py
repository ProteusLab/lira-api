from lira import ir
from typing import Sequence

from .context import Context, State
from .utils.signatures import Signature, ValueType, signature_of
from .stmt import Statement, resolve_shape
from .utils.value import Value


def execute(context: Context, state: State, stmts: ir.StatementSeq,
            inputs: Sequence[Value] = ()) -> list[Value]:
    values = {}
    outputs = {}
    for raw in stmts:
        arguments = [values[name] for name in raw.inputs]
        lanes = resolve_shape(context, raw.shape)
        signature = Signature(signature_of(arguments),
                              tuple(ValueType(width, lanes) for width in raw.outputs_types))
        if raw.kind in ("input", "output"):
            signature.require_counts(len(raw.inputs), len(raw.outputs))
            if raw.kind == "input":
                signature.require_counts(0, 1)
                slot = int(raw.specifier, 10)
                if slot < 0:
                    raise ValueError("input slot must be nonnegative")
                results = [inputs[slot]]
            else:
                signature.require_counts(len(arguments), 0)
                slot = int(raw.specifier, 10)
                if slot < 0:
                    raise ValueError("output id must be nonnegative")
                if slot in outputs:
                    raise ValueError("duplicate output id")
                outputs[slot] = arguments
                results = []
            signature.check_outputs(results)
        else:
            statement = Statement(context, raw, signature)
            statement.verify_state(state)
            results = statement.execute(state, arguments)
        for name, result in zip(raw.outputs, results):
            if name in values:
                raise ValueError(f"value already defined: {name!r}")
            values[name] = result
    ids = sorted(outputs)
    if ids != list(range(len(ids))):
        raise ValueError("output ids must be contiguous from 0")
    return [value for slot in ids for value in outputs[slot]]
