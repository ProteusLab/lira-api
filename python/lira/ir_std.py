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
    SNIPPET = "snippet"
    COND_PC = "cond.pc"
    COND_SYS_REG_READ = "cond.sys_reg.read"
    COND_SYS_REG_WRITE = "cond.sys_reg.write"
    OP = "op"
    FOP = "fop"
    ENV = "env"
    COND_ENV = "cond.env"
    READ = "read"
    COND_READ = "cond.read"
    WRITE = "write"
    COND_WRITE = "cond.write"
    REPLICATE = "replicate"
    INDEX = "index"
    EXTRACT_FIRST = "extract_first"
    EXTEND_ZERO = "extend_zero"
    EXTEND_ONES = "extend_ones"
    GATHER = "gather"
    CVI = "cvi"
    SCAN = "scan"
    FOLD = "fold"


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

class CondEnv:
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
    kind: ClassVar[StmtKind] = StmtKind.FOLD
    op: Operation
    args: list[str]

@dataclass
class StmtScan:
    kind: ClassVar[StmtKind] = StmtKind.SCAN
    op: Operation
    args: list[str]

@dataclass
class StmtAlias:
    semantic: Snippet
    args: list[str]
