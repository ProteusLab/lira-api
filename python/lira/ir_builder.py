# lira/builder.py
from typing import List, Optional, Dict, Tuple
from .ir import *
from .arch import *
from .ir_ops import *
from .ir_std import StmtKind


class Value:
    def __init__(self, name: str, width: int = 32):
        self.name = name
        self.width = width
        self.shape = Shape(1)

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"Value({self.name}, {self.width})"


class SeqBuilder:
    def __init__(self):
        self.stmts: List[Statement] = []
        self._temp_counter = 0

    def _new_temp(self, width: int = 32) -> Value:
        self._temp_counter += 1
        return Value(f"_t{self._temp_counter}", width)

    def _emit_op(self, op: Operation, inputs: List[str], out_bits: int,
                 shape: Shape = Shape(1)) -> Value:
        out = self._new_temp(out_bits)
        self.add_op(op, inputs, [out.name], shape)
        return out

    def check_width_match(self, a: Value, b: Value):
        if a.width != b.width:
            raise TypeError(f"width mismatch: {a.width} != {b.width}")

    # ------------------------------------------------------------------
    # NOTE: Building python/lira/ir_ops.py objects
    # ------------------------------------------------------------------
    def add(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Add(a.width), [a.name, b.name], a.width)

    def sub(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Sub(a.width), [a.name, b.name], a.width)

    def mul(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Mul(a.width), [a.name, b.name], a.width)

    def and_(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(And(a.width), [a.name, b.name], a.width)

    def orr(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Orr(a.width), [a.name, b.name], a.width)

    def xor(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Xor(a.width), [a.name, b.name], a.width)

    def lsl(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Lsl(a.width), [a.name, b.name], a.width)

    def lsr(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Lsr(a.width), [a.name, b.name], a.width)

    def asr(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Asr(a.width), [a.name, b.name], a.width)

    def slt(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Slt(a.width), [a.name, b.name], 1)

    def sle(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Sle(a.width), [a.name, b.name], 1)

    def sgt(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Sgt(a.width), [a.name, b.name], 1)

    def sge(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Sge(a.width), [a.name, b.name], 1)

    def ult(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Ult(a.width), [a.name, b.name], 1)

    def ule(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Ule(a.width), [a.name, b.name], 1)

    def ugt(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Ugt(a.width), [a.name, b.name], 1)

    def uge(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Uge(a.width), [a.name, b.name], 1)

    def eq(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Eq(a.width), [a.name, b.name], 1)

    def ne(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Ne(a.width), [a.name, b.name], 1)

    def rem_u(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(RemU(a.width), [a.name, b.name], a.width)

    def rem_s(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(RemS(a.width), [a.name, b.name], a.width)

    def ror(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Ror(a.width), [a.name, b.name], a.width)

    def rol(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(Rol(a.width), [a.name, b.name], a.width)

    def add_overflow(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(AddSOverflow(a.width), [a.name, b.name], 1)

    def sub_overflow(self, a: Value, b: Value) -> Value:
        self.check_width_match(a, b)
        return self._emit_op(SubSOverflow(a.width), [a.name, b.name], 1)

    def not_(self, a: Value) -> Value:
        return self._emit_op(Not(a.width), [a.name], a.width)

    def neg(self, a: Value) -> Value:
        return self._emit_op(Neg(a.width), [a.name], a.width)

    def popcnt(self, a: Value) -> Value:
        return self._emit_op(Popcnt(a.width), [a.name], a.width)

    def ctz(self, a: Value) -> Value:
        return self._emit_op(Ctz(a.width), [a.name], a.width)

    def clz(self, a: Value) -> Value:
        return self._emit_op(Clz(a.width), [a.name], a.width)

    def reverse(self, a: Value) -> Value:
        return self._emit_op(Reverse(a.width), [a.name], a.width)

    def extend_sign(self, a: Value, to_width: int) -> Value:
        if a.width >= to_width:
            raise ValueError(
                f"extend_sign: input width {a.width} >= output width {to_width}"
            )
        return self._emit_op(ExtendSign(a.width, to_width), [a.name], to_width)

    def extend_zero(self, a: Value, to_width: int) -> Value:
        if a.width >= to_width:
            raise ValueError(
                f"extend_zero: input width {a.width} >= output width {to_width}"
            )
        return self._emit_op(ExtendZero(a.width, to_width), [a.name], to_width)

    def extract_low(self, a: Value, out_width: int) -> Value:
        if out_width > a.width:
            raise ValueError(
                f"extract_low: output width {out_width} > input width {a.width}"
            )
        return self._emit_op(ExtractLow(a.width, out_width), [a.name], out_width)

    def div_u(self, a: Value, b: Value, default: Value) -> Value:
        self.check_width_match(a, b)
        if a.width != default.width:
            raise TypeError("div_u: default width mismatch")
        return self._emit_op(DivU(a.width), [a.name, b.name, default.name], a.width)

    def div_s(self, a: Value, b: Value, default: Value) -> Value:
        self.check_width_match(a, b)
        if a.width != default.width:
            raise TypeError("div_s: default width mismatch")
        return self._emit_op(DivS(a.width), [a.name, b.name, default.name], a.width)

    def select(self, cond: Value, true_val: Value, false_val: Value,
               shape: Shape = Shape(1)) -> Value:
        if cond.width != 1:
            raise TypeError("select: condition must be 1-bit")
        if true_val.width != false_val.width:
            raise TypeError("select: true and false branch widths mismatch")
        return self._emit_op(
            Select(true_val.width),
            [cond.name, true_val.name, false_val.name],
            true_val.width,
            shape,
        )

    # ------------------------------------------------------------------
    # Complex operations expressed via primitives
    # ------------------------------------------------------------------
    def extract(self, val: Value, lsb: Value, out_width: int) -> Value:
        self.check_width_match(val, lsb)
        return self.extract_low(self.lsr(val, lsb), out_width)

    def orr_shifted(self, base: Value, val: Value, lsb: Value) -> Value:
        self.check_width_match(base, lsb)
        if val.width > base.width:
            raise ValueError(
                f"orr_shifted: value width {val.width} > base width {base.width}"
            )
        if val.width < base.width:
            val = self.extend_zero(val, base.width)
        return self.orr(base, self.lsl(val, lsb))

    def insert(self, base: Value, val: Value, lsb: Value) -> Value:
        self.check_width_match(base, lsb)
        if val.width > base.width:
            raise ValueError(
                f"insert: value width {val.width} > base width {base.width}"
            )
        field_width = val.width
        if field_width < base.width:
            val = self.extend_zero(val, base.width)
        field = self.const((1 << field_width) - 1, base.width)
        mask = self.not_(self.lsl(field, lsb))
        return self.orr(self.and_(base, mask), self.lsl(val, lsb))

    def concat_hi_lo(self, hi: Value, lo: Value) -> Value:
        width = hi.width + lo.width
        low = self.extend_zero(lo, width)
        high = self.lsl(self.extend_zero(hi, width), self.const(lo.width, width))
        return self.orr(low, high)

    # ------------------------------------------------------------------
    # NOTE: Building python/lira/ir_std.py objects
    # ------------------------------------------------------------------
    def read(
        self, rf: RegisterFile, rsi: Value, shape: Shape = Shape(1),
        width: Optional[int] = None,
    ) -> Value:
        if width is None:
            width = rf.reg_size.lanes_base
        out = self._new_temp(width)
        stmt = Statement(shape, [out.name], [width], StmtKind.READ, rf.name, [rsi.name])
        self.stmts.append(stmt)
        return out

    def write(
        self, rf: RegisterFile, rsi: Value, value: Value, shape: Shape = Shape(1)
    ):
        stmt = Statement(shape, [], [], StmtKind.WRITE, rf.name, [rsi.name, value.name])
        self.stmts.append(stmt)

    def cond_write(
        self, rf: RegisterFile, rsi: Value, cond: Value,
        value: Value, shape: Shape = Shape(1)
    ):
        stmt = Statement(shape, [], [], StmtKind.COND_WRITE, rf.name,
                         [cond.name, rsi.name, value.name])
        self.stmts.append(stmt)

    def broadcast(self, value: Value, shape: Shape) -> Value:
        out = self._new_temp(value.width)
        stmt = Statement(
            shape, [out.name], [value.width], StmtKind.BROADCAST, "_", [value.name])
        self.stmts.append(stmt)
        return out

    def fold(self, operation: Operation, state: List[Value],
             vectors: List[Value], shape: Shape = Shape(1)) -> List[Value]:
        outputs = [self._new_temp(w) for w in operation.outputs]
        stmt = Statement(
            shape, [o.name for o in outputs], list(operation.outputs),
            StmtKind.FOLD_OP, operation.name,
            [v.name for v in state] + [v.name for v in vectors],
        )
        self.stmts.append(stmt)
        return outputs

    def gather(self, value: Value, idx: Value, on_false: Value,
               shape: Shape = Shape(1)) -> Value:
        out = self._new_temp(value.width)
        stmt = Statement(
            shape, [out.name], [value.width], StmtKind.GATHER, "_",
            [value.name, idx.name, on_false.name],
        )
        self.stmts.append(stmt)
        return out

    def snippet(self, snippet_name: str, args: List[Value],
                out_widths: List[int]) -> List[Value]:
        outs = [self._new_temp(w) for w in out_widths]
        stmt = Statement(
            Shape(1), [o.name for o in outs], list(out_widths),
            StmtKind.SNIPPET, snippet_name, [v.name for v in args],
        )
        self.stmts.append(stmt)
        return outs

    def sys_reg_read(
        self, sr: SystemRegister, field: SystemRegisterField,
        shape: Shape = Shape(1),
    ) -> Value:
        width = field.msb - field.lsb + 1
        out = self._new_temp(width)
        stmt = Statement(
            shape, [out.name], [width], StmtKind.SYS_REG_READ,
            f"{sr.name}.{field.name}", [],
        )
        self.stmts.append(stmt)
        return out

    def sys_reg_write(
        self, sr: SystemRegister, field: SystemRegisterField, value: Value,
        shape: Shape = Shape(1),
    ):
        width = field.msb - field.lsb + 1
        if value.width != width:
            raise ValueError(
                f"sys_reg_write: field {sr.name}.{field.name} width {width} "
                f"!= value width {value.width}"
            )
        stmt = Statement(
            shape, [], [], StmtKind.SYS_REG_WRITE,
            f"{sr.name}.{field.name}", [value.name],
        )
        self.stmts.append(stmt)

    def cond_sys_reg_read(
        self, sr: SystemRegister, field: SystemRegisterField,
        cond: Value, on_false: Value, shape: Shape = Shape(1),
    ) -> Value:
        width = field.msb - field.lsb + 1
        out = self._new_temp(width)
        stmt = Statement(
            shape, [out.name], [width], StmtKind.COND_SYS_REG_READ,
            f"{sr.name}.{field.name}", [cond.name, on_false.name],
        )
        self.stmts.append(stmt)
        return out

    def cond_sys_reg_write(
        self, sr: SystemRegister, field: SystemRegisterField,
        cond: Value, value: Value, shape: Shape = Shape(1),
    ):
        width = field.msb - field.lsb + 1
        if value.width != width:
            raise ValueError(
                f"cond_sys_reg_write: field {sr.name}.{field.name} width "
                f"{width} != value width {value.width}"
            )
        stmt = Statement(
            shape, [], [], StmtKind.COND_SYS_REG_WRITE,
            f"{sr.name}.{field.name}", [cond.name, value.name],
        )
        self.stmts.append(stmt)

    def cond_pc_read(self, cond: Value, fallback: Value) -> Value:
        out = self._new_temp(fallback.width)
        stmt = Statement(
            Shape(1), [out.name], [fallback.width],
            StmtKind.COND_PC_READ, "_", [cond.name, fallback.name],
        )
        self.stmts.append(stmt)
        return out

    def cond_pc_write(self, cond: Value, value: Value):
        stmt = Statement(
            Shape(1), [], [], StmtKind.COND_PC_WRITE, "_",
            [cond.name, value.name],
        )
        self.stmts.append(stmt)

    def const(self, value: int, width: int = 32) -> Value:
        out = self._new_temp(width)
        stmt = Statement(Shape(1), [out.name], [width], StmtKind.CONST, str(value), [])
        self.stmts.append(stmt)
        return out

    def dyn_const(self, name: str, width: int = 32) -> Value:
        out = self._new_temp(width)
        stmt = Statement(Shape(1), [out.name], [width], StmtKind.DYN_CONST, name, [])
        self.stmts.append(stmt)
        return out

    def env(
        self, env_func: EnvironmentFunction, inputs: List[Value],
        shape: Shape = Shape(1),
    ) -> List[Value]:
        outputs = [self._new_temp(w) for w in env_func.outputs]
        stmt = Statement(
            shape,
            [o.name for o in outputs],
            env_func.outputs,
            StmtKind.ENV,
            env_func.name,
            [v.name for v in inputs],
        )
        self.stmts.append(stmt)
        return outputs

    def cond_env(
        self,
        env_func: EnvironmentFunction,
        cond: Value,
        inputs: List[Value],
        on_false: List[Value],
        shape: Shape = Shape(1),
    ) -> List[Value]:
        outputs = [self._new_temp(w) for w in env_func.outputs]
        all_inputs = [cond.name] + [v.name for v in on_false] + [v.name for v in inputs]
        stmt = Statement(
            shape,
            [o.name for o in outputs],
            env_func.outputs,
            StmtKind.COND_ENV,
            env_func.name,
            all_inputs,
        )
        self.stmts.append(stmt)
        return outputs

    def input(self, idx: int, width: int = 32) -> Value:
        out = self._new_temp(width)
        stmt = Statement(Shape(1), [out.name], [width], StmtKind.INPUT, str(idx), [])
        self.stmts.append(stmt)
        return out

    def output(self, value: Value, idx: int):
        stmt = Statement(Shape(1), [], [], StmtKind.OUTPUT, str(idx), [value.name])
        self.stmts.append(stmt)

    # ------------------------------------------------------------------
    # NOTE: Others
    # ------------------------------------------------------------------
    def add_op(
        self,
        op: Operation,
        inputs: List[str],
        outputs: List[str],
        shape: Shape = Shape(1),
    ):
        out_types = op.outputs
        stmt = Statement(shape, outputs, out_types, StmtKind.OP, op.name, inputs)
        self.stmts.append(stmt)

    def op(self, operation: Operation, inputs: List[Value],
           shape: Shape = Shape(1)) -> Value:
        if len(operation.outputs) != 1:
            raise ValueError(
                f"Operation {operation.name} has {len(operation.outputs)} outputs, use op_multi"
            )
        return self._emit_op(operation, [v.name for v in inputs],
                             operation.outputs[0], shape)

    def op_multi(self, operation: Operation, inputs: List[Value]) -> List[Value]:
        outputs = [self._new_temp(w) for w in operation.outputs]
        self.add_op(operation, [v.name for v in inputs], [o.name for o in outputs])
        return outputs

    def op_g(self, op_name: str, inputs: List[Value], out_width: int,
             shape: Shape = Shape(1)) -> Value:
        return self.op_g_multi(op_name, inputs, [out_width], shape)[0]

    def op_g_multi(self, op_name: str, inputs: List[Value],
                   out_widths: List[int], shape: Shape = Shape(1)) -> List[Value]:
        outputs = [self._new_temp(w) for w in out_widths]
        stmt = Statement(
            shape, [o.name for o in outputs], list(out_widths),
            StmtKind.OP_G, op_name, [v.name for v in inputs],
        )
        self.stmts.append(stmt)
        return outputs

    def extract_first(self, value: Value, shape: Shape) -> Value:
        out = self._new_temp(value.width)
        stmt = Statement(
            shape, [out.name], [value.width], StmtKind.EXTRACT_FIRST, "_",
            [value.name],
        )
        self.stmts.append(stmt)
        return out

    def extend_zero_vec(self, value: Value, shape: Shape) -> Value:
        out = self._new_temp(value.width)
        stmt = Statement(
            shape, [out.name], [value.width], StmtKind.EXTEND_ZERO, "_",
            [value.name],
        )
        self.stmts.append(stmt)
        return out

    def extend_ones_vec(self, value: Value, shape: Shape) -> Value:
        out = self._new_temp(value.width)
        stmt = Statement(
            shape, [out.name], [value.width], StmtKind.EXTEND_ONES, "_",
            [value.name],
        )
        self.stmts.append(stmt)
        return out

    def scan(self, operation: Operation, state: List[Value],
             vectors: List[Value], shape: Shape) -> List[Value]:
        state_dim = len(state)
        if not 1 <= state_dim <= len(operation.outputs):
            raise ValueError(
                f"scan: operation {operation.name} must have at least one "
                f"state output"
            )
        out_widths = list(operation.outputs[state_dim:])
        outputs = [self._new_temp(w) for w in out_widths]
        stmt = Statement(
            shape, [o.name for o in outputs], out_widths,
            StmtKind.SCAN_OP, operation.name,
            [v.name for v in state] + [v.name for v in vectors],
        )
        self.stmts.append(stmt)
        return outputs

    def cvi(self, base: Value, enabled: Value, updates: Value,
            idx: Value, shape: Shape) -> Value:
        out = self._new_temp(base.width)
        stmt = Statement(
            shape, [out.name], [base.width], StmtKind.CVI, "_",
            [base.name, enabled.name, updates.name, idx.name],
        )
        self.stmts.append(stmt)
        return out

    def index(self, stride: int, width: int, shape: Shape) -> Value:
        out = self._new_temp(width)
        stmt = Statement(shape, [out.name], [width], StmtKind.INDEX, str(stride), [])
        self.stmts.append(stmt)
        return out

    # ------------------------------------------------------------------
    # Formatter statements, syntax statements
    # ------------------------------------------------------------------
    def string(self, text: str):
        stmt = Statement(Shape(1), [], [], StmtKind.STRING, text, [])
        self.stmts.append(stmt)

    def whitespace(self):
        stmt = Statement(Shape(1), [], [], StmtKind.WHITESPACE, "_", [])
        self.stmts.append(stmt)

    def dyn_string(self, name: str):
        stmt = Statement(Shape(1), [], [], StmtKind.DYN_STRING, name, [])
        self.stmts.append(stmt)

    def table_str(self, table: TableStr, index: Value):
        stmt = Statement(Shape(1), [], [], StmtKind.TABLE_STR, table.name, [index.name])
        self.stmts.append(stmt)

    def format_dec(self, value: Value):
        stmt = Statement(Shape(1), [], [], StmtKind.FORMAT, "dec", [value.name])
        self.stmts.append(stmt)

    def build(self) -> StatementSeq:
        return StatementSeq(self.stmts)

    def __iadd__(self, other: "SeqBuilder") -> "SeqBuilder":
        self.stmts.extend(other.stmts)
        self._temp_counter = max(self._temp_counter, other._temp_counter)
        return self


class SnippetBuilder:
    def __init__(self, name: str, attributes: Optional[List[Attribute]] = None):
        self.name = name
        self.attributes = attributes or []
        self.seq = SeqBuilder()
        self._op_cache: Dict[str, Operation] = {}

    def _cache_op(self, op_class, *args, **kwargs) -> Operation:
        op = op_class(*args, **kwargs)
        if op.name not in self._op_cache:
            self._op_cache[op.name] = op
        return self._op_cache[op.name]

    @property
    def operations_map(self) -> Dict[str, Operation]:
        return {op.name: op for op in self._op_cache.values()}

    # ------------------------------------------------------------------
    # NOTE: Building python/lira/ir_ops.py objects
    # ------------------------------------------------------------------
    def add(self, a: Value, b: Value) -> Value:
        self._cache_op(Add, a.width)
        return self.seq.add(a, b)

    def sub(self, a: Value, b: Value) -> Value:
        self._cache_op(Sub, a.width)
        return self.seq.sub(a, b)

    def mul(self, a: Value, b: Value) -> Value:
        self._cache_op(Mul, a.width)
        return self.seq.mul(a, b)

    def and_(self, a: Value, b: Value) -> Value:
        self._cache_op(And, a.width)
        return self.seq.and_(a, b)

    def orr(self, a: Value, b: Value) -> Value:
        self._cache_op(Orr, a.width)
        return self.seq.orr(a, b)

    def xor(self, a: Value, b: Value) -> Value:
        self._cache_op(Xor, a.width)
        return self.seq.xor(a, b)

    def lsl(self, a: Value, b: Value) -> Value:
        self._cache_op(Lsl, a.width)
        return self.seq.lsl(a, b)

    def lsr(self, a: Value, b: Value) -> Value:
        self._cache_op(Lsr, a.width)
        return self.seq.lsr(a, b)

    def asr(self, a: Value, b: Value) -> Value:
        self._cache_op(Asr, a.width)
        return self.seq.asr(a, b)

    def slt(self, a: Value, b: Value) -> Value:
        self._cache_op(Slt, a.width)
        return self.seq.slt(a, b)

    def sle(self, a: Value, b: Value) -> Value:
        self._cache_op(Sle, a.width)
        return self.seq.sle(a, b)

    def sgt(self, a: Value, b: Value) -> Value:
        self._cache_op(Sgt, a.width)
        return self.seq.sgt(a, b)

    def sge(self, a: Value, b: Value) -> Value:
        self._cache_op(Sge, a.width)
        return self.seq.sge(a, b)

    def ult(self, a: Value, b: Value) -> Value:
        self._cache_op(Ult, a.width)
        return self.seq.ult(a, b)

    def ule(self, a: Value, b: Value) -> Value:
        self._cache_op(Ule, a.width)
        return self.seq.ule(a, b)

    def ugt(self, a: Value, b: Value) -> Value:
        self._cache_op(Ugt, a.width)
        return self.seq.ugt(a, b)

    def uge(self, a: Value, b: Value) -> Value:
        self._cache_op(Uge, a.width)
        return self.seq.uge(a, b)

    def eq(self, a: Value, b: Value) -> Value:
        self._cache_op(Eq, a.width)
        return self.seq.eq(a, b)

    def ne(self, a: Value, b: Value) -> Value:
        self._cache_op(Ne, a.width)
        return self.seq.ne(a, b)

    def rem_u(self, a: Value, b: Value) -> Value:
        self._cache_op(RemU, a.width)
        return self.seq.rem_u(a, b)

    def rem_s(self, a: Value, b: Value) -> Value:
        self._cache_op(RemS, a.width)
        return self.seq.rem_s(a, b)

    def ror(self, a: Value, b: Value) -> Value:
        self._cache_op(Ror, a.width)
        return self.seq.ror(a, b)

    def rol(self, a: Value, b: Value) -> Value:
        self._cache_op(Rol, a.width)
        return self.seq.rol(a, b)

    def add_overflow(self, a: Value, b: Value) -> Value:
        self._cache_op(AddSOverflow, a.width)
        return self.seq.add_overflow(a, b)

    def sub_overflow(self, a: Value, b: Value) -> Value:
        self._cache_op(SubSOverflow, a.width)
        return self.seq.sub_overflow(a, b)

    def not_(self, a: Value) -> Value:
        self._cache_op(Not, a.width)
        return self.seq.not_(a)

    def neg(self, a: Value) -> Value:
        self._cache_op(Neg, a.width)
        return self.seq.neg(a)

    def popcnt(self, a: Value) -> Value:
        self._cache_op(Popcnt, a.width)
        return self.seq.popcnt(a)

    def ctz(self, a: Value) -> Value:
        self._cache_op(Ctz, a.width)
        return self.seq.ctz(a)

    def clz(self, a: Value) -> Value:
        self._cache_op(Clz, a.width)
        return self.seq.clz(a)

    def reverse(self, a: Value) -> Value:
        self._cache_op(Reverse, a.width)
        return self.seq.reverse(a)

    def extend_sign(self, a: Value, to_width: int) -> Value:
        self._cache_op(ExtendSign, a.width, to_width)
        return self.seq.extend_sign(a, to_width)

    def extend_zero(self, a: Value, to_width: int) -> Value:
        self._cache_op(ExtendZero, a.width, to_width)
        return self.seq.extend_zero(a, to_width)

    def extract_low(self, a: Value, out_width: int) -> Value:
        self._cache_op(ExtractLow, a.width, out_width)
        return self.seq.extract_low(a, out_width)

    def div_u(self, a: Value, b: Value, default: Value) -> Value:
        self._cache_op(DivU, a.width)
        return self.seq.div_u(a, b, default)

    def div_s(self, a: Value, b: Value, default: Value) -> Value:
        self._cache_op(DivS, a.width)
        return self.seq.div_s(a, b, default)

    def select(self, cond: Value, true_val: Value, false_val: Value,
               shape: Shape = Shape(1)) -> Value:
        self._cache_op(Select, true_val.width)
        return self.seq.select(cond, true_val, false_val, shape)

    def extract(self, val: Value, lsb: Value, out_width: int) -> Value:
        self._cache_op(Lsr, val.width)
        self._cache_op(ExtractLow, val.width, out_width)
        return self.seq.extract(val, lsb, out_width)

    def orr_shifted(self, base: Value, val: Value, lsb: Value) -> Value:
        if val.width < base.width:
            self._cache_op(ExtendZero, val.width, base.width)
        self._cache_op(Lsl, base.width)
        self._cache_op(Orr, base.width)
        return self.seq.orr_shifted(base, val, lsb)

    def insert(self, base: Value, val: Value, lsb: Value) -> Value:
        if val.width < base.width:
            self._cache_op(ExtendZero, val.width, base.width)
        self._cache_op(Lsl, base.width)
        self._cache_op(Not, base.width)
        self._cache_op(And, base.width)
        self._cache_op(Orr, base.width)
        return self.seq.insert(base, val, lsb)

    def concat_hi_lo(self, hi: Value, lo: Value) -> Value:
        width = hi.width + lo.width
        self._cache_op(ExtendZero, lo.width, width)
        self._cache_op(ExtendZero, hi.width, width)
        self._cache_op(Lsl, width)
        self._cache_op(Orr, width)
        return self.seq.concat_hi_lo(hi, lo)

    # ------------------------------------------------------------------
    # NOTE: Building python/lira/ir_std.py objects
    # ------------------------------------------------------------------
    def read(
        self, rf: RegisterFile, rsi: Value, shape: Shape = Shape(1),
        width: Optional[int] = None,
    ) -> Value:
        return self.seq.read(rf, rsi, shape, width)

    def write(
        self, rf: RegisterFile, rsi: Value, value: Value, shape: Shape = Shape(1)
    ):
        self.seq.write(rf, rsi, value, shape)

    def cond_write(
        self, rf: RegisterFile, rsi: Value, cond: Value,
        value: Value, shape: Shape = Shape(1)
    ):
        self.seq.cond_write(rf, rsi, cond, value, shape)

    def broadcast(self, value: Value, shape: Shape) -> Value:
        return self.seq.broadcast(value, shape)

    def fold(self, operation: Operation, state: List[Value],
             vectors: List[Value], shape: Shape = Shape(1)) -> List[Value]:
        self._op_cache[operation.name] = operation
        return self.seq.fold(operation, state, vectors, shape)

    def gather(self, value: Value, idx: Value, on_false: Value,
               shape: Shape = Shape(1)) -> Value:
        return self.seq.gather(value, idx, on_false, shape)

    def snippet(self, snippet_name: str, args: List[Value],
                out_widths: List[int]) -> List[Value]:
        return self.seq.snippet(snippet_name, args, out_widths)

    def sys_reg_read(
        self, sr: SystemRegister, field: SystemRegisterField,
        shape: Shape = Shape(1),
    ) -> Value:
        return self.seq.sys_reg_read(sr, field, shape)

    def sys_reg_write(
        self, sr: SystemRegister, field: SystemRegisterField, value: Value,
        shape: Shape = Shape(1),
    ):
        self.seq.sys_reg_write(sr, field, value, shape)

    def cond_sys_reg_read(
        self, sr: SystemRegister, field: SystemRegisterField,
        cond: Value, on_false: Value, shape: Shape = Shape(1),
    ) -> Value:
        return self.seq.cond_sys_reg_read(sr, field, cond, on_false, shape)

    def cond_sys_reg_write(
        self, sr: SystemRegister, field: SystemRegisterField,
        cond: Value, value: Value, shape: Shape = Shape(1),
    ):
        self.seq.cond_sys_reg_write(sr, field, cond, value, shape)

    def cond_pc_read(self, cond: Value, fallback: Value) -> Value:
        return self.seq.cond_pc_read(cond, fallback)

    def cond_pc_write(self, cond: Value, value: Value):
        self.seq.cond_pc_write(cond, value)

    def const(self, value: int, width: int = 32) -> Value:
        return self.seq.const(value, width)

    def dyn_const(self, name: str, width: int = 32) -> Value:
        return self.seq.dyn_const(name, width)

    def env(
        self, env_func: EnvironmentFunction, inputs: List[Value],
        shape: Shape = Shape(1),
    ) -> List[Value]:
        return self.seq.env(env_func, inputs, shape)

    def cond_env(
        self,
        env_func: EnvironmentFunction,
        cond: Value,
        inputs: List[Value],
        on_false: List[Value],
        shape: Shape = Shape(1),
    ) -> List[Value]:
        return self.seq.cond_env(env_func, cond, inputs, on_false, shape)

    def input(self, idx: int, width: int = 32) -> Value:
        return self.seq.input(idx, width)

    def output(self, value: Value, idx: int):
        self.seq.output(value, idx)

    def op_g(self, op_name: str, inputs: List[Value], out_width: int,
             shape: Shape = Shape(1)) -> Value:
        return self.seq.op_g(op_name, inputs, out_width, shape)

    def op_g_multi(self, op_name: str, inputs: List[Value],
                   out_widths: List[int], shape: Shape = Shape(1)) -> List[Value]:
        return self.seq.op_g_multi(op_name, inputs, out_widths, shape)

    def extract_first(self, value: Value, shape: Shape) -> Value:
        return self.seq.extract_first(value, shape)

    def extend_zero_vec(self, value: Value, shape: Shape) -> Value:
        return self.seq.extend_zero_vec(value, shape)

    def extend_ones_vec(self, value: Value, shape: Shape) -> Value:
        return self.seq.extend_ones_vec(value, shape)

    def scan(self, operation: Operation, state: List[Value],
             vectors: List[Value], shape: Shape) -> List[Value]:
        self._op_cache[operation.name] = operation
        return self.seq.scan(operation, state, vectors, shape)

    def cvi(self, base: Value, enabled: Value, updates: Value,
            idx: Value, shape: Shape) -> Value:
        return self.seq.cvi(base, enabled, updates, idx, shape)

    def index(self, stride: int, width: int, shape: Shape) -> Value:
        return self.seq.index(stride, width, shape)

    def string(self, text: str):
        self.seq.string(text)

    def whitespace(self):
        self.seq.whitespace()

    def dyn_string(self, name: str):
        self.seq.dyn_string(name)

    def table_str(self, table: TableStr, index: Value):
        self.seq.table_str(table, index)

    def format_dec(self, value: Value):
        self.seq.format_dec(value)

    # ------------------------------------------------------------------
    # NOTE: Others
    # ------------------------------------------------------------------
    def op(self, operation: Operation, inputs: List[Value],
           shape: Shape = Shape(1)) -> Value:
        self._op_cache[operation.name] = operation
        return self.seq.op(operation, inputs, shape)

    def op_multi(self, operation: Operation, inputs: List[Value]) -> List[Value]:
        return self.seq.op_multi(operation, inputs)

    def build(self) -> Snippet:
        return Snippet(self.name, self.attributes, self.seq.build())


class InstructionBuilder:
    def __init__(
        self,
        name: str,
        operand_sizes: List[int],
        operand_names: List[str],
        encoding: InstructionEncoding,
        semantic: Snippet,
        syntaxes: Optional[List[InstructionSyntax]] = None,
    ):
        self.name = name
        self.operand_sizes = operand_sizes
        self.operand_names = operand_names
        self.encoding = encoding
        self.syntaxes = syntaxes or []
        self.semantic = semantic

    def add_syntax(self, mnemonic: str, condition: str, syntax: str):
        self.syntaxes.append(InstructionSyntax(mnemonic, condition, syntax))
        return self

    def build(self) -> Instruction:
        return Instruction(
            name=self.name,
            attributes=[],
            operand_sizes=self.operand_sizes,
            operand_names=self.operand_names,
            encoding=self.encoding,
            syntaxes=self.syntaxes,
            semantic=self.semantic.name,
        )


class ArchBuilder:
    def __init__(
        self,
        name: str,
        pc: Register,
        attributes: Optional[List[Attribute]] = None,
    ):
        self.name = name
        self.attributes = attributes or []
        self.pc = pc
        self.register_files: List[RegisterFile] = []
        self.system_registers: List[SystemRegister] = []
        self.environment_functions: List[EnvironmentFunction] = []
        self.tables_int: List[TableInt] = []
        self.tables_str: List[TableStr] = []
        self.operations: List[Operation] = []
        self.snippets: List[Snippet] = []
        self.instructions: List[Instruction] = []

    def add_register_file(self, rf: RegisterFile):
        self.register_files.append(rf)
        return self

    def add_system_register(self, sr: SystemRegister):
        self.system_registers.append(sr)
        return self

    def add_env_func(self, env: EnvironmentFunction):
        self.environment_functions.append(env)
        return self

    def add_table_int(self, table: TableInt):
        self.tables_int.append(table)
        return self

    def add_table_str(self, table: TableStr):
        self.tables_str.append(table)
        return self

    def add_operation(self, op: Operation):
        self.operations.append(op)
        return self

    def add_snippet(self, snippet: Snippet):
        self.snippets.append(snippet)
        return self

    def add_instruction(self, instr: Instruction):
        self.instructions.append(instr)
        return self

    def build(self) -> Arch:
        return Arch(
            name=self.name,
            attributes=self.attributes,
            register_files=self.register_files,
            system_registers=self.system_registers,
            environment_functions=self.environment_functions,
            tables_int=self.tables_int,
            tables_str=self.tables_str,
            operations=self.operations,
            snippets=self.snippets,
            instructions=self.instructions,
            pc=self.pc,
        )
