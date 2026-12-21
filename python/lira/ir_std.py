from .ir import *
from .arch import *

from dataclasses import dataclass
from enum import Enum
from typing import ClassVar


class StmtKind(str, Enum):
    INPUT = "input"
    OUTPUT = "output"
    CONST = "const"
    DYN_CONST = "dyn_const"
    OP = "op"
    OP_G = "op.g"
    FOLD_OP = "fold.op"
    SCAN_OP = "scan.op"
    ENV = "env"
    COND_ENV = "cond.env"
    SNIPPET = "snippet"
    INDEX = "index"
    BROADCAST = "broadcast"
    EXTRACT_FIRST = "extract_first"
    EXTEND_ZERO = "extend_zero"
    EXTEND_ONES = "extend_ones"
    GATHER = "gather"
    CVI = "cvi"
    READ = "read"
    WRITE = "write"
    COND_WRITE = "cond.write"
    SYS_REG_READ = "sys_reg.read"
    COND_SYS_REG_READ = "cond.sys_reg.read"
    SYS_REG_WRITE = "sys_reg.write"
    COND_SYS_REG_WRITE = "cond.sys_reg.write"
    COND_PC_READ = "cond.pc.read"
    COND_PC_WRITE = "cond.pc.write"
    STRING = "string"
    WHITESPACE = "whitespace"
    DYN_STRING = "dyn_string"
    TABLE_STR = "table_str"
    FORMAT = "format"


@dataclass
class StmtInput:
    kind: ClassVar[StmtKind] = StmtKind.INPUT
    id_: int

@dataclass
class StmtOutput:
    kind: ClassVar[StmtKind] = StmtKind.OUTPUT
    id_: int
    value: str

@dataclass
class StmtRead:
    kind: ClassVar[StmtKind] = StmtKind.READ
    rf: RegisterFile
    rsi: str

@dataclass
class StmtWrite:
    kind: ClassVar[StmtKind] = StmtKind.WRITE
    rf: RegisterFile
    rsi: str
    value: str

@dataclass
class StmtOp:
    kind: ClassVar[StmtKind] = StmtKind.OP
    op: Operation
    args: list[str]

@dataclass
class StmtEnv:
    kind: ClassVar[StmtKind] = StmtKind.ENV
    env: EnvironmentFunction
    args: list[str]

@dataclass
class StmtCondEnv:
    kind: ClassVar[StmtKind] = StmtKind.COND_ENV
    env: EnvironmentFunction
    cond: str
    on_false: list[str]
    inputs: list[str]

@dataclass
class StmtIndex:
    kind: ClassVar[StmtKind] = StmtKind.INDEX

@dataclass
class StmtConst:
    kind: ClassVar[StmtKind] = StmtKind.CONST
    value: int

@dataclass
class StmtDynConst:
    kind: ClassVar[StmtKind] = StmtKind.DYN_CONST
    name: str

@dataclass
class StmtGather:
    kind: ClassVar[StmtKind] = StmtKind.GATHER
    value: str
    index: str
    default: str

@dataclass
class StmtFold:
    kind: ClassVar[StmtKind] = StmtKind.FOLD_OP
    op: Operation
    args: list[str]

@dataclass
class StmtScan:
    kind: ClassVar[StmtKind] = StmtKind.SCAN_OP
    op: Operation
    args: list[str]

@dataclass
class StmtSnippet:
    kind: ClassVar[StmtKind] = StmtKind.SNIPPET
    snippet: Snippet
    args: list[str]
