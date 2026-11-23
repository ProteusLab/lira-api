# Statement reference

This reference describes the statement forms executed by the
`lira-simgen-lib` reference interpreter at revision `a977d9e`. The
[IR guide](lira_ir.md#native-statement-syntax) explains the text format.
MCP instruction execution supports scalar shapes and the PC environment
bindings. The reference interpreter also evaluates the vector forms below.

## Execution model

A value contains ordered lanes of equal-width bit vectors. A scalar has one
lane. The interpreter resolves `nVQ` to `n * vq` lanes and `nVQVQ` to
`n * vq * vq` lanes using the machine's fixed vector length `vq`.

Statements run in sequence. A well-formed sequence defines each local name
once, reads only earlier definitions, and exports each required output port
once. Pseudocode uses zero-based lane and port indices. Computing a result
preserves its source values. Register writes and environment calls update
state in evaluation order.

For `op`, `env`, and `cond_env`, evaluate lanes in increasing order. Each
result port collects the corresponding result from all lanes. The statement
shape usually gives the result lane count. `fold` uses that shape for its
vector inputs and produces scalar results.

The examples use previously defined input values and the named declarations
described with each example.

## Input and output

### `input` — bind a port

```text
1 8 value = input 0;
```

The specifier is a zero-based input port. The statement has no value operands.
Its result has the width and shape of the supplied value. The example binds
port 0 to one 8-bit lane.

### `output` — export a port

```text
1 = output 0 value;
```

The specifier is a zero-based output port. The only operand is the value to
export. Use shape `1` for the export statement, including when the operand is
a vector. The example exports the entire value to port 0.

## Constants

### `const` — bind a literal

```text
4 8 value = const 7;
```

The specifier is an unsigned decimal bit pattern that fits the declared
width. The statement has no value operands and repeats the bit pattern in
every result lane. The example produces `[7, 7, 7, 7]`.

### `dyn_const` — bind a context value

```text
1 32 fixed = dyn_const enc_base;
```

The specifier names a context binding. The statement has no value operands.
Repeat the bound bit pattern in every result lane. The encoding context
binds `enc_base` to the instruction's fixed encoding bits.

## Register access

`read` and `write` take a scalar register index. The product of the register
value's lane count and lane width must equal the resolved register size.
Lane 0 occupies the least significant bits. The reference interpreter raises
`IndexError` for an unsigned index outside the register file. An
`alias.<file>@0+<width>` view shares the owner's low bits and clears the
owner's upper bits on a write to the view in this interpreter.

### `read` — unpack a register

```text
4 8 value = read R index;
```

The specifier names the register file and the index is the only operand.
Split the selected register into result lanes in order from low to high bits.
In a 32-bit file `R`, a stored value of `0x04030201` yields `[1, 2, 3, 4]`.

### `write` — pack a register

```text
4 = write R index value;
```

The specifier names the register file. The operands are the index and then
the value. Replace the selected register with the packed lanes. This statement
has no results. In the same file `R`, writing `[1, 2, 3, 4]` stores
`0x04030201`.

## Calls

### `op` — evaluate an operation

```text
4 8 sum = op add_8 left right;
```

The specifier is the operation's declared name. Inputs and results follow its
signature and share the statement shape. The example applies `add_8` to each
lane pair. Each lane sum wraps to eight bits.

The interpreter resolves a built-in `semantic_base`, an integer
`semantic_table`, or a snippet named by `semantic_func`. Integer primitives
and table lookups depend on their inputs. A snippet runs with the machine's
context and its body determines its effects. MCP's state-free helper
evaluation checks the body and the helpers it calls before evaluation.

### `env` — invoke an environment binding

```text
1 64 address = env pc_read;
```

The specifier names an environment function. Operands and results match its
declared signature and the statement shape. The binding runs once per lane.
In MCP, the scalar `pc_read` binding takes no arguments and returns the
current instruction address as one 64-bit value.

### `cond_env` — invoke a binding on selected lanes

```text
1 8 first 8 second = cond_env summarize_byte predicate value fallback_first fallback_second;
```

In the Python builder, the reference interpreter, and MCP, operands are the
one-bit predicate, the call arguments, then one fallback per result port in
result order. The operands and results have the statement shape. Each fallback
has the width of the corresponding result. A true lane invokes the binding.
A false lane returns all its fallbacks and skips the call. A binding with
zero results has no fallback operands.

```text
for each lane i in increasing order:
    if predicate[i] == 1:
        lane_results = call(binding, call_args_at(i))
    else:
        lane_results = fallbacks_at(i)
    copy lane_results to result ports at lane i
```

For a binding `summarize_byte` that returns `[value + 1, value + 2]` in
eight-bit arithmetic, the example returns `[4, 5]` on a true lane with
`value = 3`. On a false lane with fallbacks 9 and 10, it returns `[9, 10]`.
This demonstration uses a custom reference-interpreter binding. MCP
instruction execution supports `pc_read` and `pc_write`.

The Rust typed decoder reads fallbacks before call arguments. The order
difference matters when the function has both inputs and results. The
example above uses the Python and MCP order. [Python builder](../python/lira/ir_builder.py), [Rust typed decoder](../rust/lira/src/ir_std.rs).

## Vector statements

`index`, `replicate`, `extract_first`, `extend_zero`, and `gather` use
`_` as the specifier. Their examples and the `fold` example below target
the reference interpreter.

### `index` — generate lane indices

```text
4 8 indices = index _;
```

The statement takes no operands and produces `[0, 1, 2, 3]` in this example.
Choose a result width that can represent the highest lane index.

### `replicate` — broadcast a scalar

```text
4 8 result = replicate _ value;
```

The operand is a scalar of the result lane width. Repeat it in each result
lane. An 8-bit scalar of 7 produces `[7, 7, 7, 7]`.

### `extract_first` — take the first lanes

```text
2 8 result = extract_first _ value;
```

The operand has at least as many lanes as the result. Copy the first lanes
at the original width. An input of `[1, 2, 3, 4]` produces `[1, 2]`.

### `extend_zero` — append zero lanes

```text
4 8 result = extend_zero _ value;
```

The operand has at most as many lanes as the result. Copy it and fill the
remaining lanes with zeros at the same bit width. An input of `[1, 2]`
produces `[1, 2, 0, 0]`. The [integer operation of the same name](operations/reference.md#extend_zero)
extends the bit width of each lane when invoked through `op`.

### `gather` — select indexed lanes

```text
4 8 result = gather _ values indices fallback;
```

The operands are `values`, `indices`, and `fallback`. Indices and fallbacks
have the result's lane count. The value vector can have a different lane count.
Value, fallback, and result lanes have the same bit width.

```text
for each result lane i:
    j = unsigned(indices[i])
    result[i] = values[j] if j < lane_count(values) else fallback[i]
```

With values `[10, 20]`, indices `[1, 0, 2, 3]`, and fallbacks
`[90, 91, 92, 93]`, the result is `[20, 10, 92, 93]`.

### `fold` — accumulate over lanes

```text
4 8 total = fold add_8 initial values;
```

The specifier names an operation. For `k` result ports, the first `k`
operands are scalar initial accumulators. The remaining operands are one or
more vectors of the statement shape. The operation takes the current
accumulators followed by one lane from each vector. Its first `k` results
have the accumulator widths and supply the next state.

```text
state = initial_accumulators
for each vector lane i in increasing order:
    state = evaluate(operation, state + vector_operands_at(i))[:k]
return state as k scalars
```

Starting at 5 and folding `[1, 2, 3, 4]` with `add_8` yields scalar 15.
An order-independent reduction can use this form when its combining operation
and initial value satisfy the intended reduction rules.

## Draft and backend-specific forms

The `docs` draft also describes the forms below. The reference interpreter
revision used for the examples has no dispatch for these forms.

| Form | Draft behavior or backend status |
| --- | --- |
| `scan` | Accumulate across lanes and emit per-lane results. The native accumulator and result signature needs agreement. |
| `cvi` | Copy a base vector and apply selected in-range lane inserts. The draft applies inserts in increasing lane order. |
| `extend_ones` | Pad a one-bit-lane vector with ones. |
| `cond_read`, `cond_write` | Select fallback lanes on read or preserve masked lanes on write. Register alias effects need an explicit contract. |
| Conditional PC and system register statements | Call context-specific hooks. MCP uses `env` and `cond_env` for its PC bindings. |
| Direct snippet call | The draft names this form `snippet`. The Rust typed decoder recognizes a separate `alias` kind. The reference interpreter runs snippet-backed operations through `op`. |
| `fop` | Interpreter revision `51a7ac5` adds lane-wise floating-point dispatch with FPU state and status flags. MCP instruction execution preflight reports floating-point execution as unsupported. |
