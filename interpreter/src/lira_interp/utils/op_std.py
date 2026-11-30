from .value import BV


def prepare(name, inputs, outputs):
    func = _IMPLEMENTATIONS.get(name)
    if func is None:
        return None
    check_signature(name, outputs, inputs)

    def run(args):
        return [wrap(func(args), outputs[0])]

    return run


_SIGNATURE_GROUPS = {
    **dict.fromkeys(("neg", "not", "clz", "ctz", "cnt", "rev"), ("same", 1)),
    **dict.fromkeys(("add", "sub", "mul", "rem_s", "rem_u", "and", "orr", "xor",
                     "lsl", "lsr", "asr", "ror", "rol"), ("same", 2)),
    **dict.fromkeys(("div_s", "div_u"), ("same", 3)),
    **dict.fromkeys(("eq", "ne", "ugt", "uge", "sgt", "sge", "ult", "ule", "slt", "sle",
                     "add_s_overflow", "add_u_overflow", "sub_s_overflow", "sub_u_overflow"),
                    ("cmp", 2)),
    "select": ("select", 3),
    "extract_low": ("extract_low", 1),
    "extend_zero": ("extend", 1),
    "extend_sign": ("extend", 1),
    "insert": ("insert", 3),
    "orr_shifted": ("insert", 3),
    "extract": ("extract", 2),
    "concat_hi_lo": ("concat", 2),
}


def check_signature(base, outputs, inputs):
    group, arity = _SIGNATURE_GROUPS[base]
    if len(outputs) != 1 or len(inputs) != arity:
        raise ValueError(f"operation {base!r} expects {arity} inputs and one output")
    if any(not isinstance(width, int) or width <= 0 for width in (*outputs, *inputs)):
        raise ValueError(f"operation {base!r} widths must be positive integers")
    out = outputs[0]
    if group == "same":
        valid = all(width == out for width in inputs)
    elif group == "cmp":
        valid = out == 1 and inputs[0] == inputs[1]
    elif group == "select":
        valid = inputs[0] == 1 and inputs[1] == inputs[2] == out
    elif group == "extract_low":
        valid = out <= inputs[0]
    elif group == "extend":
        valid = out >= inputs[0]
    elif group == "insert":
        valid = inputs[0] == inputs[2] == out and out >= inputs[1]
    elif group == "extract":
        valid = inputs[0] == inputs[1] and out <= inputs[0]
    else:
        valid = out == inputs[0] + inputs[1]
    if not valid:
        raise ValueError(f"operation {base!r}: invalid signature {tuple(inputs)} -> {tuple(outputs)}")


def wrap(value, width):
    return BV(width, value & ((1 << width) - 1))


def _lsl(a, shift):
    return a.value << shift if shift < a.width else 0


def _lsr(a, shift):
    return a.value >> shift if shift < a.width else 0


def _asr(a, shift):
    return a.bv2s() >> min(shift, a.width)


def _signed_divide(a, b):
    return (abs(a) // abs(b)) * (-1 if (a < 0) != (b < 0) else 1)


def _div_s(args):
    a, b, default = args
    return default.value if b.value == 0 else _signed_divide(a.bv2s(), b.bv2s())


def _rem_s(args):
    a, b = args
    return a.value if b.value == 0 else a.bv2s() - b.bv2s() * _signed_divide(a.bv2s(), b.bv2s())


def _rol(args):
    a, b = args
    shift = b.value % a.width
    return _lsl(a, shift) | _lsr(a, a.width - shift)


def _ror(args):
    a, b = args
    shift = b.value % a.width
    return _lsr(a, shift) | _lsl(a, a.width - shift)


def _insert(args):
    base, value, offset = args
    if offset.value >= base.width:
        return base.value
    mask = ((1 << value.width) - 1) << offset.value
    return (base.value & ~mask) | (value.value << offset.value)


def _overflow(args, signed, subtract):
    a, b = args
    left, right = (a.bv2s(), b.bv2s()) if signed else (a.value, b.value)
    exact = left - right if subtract else left + right
    wrapped = wrap(exact, a.width)
    return exact != (wrapped.bv2s() if signed else wrapped.value)


_IMPLEMENTATIONS = {
    "not": lambda args: ~args[0].value,
    "neg": lambda args: -args[0].value,
    "cnt": lambda args: args[0].value.bit_count(),
    "clz": lambda args: args[0].width - args[0].value.bit_length(),
    "ctz": lambda args: (args[0].width if args[0].value == 0 else
                         (args[0].value & -args[0].value).bit_length() - 1),
    "rev": lambda args: int(format(args[0].value, f"0{args[0].width}b")[::-1], 2),
    "add": lambda args: args[0].value + args[1].value,
    "sub": lambda args: args[0].value - args[1].value,
    "mul": lambda args: args[0].value * args[1].value,
    "and": lambda args: args[0].value & args[1].value,
    "orr": lambda args: args[0].value | args[1].value,
    "xor": lambda args: args[0].value ^ args[1].value,
    "lsl": lambda args: _lsl(args[0], args[1].value),
    "lsr": lambda args: _lsr(args[0], args[1].value),
    "asr": lambda args: _asr(args[0], args[1].value),
    "div_s": _div_s,
    "div_u": lambda args: (args[2].value if args[1].value == 0 else
                           args[0].value // args[1].value),
    "rem_s": _rem_s,
    "rem_u": lambda args: (args[0].value if args[1].value == 0 else
                           args[0].value % args[1].value),
    "eq": lambda args: args[0].value == args[1].value,
    "ne": lambda args: args[0].value != args[1].value,
    "ult": lambda args: args[0].value < args[1].value,
    "ule": lambda args: args[0].value <= args[1].value,
    "ugt": lambda args: args[0].value > args[1].value,
    "uge": lambda args: args[0].value >= args[1].value,
    "slt": lambda args: args[0].bv2s() < args[1].bv2s(),
    "sle": lambda args: args[0].bv2s() <= args[1].bv2s(),
    "sgt": lambda args: args[0].bv2s() > args[1].bv2s(),
    "sge": lambda args: args[0].bv2s() >= args[1].bv2s(),
    "extend_sign": lambda args: args[0].bv2s(),
    "extend_zero": lambda args: args[0].value,
    "extract_low": lambda args: args[0].value,
    "extract": lambda args: _lsr(args[0], args[1].value),
    "insert": _insert,
    "orr_shifted": lambda args: args[0].value | _lsl(
        BV(args[0].width, args[1].value), args[2].value),
    "concat_hi_lo": lambda args: (args[0].value << args[1].width) | args[1].value,
    "select": lambda args: args[1].value if args[0].value else args[2].value,
    "rol": _rol,
    "ror": _ror,
    "add_s_overflow": lambda args: _overflow(args, True, False),
    "add_u_overflow": lambda args: _overflow(args, False, False),
    "sub_s_overflow": lambda args: _overflow(args, True, True),
    "sub_u_overflow": lambda args: _overflow(args, False, True),
}
