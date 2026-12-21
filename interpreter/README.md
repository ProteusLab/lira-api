# LIRA reference interpreter

A Python reference implementation of LIRA statement and operation semantics.
It includes a textual-program runner and an architecture-backed instruction
formatter. The simulator module specifies register, system-register, and PC
semantics, with implementation-supplied CPU and memory resources.

## Install

Requires Python 3.10 or newer. From the repository root:

```sh
python3 -m pip install -e python/ -e interpreter/
```

## Run LIRA IR

```sh
lira-interp run interpreter/examples/add.lira --inputs 8:3 8:4
# output[0] = [7]
# output[1] = [12]
```

Inputs specify their bit width: `8:3` for a scalar or `'8:[1,2,3]'` for a
vector. Load reusable snippets with repeatable `--snippet PATH`; each file's
stem becomes its snippet name. `debug.print dec` prints signed values and
`debug.scan dec` reads them from stdin.

## Format instructions

```sh
lira-interp format tests/integration/reference.yaml add --inputs 7 5 3
# add x3, x5, x7
```

Operand order and widths come from the architecture. Supply dynamic constants
with repeatable `--dyn-const NAME=WIDTH:VALUE`.

Both commands are also available through `python3 -m lira_interp`.
The [examples/](examples/) directory contains runnable `.lira` programs and
[formatter command examples](examples/format.md).

## Library

`execute(context, state, sequence, inputs)` returns the sequence's output values.
Context supplies immutable metadata; state holds mutable resources. Statement
modules load explicitly; custom statements register with `@register(kind)`.

## Layout

Under `src/lira_interp/`:

- `context.py`, `execute.py`, `stmt.py` — context/state model, execution, statement dispatch.
- `statements/` — shared statements, with vector statements in `vectors/`.
- `tools/` — debug runner, formatter, simulator specification.
- `utils/` — values, signatures, requirement decorators, native operations.

[examples/](examples/) contains runnable programs and formatter commands.
