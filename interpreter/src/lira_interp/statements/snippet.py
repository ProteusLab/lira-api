from typing import Mapping

from lira import ir

from ..utils.extensions import context_requirements
from ..stmt import Statement, register
from ..utils.value import Value


@context_requirements
class ContextSnippet:
    snippets: Mapping[str, ir.StatementSeq]


@register("snippet")
class StatementSnippet(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        ContextSnippet.verify(context)
        self.seq = context.snippets[self.spec]
        self.context = context

    def _execute(self, state, inputs: list[Value]):
        from ..execute import execute

        return execute(self.context, state, self.seq, inputs)
