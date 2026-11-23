# Basic operations

The tables list 37 integer primitives. Each ID links to its behavior, examples,
and backend caveats. Ports are positional. `w` is the common width, `i` is the
input width, and `o` is the output width. See the [native syntax](lira_ir.md#native-statement-syntax).

## Types

`BV<n>` is an `n`-bit vector. `BV<1>` represents a predicate. Positive integer widths are part of the IR; backend width limits are separate.

## Name Conventions

Constructors use `<id>_<w>` or `<id>_<i>_to_<o>`. Actual architecture names must be discovered from its operation definitions.

## Unary

`BV<w> -> BV<w>`

| ID | Meaning |
| --- | --- |
| [not](operations/reference.md#not) | bitwise complement |
| [neg](operations/reference.md#neg) | modular negation |
| [popcnt](operations/reference.md#popcnt) | population count |
| [ctz](operations/reference.md#ctz) | count trailing zeros |
| [clz](operations/reference.md#clz) | count leading zeros |
| [reverse](operations/reference.md#reverse) | reverse bit order |

Counts return w bits; clz(0) = ctz(0) = w. Reverse reverses bits.

## Binary

`BV<w> BV<w> -> BV<w>`

| ID | Meaning |
| --- | --- |
| [add](operations/reference.md#add) | modular addition |
| [sub](operations/reference.md#sub) | modular subtraction |
| [mul](operations/reference.md#mul) | low product |
| [and](operations/reference.md#and) | bitwise AND |
| [orr](operations/reference.md#orr) | bitwise OR |
| [xor](operations/reference.md#xor) | bitwise exclusive OR |
| [lsl](operations/reference.md#lsl) | logical left shift |
| [lsr](operations/reference.md#lsr) | logical right shift |
| [asr](operations/reference.md#asr) | arithmetic right shift |
| [rem_u](operations/reference.md#rem_u) | unsigned remainder |
| [rem_s](operations/reference.md#rem_s) | signed remainder |
| [ror](operations/reference.md#ror) | rotate right |
| [rol](operations/reference.md#rol) | rotate left |

Arithmetic wraps at width `w`. Shift counts of `w` or more give zero or
sign fill. Rotation counts wrap modulo `w`. Remainder by zero returns the
numerator.

## Comparison

`BV<w> BV<w> -> BV<1>`

| ID | Meaning |
| --- | --- |
| [eq](operations/reference.md#eq) | bit-pattern equality |
| [ne](operations/reference.md#ne) | bit-pattern inequality |
| [slt](operations/reference.md#slt) | signed less than |
| [sle](operations/reference.md#sle) | signed less or equal |
| [sgt](operations/reference.md#sgt) | signed greater than |
| [sge](operations/reference.md#sge) | signed greater or equal |
| [ult](operations/reference.md#ult) | unsigned less than |
| [ule](operations/reference.md#ule) | unsigned less or equal |
| [ugt](operations/reference.md#ugt) | unsigned greater than |
| [uge](operations/reference.md#uge) | unsigned greater or equal |
| [add_overflow](operations/reference.md#add_overflow) | signed addition overflow |
| [sub_overflow](operations/reference.md#sub_overflow) | signed subtraction overflow |

Results are one bit. Overflow predicates test signed range, independently of unsigned carry/borrow.

## Ternary

`BV<w> BV<w> BV<w> -> BV<w>`

| ID | Meaning |
| --- | --- |
| [div_u](operations/reference.md#div_u) | unsigned division with fallback |
| [div_s](operations/reference.md#div_s) | signed division with fallback |

All three inputs have width `w`. Division truncates toward zero. A zero
divisor returns input 2. The signed minimum divided by -1 wraps to the
minimum bit pattern.

## Select

`BV<1> BV<w> BV<w> -> BV<w>`

| ID | Meaning |
| --- | --- |
| [select](operations/reference.md#select) | conditional value selection |

Port order is condition, if_true, if_false. Both branch values are already computed.

## Cast

`BV<i> -> BV<o>`

| ID | Meaning |
| --- | --- |
| [extend_sign](operations/reference.md#extend_sign) | sign extension |
| [extend_zero](operations/reference.md#extend_zero) | zero extension |
| [extract_low](operations/reference.md#extract_low) | low-bit extraction |

Extension requires `i < o`. Low-bit extraction requires `o <= i` and takes
only the value.

## Derivatives

Composite helpers need definitions in the selected architecture. The
following recipes use the primitives above.

- **Extract** a field of width `m` at offset `lsb` by logically shifting the
  value right by `lsb` and taking the low `m` bits.
- **Concatenate** high and low inputs by zero-extending each to the combined
  width, shifting the high input left by the low input's width, and OR-ing
  the results.
- **Insert** a width-`m` field into a width-`w` base by computing
  `mask = ((2**m - 1) << lsb) mod 2**w`. Clear those bits with
  `and(base, not(mask))` at width `w`, then OR in the field zero-extended
  to `w` and shifted left by `lsb`. Use the unchanged field when `m = w`.
- **Shifted OR** ORs the shifted field into the base. It gives the same
  result as insertion when the destination field bits in the base are zero.
