# Integer operation reference

See the [catalogue](../ir_ops.md) for signatures by operation group and the
[IR guide](../lira_ir.md#native-statement-syntax) for statement syntax. The
entries use positional ports and show example values as unsigned bit patterns.
The usage lines assume that the inputs have already been declared with `input`
or `const`. Export a result with `1 = output 0 result;`.

The [saturating-add example](../sources/saturating_add.yaml) shows how to combine
`add`, `ult`, and `select` in a composite operation.

## Backend notes

The [reference evaluator][evaluator] at LIRA revision `df368c2` supports all
37 primitives. Its integer primitive definitions and statement serializer match
documentation base `9462267`. The [source metadata](sources.json) records the
full revisions and file hashes.

The C++ notes refer to lira-simgen-lib revision `0f8f4b8`. The IR supports any
positive bit width. That C++ backend has the following limitations.

- It has no built-in bodies for `ror`, `rol`, `add_overflow`, or `sub_overflow`.
- Excessive shift counts can cause undefined behavior. Signed division and
  remainder can also be undefined for the signed minimum divided by `-1`.
- Storage widths round to 1, 8, 16, 32, 64, or 128 bits. This can affect truncation
  and signed interpretation at other widths. Integer promotion can cause
  overflow, including for 16-bit multiplication on systems with 32-bit `int`.
- Some count and reversal helpers support only selected widths. Equal-width
  extraction can generate a mask with an invalid shift count.

<a id="not"></a>

## not — bitwise complement

`BV<w> -> BV<w>`; name `not_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w; result 0:w.

Flip each of the w bits: result = value XOR (2**w - 1).

Zero becomes all ones; all ones becomes zero. This is bitwise inversion, so an 8-bit input 1 produces 254.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op not_8 value;
```

Examples (hex): `not_8`: (0x0) → 0xff; (0xff) → 0x0; (0x1) → 0xfe.

Source: [Not](../../python/lira/ir_ops.py#L214); evaluator `_std`, revision `df368c2`.

<a id="neg"></a>

## neg — modular negation

`BV<w> -> BV<w>`; name `neg_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w; result 0:w.

Return -value modulo 2**w, the two's-complement additive inverse.

Zero and the signed minimum are their own negations. No overflow flag or saturation is produced.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op neg_8 value;
```

Examples (hex): `neg_8`: (0x1) → 0xff; (0x80) → 0x80; `neg_1`: (0x1) → 0x1.

Source: [Neg](../../python/lira/ir_ops.py#L221); evaluator `_std`, revision `df368c2`.

<a id="add"></a>

## add — modular addition

`BV<w> BV<w> -> BV<w>`; name `add_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:w.

Return (left + right) modulo 2**w. The same bit pattern serves signed and unsigned addition.

Carry is discarded. For unsigned carry, compare the result with an input using ult; use add_overflow for signed overflow.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op add_8 left right;
```

Examples (hex): `add_8`: (0x5, 0x7) → 0xc; (0xff, 0x1) → 0x0; `add_128`: (0xffffffffffffffffffffffffffffffff, 0x1) → 0x0.

Source: [Add](../../python/lira/ir_ops.py#L228); evaluator `_std`, revision `df368c2`.

<a id="sub"></a>

## sub — modular subtraction

`BV<w> BV<w> -> BV<w>`; name `sub_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:w.

Return (left - right) modulo 2**w, preserving argument order.

Unsigned underflow wraps to the high end of the range. No borrow is returned; sub_overflow tests signed overflow separately.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op sub_8 left right;
```

Examples (hex): `sub_8`: (0x7, 0x5) → 0x2; (0x0, 0x1) → 0xff; (0x80, 0x1) → 0x7f.

Source: [Sub](../../python/lira/ir_ops.py#L235); evaluator `_std`, revision `df368c2`.

<a id="mul"></a>

## mul — low product

`BV<w> BV<w> -> BV<w>`; name `mul_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:w.

Return (left * right) modulo 2**w: only the low w product bits survive.

Signed and unsigned inputs have the same low product. To retain high bits, explicitly widen both inputs before multiplication.

Pure; reference evaluator supported. Small unsigned C++ operands undergo integer promotion; for example 16-bit multiplication can overflow signed int. Do not assume modular equivalence for every width.

```text
1 8 result = op mul_8 left right;
```

Examples (hex): `mul_8`: (0x3, 0x7) → 0x15; (0x80, 0x2) → 0x0; (0xff, 0x2) → 0xfe.

Source: [Mul](../../python/lira/ir_ops.py#L242); evaluator `_std`, revision `df368c2`.

<a id="and"></a>

## and — bitwise AND

`BV<w> BV<w> -> BV<w>`; name `and_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:w.

Set result bit i exactly when both input bits i are set.

An all-ones operand is an identity and zero clears every bit. Masks must have the same width as the value.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op and_8 left right;
```

Examples (hex): `and_8`: (0xaa, 0xf) → 0xa; (0xff, 0x0) → 0x0.

Source: [And](../../python/lira/ir_ops.py#L249); evaluator `_std`, revision `df368c2`.

<a id="orr"></a>

## orr — bitwise OR

`BV<w> BV<w> -> BV<w>`; name `orr_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:w.

Set result bit i when either input bit i is set. The exact primitive ID uses two r characters: orr.

Zero is an identity; an all-ones operand sets all bits. Both arguments and the output have the same width.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op orr_8 left right;
```

Examples (hex): `orr_8`: (0xa0, 0xf) → 0xaf; (0x0, 0x7) → 0x7.

Source: [Orr](../../python/lira/ir_ops.py#L256); evaluator `_std`, revision `df368c2`.

<a id="xor"></a>

## xor — bitwise exclusive OR

`BV<w> BV<w> -> BV<w>`; name `xor_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:w.

Set result bit i exactly when input bits i differ.

Equal inputs give zero. XOR with all ones complements the value; XOR with zero preserves it.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op xor_8 left right;
```

Examples (hex): `xor_8`: (0xaa, 0xf) → 0xa5; (0xff, 0xff) → 0x0.

Source: [Xor](../../python/lira/ir_ops.py#L263); evaluator `_std`, revision `df368c2`.

<a id="lsl"></a>

## lsl — logical left shift

`BV<w> BV<w> -> BV<w>`; name `lsl_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w, 1=amount:w; result 0:w.

If unsigned amount < w, return value * 2**amount modulo 2**w; otherwise return zero.

Fill low bits with zero. The count is a w-bit argument and is not reduced modulo w. A count of zero preserves the value.

Pure; reference evaluator supported. C++ emits an unguarded shift. Counts at or beyond the promoted storage width have undefined behavior; small operands can also overflow signed promotions.

```text
1 8 result = op lsl_8 value amount;
```

Examples (hex): `lsl_8`: (0x81, 0x1) → 0x2; (0x81, 0x8) → 0x0; (0x81, 0xff) → 0x0; (0x81, 0x0) → 0x81.

Source: [Lsl](../../python/lira/ir_ops.py#L270); evaluator `_std`, revision `df368c2`.

<a id="lsr"></a>

## lsr — logical right shift

`BV<w> BV<w> -> BV<w>`; name `lsr_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w, 1=amount:w; result 0:w.

If unsigned amount < w, return floor(value / 2**amount); otherwise return zero.

Fill high bits with zero even when the sign bit is set. The count has width w and is not reduced modulo w.

Pure; reference evaluator supported. C++ emits an unguarded shift. Counts at or beyond the promoted storage width have undefined behavior instead of the reference result.

```text
1 8 result = op lsr_8 value amount;
```

Examples (hex): `lsr_8`: (0x81, 0x1) → 0x40; (0x81, 0x8) → 0x0; (0x81, 0xff) → 0x0; (0x81, 0x0) → 0x81.

Source: [Lsr](../../python/lira/ir_ops.py#L277); evaluator `_std`, revision `df368c2`.

<a id="asr"></a>

## asr — arithmetic right shift

`BV<w> BV<w> -> BV<w>`; name `asr_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w, 1=amount:w; result 0:w.

Interpret `value` as a signed two's-complement integer. For an unsigned count
`k < w`, return `floor(signed_value / 2**k)` encoded modulo `2**w`. For
`k >= w`, return all ones if the signed value is negative and zero otherwise.

Count zero preserves the value. Floor division rounds negative values toward
minus infinity.

Pure; reference evaluator supported. C++ uses a signed storage cast and an unguarded shift: excessive counts are undefined, and nonstandard widths use the storage sign bit. Sign fill also depends on the C++ language/compiler rules.

```text
1 8 result = op asr_8 value amount;
```

Examples (hex): `asr_8`: (0x81, 0x1) → 0xc0; (0x81, 0x8) → 0xff; (0x7f, 0xff) → 0x0; (0xfd, 0x1) → 0xfe.

Source: [Asr](../../python/lira/ir_ops.py#L284); evaluator `_std`, revision `df368c2`.

<a id="eq"></a>

## eq — bit-pattern equality

`BV<w> BV<w> -> BV<1>`; name `eq_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Return 1 exactly when the two w-bit patterns are equal, otherwise 0.

Signedness does not change equality. The result is one bit even when input widths are larger; explicitly extend it for wider arithmetic.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 1 result = op eq_8 left right;
```

Examples (hex): `eq_8`: (0xff, 0xff) → 0x1; (0x0, 0xff) → 0x0.

Source: [Eq](../../python/lira/ir_ops.py#L291); evaluator `_std`, revision `df368c2`.

<a id="ne"></a>

## ne — bit-pattern inequality

`BV<w> BV<w> -> BV<1>`; name `ne_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Return 1 exactly when the two w-bit patterns differ, otherwise 0.

Signedness does not change inequality. This is the one-bit complement of eq for the same inputs, including patterns with their high bits set.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 1 result = op ne_8 left right;
```

Examples (hex): `ne_8`: (0xff, 0xff) → 0x0; (0x0, 0xff) → 0x1.

Source: [Ne](../../python/lira/ir_ops.py#L298); evaluator `_std`, revision `df368c2`.

<a id="slt"></a>

## slt — signed less than

`BV<w> BV<w> -> BV<1>`; name `slt_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare s_w(left) and s_w(right) using `<`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++ signed comparisons cast to the rounded storage type, whose sign bit differs for widths other than 8/16/32/64/128.

```text
1 1 result = op slt_8 left right;
```

Examples (hex): `slt_8`: (0xff, 0x0) → 0x1; (0x0, 0x0) → 0x0; (0x7f, 0x80) → 0x0.

Source: [Slt](../../python/lira/ir_ops.py#L305); evaluator `_std`, revision `df368c2`.

<a id="sle"></a>

## sle — signed less or equal

`BV<w> BV<w> -> BV<1>`; name `sle_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare s_w(left) and s_w(right) using `<=`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++ signed comparisons cast to the rounded storage type, whose sign bit differs for widths other than 8/16/32/64/128.

```text
1 1 result = op sle_8 left right;
```

Examples (hex): `sle_8`: (0xff, 0x0) → 0x1; (0x0, 0x0) → 0x1; (0x7f, 0x80) → 0x0.

Source: [Sle](../../python/lira/ir_ops.py#L312); evaluator `_std`, revision `df368c2`.

<a id="sgt"></a>

## sgt — signed greater than

`BV<w> BV<w> -> BV<1>`; name `sgt_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare s_w(left) and s_w(right) using `>`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++ signed comparisons cast to the rounded storage type, whose sign bit differs for widths other than 8/16/32/64/128.

```text
1 1 result = op sgt_8 left right;
```

Examples (hex): `sgt_8`: (0xff, 0x0) → 0x0; (0x0, 0x0) → 0x0; (0x7f, 0x80) → 0x1.

Source: [Sgt](../../python/lira/ir_ops.py#L319); evaluator `_std`, revision `df368c2`.

<a id="sge"></a>

## sge — signed greater or equal

`BV<w> BV<w> -> BV<1>`; name `sge_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare s_w(left) and s_w(right) using `>=`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++ signed comparisons cast to the rounded storage type, whose sign bit differs for widths other than 8/16/32/64/128.

```text
1 1 result = op sge_8 left right;
```

Examples (hex): `sge_8`: (0xff, 0x0) → 0x0; (0x0, 0x0) → 0x1; (0x7f, 0x80) → 0x1.

Source: [Sge](../../python/lira/ir_ops.py#L326); evaluator `_std`, revision `df368c2`.

<a id="ult"></a>

## ult — unsigned less than

`BV<w> BV<w> -> BV<1>`; name `ult_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare unsigned left and right using `<`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 1 result = op ult_8 left right;
```

Examples (hex): `ult_8`: (0xff, 0x0) → 0x0; (0x0, 0x0) → 0x0; (0x7f, 0x80) → 0x1.

Source: [Ult](../../python/lira/ir_ops.py#L333); evaluator `_std`, revision `df368c2`.

<a id="ule"></a>

## ule — unsigned less or equal

`BV<w> BV<w> -> BV<1>`; name `ule_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare unsigned left and right using `<=`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 1 result = op ule_8 left right;
```

Examples (hex): `ule_8`: (0xff, 0x0) → 0x0; (0x0, 0x0) → 0x1; (0x7f, 0x80) → 0x1.

Source: [Ule](../../python/lira/ir_ops.py#L340); evaluator `_std`, revision `df368c2`.

<a id="ugt"></a>

## ugt — unsigned greater than

`BV<w> BV<w> -> BV<1>`; name `ugt_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare unsigned left and right using `>`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 1 result = op ugt_8 left right;
```

Examples (hex): `ugt_8`: (0xff, 0x0) → 0x1; (0x0, 0x0) → 0x0; (0x7f, 0x80) → 0x0.

Source: [Ugt](../../python/lira/ir_ops.py#L347); evaluator `_std`, revision `df368c2`.

<a id="uge"></a>

## uge — unsigned greater or equal

`BV<w> BV<w> -> BV<1>`; name `uge_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Compare unsigned left and right using `>=`. Return one bit: 1 for true, 0 for false.

Equal inputs test the strict versus inclusive boundary. High-bit-set inputs distinguish signed and unsigned order; signed order treats them as negative. Operands remain raw bit patterns at the call boundary.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 1 result = op uge_8 left right;
```

Examples (hex): `uge_8`: (0xff, 0x0) → 0x1; (0x0, 0x0) → 0x1; (0x7f, 0x80) → 0x0.

Source: [Uge](../../python/lira/ir_ops.py#L354); evaluator `_std`, revision `df368c2`.

<a id="extend_sign"></a>

## extend_sign — sign extension

`BV<i> -> BV<o>`; name `extend_sign_<i>_to_<o>`. 0 < i < o.

Ports: 0=value:i; result 0:o.

Return s_i(value) encoded in o bits: copy the original high bit into every newly added bit.

Requires i < o. Signed numeric value is preserved; positive inputs gain zeros and negative inputs gain ones. Equal widths are rejected by the IR constructor.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 16 result = op extend_sign_8_to_16 value;
```

Examples (hex): `extend_sign_8_to_16`: (0x80) → 0xff80; (0x7f) → 0x7f; `extend_sign_1_to_8`: (0x1) → 0xff.

Source: [ExtendSign](../../python/lira/ir_ops.py#L361); evaluator `_std`, revision `df368c2`.

<a id="extend_zero"></a>

## extend_zero — zero extension

`BV<i> -> BV<o>`; name `extend_zero_<i>_to_<o>`. 0 < i < o.

Ports: 0=value:i; result 0:o.

Preserve the unsigned input value and set every newly added high bit to zero.

Requires i < o. A set input sign bit stays a positive unsigned value after extension. Equal widths are rejected by the IR constructor.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 16 result = op extend_zero_8_to_16 value;
```

Examples (hex): `extend_zero_8_to_16`: (0x80) → 0x80; (0xff) → 0xff; `extend_zero_1_to_8`: (0x1) → 0x1.

Source: [ExtendZero](../../python/lira/ir_ops.py#L368); evaluator `_std`, revision `df368c2`.

<a id="extract_low"></a>

## extract_low — low-bit extraction

`BV<i> -> BV<o>`; name `extract_low_<i>_to_<o>`. 0 < o <= i.

Ports: 0=value:i; result 0:o.

Return value modulo 2**o: retain only the low o bits of the i-bit input.

Requires o <= i; equal widths are allowed and act as identity. There is no offset argument: shift first to extract a field above bit zero.

Pure; reference evaluator supported. C++ builds its mask using a shift in the input storage type. Equal-width extraction at 32/64/128 storage bits shifts by the type width and has undefined behavior.

```text
1 8 result = op extract_low_16_to_8 value;
```

Examples (hex): `extract_low_16_to_8`: (0xabcd) → 0xcd; `extract_low_8_to_8`: (0xff) → 0xff; `extract_low_8_to_1`: (0xfe) → 0x0.

Source: [ExtractLow](../../python/lira/ir_ops.py#L375); evaluator `_std`, revision `df368c2`.

<a id="select"></a>

## select — conditional value selection

`BV<1> BV<w> BV<w> -> BV<w>`; name `select_<w>`. w > 0; all w ports have equal width.

Ports: 0=condition:1, 1=if_true:w, 2=if_false:w; result 0:w.

Return if_true when the one-bit condition is 1, otherwise if_false. Branch values and output have width w.

All arguments are existing values: producing either branch may already have performed effects. Selection does not skip statements, access registers or create control flow.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op select_8 condition if_true if_false;
```

Examples (hex): `select_8`: (0x1, 0x11, 0x22) → 0x11; (0x0, 0x11, 0x22) → 0x22.

Source: [Select](../../python/lira/ir_ops.py#L466); evaluator `_std`, revision `df368c2`.

<a id="popcnt"></a>

## popcnt — population count

`BV<w> -> BV<w>`; name `popcnt_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w; result 0:w.

Count the set bits in the w-bit input and return that count encoded in w bits.

Zero returns zero and all ones returns w modulo 2**w. The result port has the full input width, even though only enough low bits for the count are needed.

Pure; reference evaluator supported. C++ count/reversal bodies are specialized for 8, 16, 32, 64 and 128 bits. Wider bodies call narrower helpers, which must also be emitted.

```text
1 8 result = op popcnt_8 value;
```

Examples (hex): `popcnt_8`: (0xaa) → 0x4; (0xff) → 0x8; (0x0) → 0x0; `popcnt_1`: (0x1) → 0x1.

Source: [Popcnt](../../python/lira/ir_ops.py#L382); evaluator `_std`, revision `df368c2`.

<a id="ctz"></a>

## ctz — count trailing zeros

`BV<w> -> BV<w>`; name `ctz_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w; result 0:w.

Count zero bits below the least significant set bit. For zero input use w; encode the count in the w-bit output.

An odd input returns zero. Zero at width 1 returns 1. This result can equal the width, so callers must account for the zero-input case before shifting.

Pure; reference evaluator supported. C++ has a dedicated 128-bit body that calls ctz_64; include that helper. Its loop bodies for other widths rely on the operand storage width.

```text
1 8 result = op ctz_8 value;
```

Examples (hex): `ctz_8`: (0x28) → 0x3; (0x0) → 0x8; `ctz_1`: (0x0) → 0x1; `ctz_128`: (0x0) → 0x80.

Source: [Ctz](../../python/lira/ir_ops.py#L389); evaluator `_std`, revision `df368c2`.

<a id="clz"></a>

## clz — count leading zeros

`BV<w> -> BV<w>`; name `clz_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w; result 0:w.

Count zero bits above the most significant set bit within width w. For zero input use w; encode the count in w bits.

A set high bit returns zero; input 1 returns w-1. Width comes from the declared input, not from a machine register size.

Pure; reference evaluator supported. C++ count/reversal bodies are specialized for 8, 16, 32, 64 and 128 bits. The 128-bit body requires clz_64.

```text
1 8 result = op clz_8 value;
```

Examples (hex): `clz_8`: (0x1) → 0x7; (0x0) → 0x8; (0x80) → 0x0; `clz_128`: (0x0) → 0x80.

Source: [Clz](../../python/lira/ir_ops.py#L396); evaluator `_std`, revision `df368c2`.

<a id="reverse"></a>

## reverse — reverse bit order

`BV<w> -> BV<w>`; name `reverse_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w; result 0:w.

Map input bit i to output bit w-1-i across the whole w-bit value.

This reverses individual bits across the full input width. Reversing twice gives the original value; zero and all ones are unchanged.

Pure; reference evaluator supported. C++ count/reversal bodies are specialized for 8, 16, 32, 64 and 128 bits. The 128-bit body requires reverse_64.

```text
1 8 result = op reverse_8 value;
```

Examples (hex): `reverse_8`: (0x1) → 0x80; (0x96) → 0x69; (0x0) → 0x0.

Source: [Reverse](../../python/lira/ir_ops.py#L403); evaluator `_std`, revision `df368c2`.

<a id="div_u"></a>

## div_u — unsigned division with fallback

`BV<w> BV<w> BV<w> -> BV<w>`; name `div_u_<w>`. w > 0; all w ports have equal width.

Ports: 0=numerator:w, 1=denominator:w, 2=zero_result:w; result 0:w.

For a nonzero unsigned denominator return floor(numerator / denominator). When denominator is zero, return the third input zero_result.

All three inputs have width w. The fallback is ignored for nonzero denominators; it is an explicit argument even when the architecture wants zero on division by zero.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op div_u_8 numerator denominator zero_result;
```

Examples (hex): `div_u_8`: (0x7, 0x2, 0x63) → 0x3; (0x7, 0x0, 0x63) → 0x63; (0xff, 0x1, 0x0) → 0xff.

Source: [DivU](../../python/lira/ir_ops.py#L452); evaluator `_std`, revision `df368c2`.

<a id="div_s"></a>

## div_s — signed division with fallback

`BV<w> BV<w> BV<w> -> BV<w>`; name `div_s_<w>`. w > 0; all w ports have equal width.

Ports: 0=numerator:w, 1=denominator:w, 2=zero_result:w; result 0:w.

For nonzero denominator divide signed inputs with truncation toward zero, then encode modulo 2**w. A zero denominator returns zero_result unchanged.

The signed minimum divided by -1 wraps to the minimum bit pattern. All three arguments have width w; the fallback is a bit pattern, with no special sign processing.

Pure; reference evaluator supported. C++ signed minimum / -1 can have undefined behavior at 32/64/128 bits. Signed storage casts also disagree at nonstandard widths.

```text
1 8 result = op div_s_8 numerator denominator zero_result;
```

Examples (hex): `div_s_8`: (0xf9, 0x2, 0x63) → 0xfd; (0x80, 0xff, 0x0) → 0x80; (0x7, 0x0, 0x63) → 0x63; (0x7, 0xfe, 0x0) → 0xfd.

Source: [DivS](../../python/lira/ir_ops.py#L459); evaluator `_std`, revision `df368c2`.

<a id="rem_u"></a>

## rem_u — unsigned remainder

`BV<w> BV<w> -> BV<w>`; name `rem_u_<w>`. w > 0; all w ports have equal width.

Ports: 0=numerator:w, 1=denominator:w; result 0:w.

For nonzero denominator return the unsigned remainder numerator % denominator. For zero denominator return the numerator.

The result is smaller than a nonzero denominator and has width w. There is no third fallback input; zero-divisor behavior is built into this primitive.

Pure; reference evaluator supported. C++: body available; rounded storage may need result masking.

```text
1 8 result = op rem_u_8 numerator denominator;
```

Examples (hex): `rem_u_8`: (0x7, 0x2) → 0x1; (0x7, 0x0) → 0x7; (0xff, 0x1) → 0x0.

Source: [RemU](../../python/lira/ir_ops.py#L410); evaluator `_std`, revision `df368c2`.

<a id="rem_s"></a>

## rem_s — signed remainder

`BV<w> BV<w> -> BV<w>`; name `rem_s_<w>`. w > 0; all w ports have equal width.

Ports: 0=numerator:w, 1=denominator:w; result 0:w.

Use signed division truncated toward zero: remainder = numerator - quotient * denominator, encoded modulo 2**w. For denominator zero return numerator.

A nonzero remainder has the numerator's sign, including with a negative denominator. Signed minimum remainder -1 is zero. This differs from Python percent for negative numerators.

Pure; reference evaluator supported. C++ signed minimum % -1 can have undefined behavior at 32/64/128 bits. Signed storage casts also disagree at nonstandard widths.

```text
1 8 result = op rem_s_8 numerator denominator;
```

Examples (hex): `rem_s_8`: (0xf9, 0x2) → 0xff; (0x7, 0xfe) → 0x1; (0x80, 0xff) → 0x0; (0xf9, 0x0) → 0xf9.

Source: [RemS](../../python/lira/ir_ops.py#L417); evaluator `_std`, revision `df368c2`.

<a id="ror"></a>

## ror — rotate right

`BV<w> BV<w> -> BV<w>`; name `ror_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w, 1=amount:w; result 0:w.

Let `k` be the unsigned amount modulo `w`. With width-`w` logical shifts,
the result is `orr(lsr(value, k), lsl(value, w - k))`. Low bits wrap into
the high end.

Counts zero and w are identity; larger counts repeat modulo w. The count is a w-bit input. Unlike shifts, no bits are discarded.

Pure; reference evaluator supported. The audited C++ generator has no built-in body for this primitive.

```text
1 8 result = op ror_8 value amount;
```

Examples (hex): `ror_8`: (0x81, 0x1) → 0xc0; (0x81, 0x8) → 0x81; (0x81, 0x9) → 0xc0; `ror_1`: (0x1, 0x1) → 0x1.

Source: [Ror](../../python/lira/ir_ops.py#L424); evaluator `_std`, revision `df368c2`.

<a id="rol"></a>

## rol — rotate left

`BV<w> BV<w> -> BV<w>`; name `rol_<w>`. w > 0; all w ports have equal width.

Ports: 0=value:w, 1=amount:w; result 0:w.

Let `k` be the unsigned amount modulo `w`. With width-`w` logical shifts,
the result is `orr(lsl(value, k), lsr(value, w - k))`. High bits wrap into
the low end.

Counts zero and w are identity; larger counts repeat modulo w. The count is a w-bit input. Rotating back by k with ror restores the value.

Pure; reference evaluator supported. The audited C++ generator has no built-in body for this primitive.

```text
1 8 result = op rol_8 value amount;
```

Examples (hex): `rol_8`: (0x81, 0x1) → 0x3; (0x81, 0x8) → 0x81; (0x81, 0x9) → 0x3; `rol_1`: (0x1, 0x1) → 0x1.

Source: [Rol](../../python/lira/ir_ops.py#L431); evaluator `_std`, revision `df368c2`.

<a id="add_overflow"></a>

## add_overflow — signed addition overflow

`BV<w> BV<w> -> BV<1>`; name `add_overflow_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Return 1 when s_w(left) + s_w(right) lies outside [-2**(w-1), 2**(w-1)-1], otherwise 0.

This is a one-bit signed overflow test; it neither returns the sum nor updates flags. Unsigned carry can differ: all ones plus 1 has no signed overflow at width 8.

Pure; reference evaluator supported. The audited C++ generator has no built-in body for this primitive.

```text
1 1 result = op add_overflow_8 left right;
```

Examples (hex): `add_overflow_8`: (0x7f, 0x1) → 0x1; (0xff, 0x1) → 0x0; (0x80, 0x80) → 0x1; `add_overflow_1`: (0x1, 0x1) → 0x1.

Source: [AddOverflow](../../python/lira/ir_ops.py#L438); evaluator `_std`, revision `df368c2`.

<a id="sub_overflow"></a>

## sub_overflow — signed subtraction overflow

`BV<w> BV<w> -> BV<1>`; name `sub_overflow_<w>`. w > 0; all w ports have equal width.

Ports: 0=left:w, 1=right:w; result 0:1.

Return 1 when s_w(left) - s_w(right) lies outside [-2**(w-1), 2**(w-1)-1], otherwise 0.

This is a one-bit signed overflow test; it neither returns the difference nor updates flags. Unsigned borrow uses a separate unsigned comparison and may disagree.

Pure; reference evaluator supported. The audited C++ generator has no built-in body for this primitive.

```text
1 1 result = op sub_overflow_8 left right;
```

Examples (hex): `sub_overflow_8`: (0x80, 0x1) → 0x1; (0x0, 0x1) → 0x0; (0x7f, 0xff) → 0x1; `sub_overflow_1`: (0x0, 0x1) → 0x1.

Source: [SubOverflow](../../python/lira/ir_ops.py#L445); evaluator `_std`, revision `df368c2`.

[evaluator]: https://github.com/ProteusLab/LIRA/blob/df368c2ae3030b8545d9ce5f004c7c434eefb4e8/archs/aarch64/tests/lira_interp.py
