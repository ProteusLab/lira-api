from python.lira import ir

from .values import Value


class StmtExecCtx:
    def __init__(
        self,
        shape: int,
        specifier: str,
        stmt_inputs: list[Value],
        stmt_outputs_types: list[int],
        snippet_inputs: list[Value],
        snippet_outputs: dict[int, Value],
    ) -> None:
        self.shape = shape
        self.specifier = specifier
        self.stmt_inputs = stmt_inputs
        self.stmt_outputs_types = stmt_outputs_types
        self.snippet_inputs = snippet_inputs
        self.snippet_outputs = snippet_outputs
