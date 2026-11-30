from dataclasses import dataclass
from typing import Callable, Mapping

from ..utils.extensions import context_requirements
from ..utils.signatures import Signature
from ..context import State
from ..stmt import Statement, register
from ..utils.value import BV
from ._shared import lanewise


@context_requirements
class ContextEnv:
    envs: Mapping[str, "EnvironmentFunction"]


@dataclass(frozen=True)
class EnvironmentFunction:
    inputs: tuple[int, ...]
    outputs: tuple[int, ...]
    func: Callable[[State, list[BV]], list[BV]]

    def __call__(self, state: State, inputs: list[BV]) -> list[BV]:
        return self.func(state, inputs)


def _resolve_function(context, spec):
    ContextEnv.verify(context)
    func = context.envs[spec]
    if not callable(func):
        raise TypeError(f"environment function is not callable: {spec!r}")
    return func


@register("env")
class StatementEnv(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        self.func = _resolve_function(context, self.spec)
        signature.check(Signature.lanewise(self.func.inputs, self.func.outputs, self.shape))

    def _execute(self, state, inputs):
        return lanewise(self.shape, self.outputs_types, inputs, lambda args: self.func(state, args))


@register("cond.env")
class StatementCondEnv(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        self.func = _resolve_function(context, self.spec)
        expected = Signature.lanewise(self.func.inputs, self.func.outputs, self.shape)
        signature.check(expected.conditional(self.shape))

    def _execute(self, state, inputs):
        args_start = 1 + len(self.outputs_types)

        def call(lane):
            if lane[0].value:
                return self.func(state, lane[args_start:])
            return lane[1:args_start]

        return lanewise(self.shape, self.outputs_types, inputs, call)
