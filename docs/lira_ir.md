# LIRA IR

LIRA (Linear Intermediate Representation for Architecture) describes
instruction semantics for execution and formal analysis. An architecture
declares instructions, register files, environment functions, operations,
and reusable snippets. An instruction's semantics are a sequence of
statements that compute values and can update architectural state.

A value is an ordered vector of bit vectors of equal width. A scalar has one
lane, and a predicate has width one. The shape is a lane count such as `4`
or a base count with a context multiplier such as `4VQ`. Most operations
apply independently to each lane. Statements such as `gather` and `fold`
combine data across lanes.

Use the [statement reference](statements.md) for individual statement
contracts and pseudocode. The [integer catalogue](ir_ops.md) lists primitive
IDs and signatures, and the [operation reference](operations/reference.md)
gives their behavior and edge cases.

## Native statement syntax

```text
shape [width result_name]... = kind specifier [input_name]...;
```

A statement ends in `;`. Each result has a bit width and a local name.
A statement without results omits those pairs. Multiple inputs and results
are positional. Each local name has one definition, and operands refer to
earlier definitions.

```text
1 8 left = input 0;
1 8 right = const 7;
1 8 sum = op add_8 left right;
1 = output 0 sum;
```

`input` and `output` use zero-based ports. `const` takes an unsigned
decimal bit pattern, so use 255 for an 8-bit -1. `dyn_const` names a
context binding. A call through `op` uses the operation's declared name.
This example requires the two-input, one-result operation `add_8` with
`semantic_base: add`.

## Effects and evaluation order

Statements run in the listed order. All integer primitives are pure.
An operation defined by a snippet has the effects of its body. `read`
observes a register file and `write` changes it. Read any source values
needed from the old state before writing an overlapping destination.

`env` calls a bound environment function. `cond_env` calls the binding
on true lanes and uses the supplied defaults on false lanes. `select`
chooses between values already computed, so it cannot guard the effects
of their producers. Register conventions and environment effects depend
on the architecture and its execution context.
