from python.lira import arch, ir_ops
from python.lira.ir_ops import (
    Add,
    AddSOverflow,
    AddUOverflow,
    And,
    Asr,
    Clz,
    ConcatHiLo,
    Ctz,
    DivS,
    DivU,
    Eq,
    ExtendSign,
    ExtendZero,
    Extract,
    ExtractLow,
    Insert,
    Lsl,
    Lsr,
    Mul,
    Ne,
    Neg,
    Not,
    Orr,
    OrrShifted,
    Popcnt,
    RemS,
    RemU,
    Reverse,
    Rol,
    Ror,
    Select,
    Sge,
    Sgt,
    Sle,
    Slt,
    Sub,
    SubSOverflow,
    SubUOverflow,
    Uge,
    Ugt,
    Ule,
    Ult,
    Xor,
)

from .values import BV, bv2s, bv2u, i2bv


def resolve_operation(
    name: str, out_width: int, in_widths: list[int]
) -> "OperationsRef":
    cls = ir_ops.from_name(name)
    if cls is None:
        raise ValueError(
            f"unknown operation: {name!r} "
            f"(see docs/ops.md for the list of standard operations)"
        )

    op = arch.Operation(
        name, [], list(in_widths), [out_width], semantic_base=cls.op_base.value
    )

    try:
        typed = ir_ops.from_operation(op)
    except ir_ops.TypeCheckError as exc:
        raise ValueError(f"operation {name!r}: {exc}") from exc
    if list(typed.inputs) != list(in_widths) or list(typed.outputs) != [out_width]:
        raise ValueError(
            f"operation {name!r}: widths {in_widths} -> {out_width} do not match "
            f"the signature of {cls.op_base.value!r} ({typed.inputs} -> {typed.outputs})"
        )
    return OperationsRef(typed)


class OperationsRef:
    def __init__(self, op: arch.Operation) -> None:
        self.op = op

    def __getattr__(self, item):
        return getattr(self.op, item)

    def eval(self, args: list[BV]) -> list[BV]:
        impl = getattr(type(self.op), "_ref_impl", None)
        if impl is None:
            raise NotImplementedError(
                f"no reference implementation for operation {self.op.name!r}"
            )
        return [i2bv(impl(args), self.op.outputs[0])]


# Reference implementations for the standard operations.

def _lsl(a: BV, b: int) -> int:
    # lsl(a, b) = bv2u(a) * 2**bv2u(b); note: huge shift -> 0.
    return bv2u(a) * (1 << b) if b < a.width else 0


def _lsr(a: BV, b: int) -> int:
    # lsr(a, b) = bv2u(a) / 2**bv2u(b); note: huge shift -> 0.
    return bv2u(a) // (1 << b) if b < a.width else 0


def _asr(a: BV, b: int) -> int:
    # asr(a, b) = bv2s(a) / 2**bv2u(b); note: huge shift -> sign fill.
    return bv2s(a) // (1 << b) if b < a.width else (0 if bv2s(a) >= 0 else -1)


def _extend_zero(args: tuple[BV, ...]) -> int:
    # extend_zero(a) = i2bv(bv2u(a)); the final i2bv is applied in OperationsRef.eval.
    return bv2u(args[0])


def _extend_sign(args: tuple[BV, ...]) -> int:
    # extend_sign(a) = i2bv(bv2s(a)); the final i2bv is applied in OperationsRef.eval.
    return bv2s(args[0])


def _extract_low(args: tuple[BV, ...]) -> int:
    # extract_low(a) = i2bv(bv2u(a)); the final i2bv is applied in OperationsRef.eval.
    return bv2u(args[0])


Not._ref_impl = lambda args: ~args[0].value
Neg._ref_impl = lambda args: -args[0].value
Popcnt._ref_impl = lambda args: args[0].value.bit_count()
Clz._ref_impl = lambda args: args[0].width - args[0].value.bit_length()

Ctz._ref_impl = lambda args: (
    args[0].width
    if args[0].value == 0
    else (args[0].value & -args[0].value).bit_length() - 1
)

Reverse._ref_impl = lambda args: int(
    format(args[0].value, f"0{args[0].width}b")[::-1], 2
)

Add._ref_impl = lambda args: args[0].value + args[1].value
Sub._ref_impl = lambda args: args[0].value - args[1].value
Mul._ref_impl = lambda args: args[0].value * args[1].value
And._ref_impl = lambda args: args[0].value & args[1].value
Orr._ref_impl = lambda args: args[0].value | args[1].value
Xor._ref_impl = lambda args: args[0].value ^ args[1].value

Lsl._ref_impl = lambda args: _lsl(args[0], bv2u(args[1]))
Lsr._ref_impl = lambda args: _lsr(args[0], bv2u(args[1]))
Asr._ref_impl = lambda args: _asr(args[0], bv2u(args[1]))

RemU._ref_impl = lambda args: (
    args[0].value if args[1].value == 0 else args[0].value % args[1].value
)
DivU._ref_impl = lambda args: (
    args[2].value if args[1].value == 0 else args[0].value // args[1].value
)

Eq._ref_impl = lambda args: args[0].value == args[1].value
Ne._ref_impl = lambda args: args[0].value != args[1].value
Slt._ref_impl = lambda args: bv2s(args[0]) < bv2s(args[1])
Sle._ref_impl = lambda args: bv2s(args[0]) <= bv2s(args[1])
Sgt._ref_impl = lambda args: bv2s(args[0]) > bv2s(args[1])
Sge._ref_impl = lambda args: bv2s(args[0]) >= bv2s(args[1])
Ult._ref_impl = lambda args: args[0].value < args[1].value
Ule._ref_impl = lambda args: args[0].value <= args[1].value
Ugt._ref_impl = lambda args: args[0].value > args[1].value
Uge._ref_impl = lambda args: args[0].value >= args[1].value

ExtendSign._ref_impl = _extend_sign
ExtendZero._ref_impl = _extend_zero
ExtractLow._ref_impl = _extract_low

# select(cond, a, b) = if bv2bool(cond) then a else b.
Select._ref_impl = lambda args: args[1].value if args[0].value else args[2].value


def _rol(args: tuple[BV, ...]) -> int:
    # rol<N>(a, b) = lsl(a, b%N) | lsr(a, N - b%N).
    n = args[0].width
    k = bv2u(args[1]) % n
    return _lsl(args[0], k) | _lsr(args[0], n - k)


def _ror(args: tuple[BV, ...]) -> int:
    # ror<N>(a, b) = lsr(a, b%N) | lsl(a, N - b%N).
    n = args[0].width
    k = bv2u(args[1]) % n
    return _lsr(args[0], k) | _lsl(args[0], n - k)


def _concat_hi_lo(args: tuple[BV, ...]) -> int:
    # concat_hi_lo<_, _, L>(a, b) = bv2u(a) * 2**L + bv2u(b).
    a, b = args
    return a.value * (1 << b.width) + b.value


def _extract(args: tuple[BV, ...]) -> int:
    # extract(val, lsb) = extract_low(lsr(val, lsb)).
    val, lsb = args
    return _extract_low((BV(val.width, _lsr(val, bv2u(lsb))),))


def _orr_shifted(args: tuple[BV, ...]) -> int:
    # orr_shifted(base, val, lsb) = orr(base, lsl(extend_zero(val), lsb)).
    base, val, lsb = args
    return base.value | _lsl(BV(base.width, bv2u(val)), bv2u(lsb))


def _insert(args: tuple[BV, ...]) -> int:
    # insert<_, M>(base, val, lsb) =
    #     orr(and(base, ~((2**M - 1) * 2**lsb)), lsl(extend_zero(val), lsb)).
    base, val, lsb = args
    field = ((1 << val.width) - 1) << bv2u(lsb)  # (2**M - 1) * 2**lsb
    return (base.value & ~field) | _lsl(BV(base.width, bv2u(val)), bv2u(lsb))


def _div_s(args: tuple[BV, ...]) -> int:
    # div_s(a, b, d) = if b != 0 then bv2s(a) / bv2s(b) else d
    if args[1].value == 0:
        return args[2].value
    x, y = bv2s(args[0]), bv2s(args[1])
    return abs(x) // abs(y) * (-1 if (x < 0) != (y < 0) else 1)


def _rem_s(args: tuple[BV, ...]) -> int:
    # rem_s(a, b) = a - b * div_s(a, b, *);
    # NOTE: rem(a, 0) = a.
    if args[1].value == 0:
        return args[0].value
    x, y = bv2s(args[0]), bv2s(args[1])
    q = abs(x) // abs(y) * (-1 if (x < 0) != (y < 0) else 1)  # div_s(a, b, *)
    return x - y * q


def _add_s_overflow(args: tuple[BV, ...]) -> int:
    # add_s_overflow(a, b) = (bv2s(a) + bv2s(b)) != bv2s(i2bv(bv2s(a) + bv2s(b))).
    n = args[0].width
    exact = bv2s(args[0]) + bv2s(args[1])
    return exact != bv2s(i2bv(exact, n))


def _sub_s_overflow(args: tuple[BV, ...]) -> int:
    # sub_s_overflow(a, b) = (bv2s(a) - bv2s(b)) != bv2s(i2bv(bv2s(a) - bv2s(b))).
    n = args[0].width
    exact = bv2s(args[0]) - bv2s(args[1])
    return exact != bv2s(i2bv(exact, n))


def _add_u_overflow(args: tuple[BV, ...]) -> int:
    # add_u_overflow(a, b) = (bv2u(a) + bv2u(b)) != bv2u(i2bv(bv2u(a) + bv2u(b))).
    n = args[0].width
    exact = args[0].value + args[1].value
    return exact != i2bv(exact, n).value


def _sub_u_overflow(args: tuple[BV, ...]) -> int:
    # sub_u_overflow(a, b) = (bv2u(a) - bv2u(b)) != bv2u(i2bv(bv2u(a) - bv2u(b))).
    n = args[0].width
    exact = args[0].value - args[1].value
    return exact != i2bv(exact, n).value


Rol._ref_impl = _rol
Ror._ref_impl = _ror
ConcatHiLo._ref_impl = _concat_hi_lo
Extract._ref_impl = _extract
OrrShifted._ref_impl = _orr_shifted
Insert._ref_impl = _insert
RemS._ref_impl = _rem_s
DivS._ref_impl = _div_s
AddSOverflow._ref_impl = _add_s_overflow
SubSOverflow._ref_impl = _sub_s_overflow
AddUOverflow._ref_impl = _add_u_overflow
SubUOverflow._ref_impl = _sub_u_overflow
