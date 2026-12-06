from typing import ClassVar, Dict, Optional, TypeVar
from dataclasses import dataclass
from enum import Enum

from .ir import *

OperationT = TypeVar("OperationT", bound="Operation")

@dataclass
class Attribute:
    name: str
    value: str

@dataclass
class Component:
    name: str
    attributes: list[Attribute]

@dataclass
class Snippet(Component):
    seq: StatementSeq

class SnippetKind(Enum):
    DECODE = "decode"
    ENCODE = "encode"
    SYNTAX = "syntax"
    CONSTRAINT = "constraint"
    SEMANTIC = "semantic"

    @property
    def attribute(self) -> Attribute:
        return Attribute('kind', self.value)

@dataclass
class Operation(Component):
    inputs: list[int]
    outputs: list[int]
    semantic_base: Optional[str] = None
    semantic_func: Optional[str] = None # Snippet
    semantic_table: Optional[str] = None # TableInt

    typed_ops: ClassVar[Dict[str, type]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        sb = getattr(cls, "op_base", None)
        if sb is not None:
            Operation.typed_ops[sb] = cls

    def _restore_from(self: "OperationT", other: "Operation") -> "OperationT":
        self.name = other.name
        self.attributes = other.attributes
        self.semantic_func = other.semantic_func
        self.semantic_table = other.semantic_table
        return self

    def __eq__(self, other):
        if not isinstance(other, Operation):
            return NotImplemented
        return (self.name, self.attributes, self.inputs, self.outputs,
                self.semantic_base, self.semantic_func,
                self.semantic_table) == \
               (other.name, other.attributes, other.inputs, other.outputs,
                other.semantic_base, other.semantic_func,
                other.semantic_table)


@dataclass
class Register(Component):
    width: Shape

    def __init__(self, name, width, attributes: Optional[list[Attribute]] = None):
        super().__init__(name=name, attributes=attributes if attributes is not None else [])
        self.width = width

@dataclass
class RegisterFile(Component):
    reg_size: Shape
    regs: list[Register]

    def __post_init__(self) -> None:
        if not self.regs:
            raise ValueError(
                f"register file '{self.name}' must contain at least one register"
            )
        for reg in self.regs:
            if reg.width != self.reg_size:
                raise ValueError(
                    f"register file '{self.name}': register '{reg.name}' "
                    "width does not match reg_size"
                )

    def reg_names(self) -> list[str]:
        return [r.name for r in self.regs]

    def regs_num(self) -> int:
        return len(self.regs)

@dataclass
class EnvironmentFunction(Component):
    inputs: list[int]
    outputs: list[int]

@dataclass
class SystemRegisterField(Component):
    lsb: int
    msb: int
@dataclass
class SystemRegister(Component):
    size: int
    fields: list[SystemRegisterField]

@dataclass
class TableInt(Component):
    values: list[int]

@dataclass
class TableStr(Component):
    values: list[str]

@dataclass
class InstructionEncoding:
    encoded_size: int
    # Used to reuse same encode/constraint_decode for multiple instructions
    const_encoding_part: int
    const_mask: int
    # `[encoding_size -> operand_size]`
    decode: list[str] # Snippet
    # `[operand_size] -> encoding_size`
    encode: str # Snippet
    # `[encoding_size -> 1]`
    constraint_decode: str # Snippet
    # `[operand_size] -> 1`
    constraint_encode: str # Snippet

@dataclass
class InstructionSyntax:
    mnemonic: str
    condition: str # Snippet
    syntax: str # Snippet

@dataclass
class Instruction(Component):
    operand_sizes: list[int]
    operand_names: list[str]

    encoding: InstructionEncoding
    syntaxes: list[InstructionSyntax]

    semantic: str # Snippet


@dataclass
class Arch(Component):
    # Constant Architecture part
    register_files: list[RegisterFile]
    pc: Register
    system_registers: list[SystemRegister]
    environment_functions: list[EnvironmentFunction]

    # Variable Architecture part
    # Same architecture can be defined with different instruction grouping
    tables_int: list[TableInt]
    tables_str: list[TableStr]
    operations: list[Operation]
    snippets: list[Snippet]
    instructions: list[Instruction]

    def __post_init__(self) -> None:
        self._rf = {rf.name: rf for rf in self.register_files}
        self._sr = {sr.name: sr for sr in self.system_registers}
        self._env = {ef.name: ef for ef in self.environment_functions}
        self._tables = {ti.name: ti for ti in self.tables_int}
        self._tables_str = {ts.name: ts for ts in self.tables_str}
        self._op = {op.name: op for op in self.operations}
        self._snippet = {sn.name: sn for sn in self.snippets}
        self._instr = {ins.name: ins for ins in self.instructions}

    def register_file(self, name: str) -> RegisterFile:
        return self._rf[name]

    def system_register(self, name: str) -> SystemRegister:
        return self._sr[name]

    def env_function(self, name: str) -> EnvironmentFunction:
        return self._env[name]

    def table_int(self, name: str) -> TableInt:
        return self._tables[name]

    def table_str(self, name: str) -> TableStr:
        return self._tables_str[name]

    def operation(self, name: str) -> Operation:
        return self._op[name]

    def snippet(self, name: str) -> Snippet:
        return self._snippet[name]

    def instruction(self, name: str) -> Instruction:
        return self._instr[name]
