# LIRA IR

Linear Intermediate Representation for Architecture (instructions semantic) description and formal Analysis

## Motivation behind design decisions

Minimal set of concepts:
- may take some time to grasp ideas, but then learning full specification should be fast
- simple to convert to domain-specific representation

Single (parametric) type for values - vector of bitvectors
- scalar is a vector of shape 1
- length of vector is `base * (ctx.get(multiplier) or 1)`
- shape might become more-dimensional in future

No control flow - vector data types:
- better suited for formal analysis
- provides representation closer to actual hardware

Statement:
- is an action (defined by ```kind```), that:
  - takes references to existing variables
    - and possibly opaque architecture state
  - returns (several) values
- is independent from other statements in the same sequence
  - except for (mostly) explicit dataflow, as noted above

Notes:
- constants must be defined with special statement: separation of responsibilities - other statements do not need to handle both references and constant values
- there is a standard set of statements, but otherwise they can have any semantics
  - since they are independent, most algorithms can work even with unknown statements in a sequence
    - TODO: update language to match MLIR - it utilizes the same idea
- most statements are SIMD-like: they apply actions per lane independently
  - exceptions are statements specifically added to express non-SIMD instructions

## Standard statements

TODO: standalone description, currently it requires looking at `ir_std.*` to see fields and knowledge of generic structure of `Statement`

Pseudocode:
```
function execute(seq, ctx)
    values = {} # Used to pass values between statements
    for stmt in seq:
        Executor(stmt.kind).execute(stmt, values, ctx)
```

### Input

Kind: `input`

Reference: [execute.py](../interpreter/src/lira_interp/execute.py#execute.py#L21)

Specifier: decimal id (non-negative) of context-defined input to bind to value

Semantic: binds "input value" from context

Pseudocode: `values[output] = ctx.input(id)`

### Output

Kind: `output`

Reference: [execute.py](../interpreter/src/lira_interp/execute.py#execute.py#L27)

Specifier: non-negative id with which to mark the value

Semantic: marks the value so context can retrieve it after execution
- each statement marks exactly one value with the given id
- a sequence may contain several output statements
- ids must be unique and contiguous from 0
- results are returned ordered by id

Pseudocode: `ctx.set_output(id, value)`

### Read

Kind: `read`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L102)

Specifier: name of `RegisterFile`

Semantic: read (full) register from specified `rf` by given index

Pseudocode: `values[output] = ctx.{rf}.read<shape>(rsi)`

### Write

Kind: `write`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L114)

Specifier: name of `RegisterFile`

Semantic: write value to (full) register from specified `rf` at given index

Pseudocode: `ctx.{rf}.write<shape>(rsi, value)`

### Conditional Write

Kind: `cond.write`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L127)

Specifier: name of `RegisterFile`

Semantic: conditionally write value to register at given index - lane-wise masked write
- inputs: condition, rsi, value
- condition width is 1

Pseudocode: `ctx.{rf}.write<shape>(rsi, value, mask=cond)`

### Operation

Kind: `op`

Reference: [statements/op.py](../interpreter/src/lira_interp/statements/op.py#op.py#L58)

Specifier: name of `Operation`

Semantic: per lane evaluate operation on given inputs

Pseudocode: `values[output[.]] = [op(values[inputs[.]][i]) for i in shape]`

Pseudocode:
```
assert shape of all inputs and outputs is the same
assert inputs and outputs (types) match operation signature
for i in stmt.shape
    inputs = {}
    for j, input in stmt.inputs
        inputs[j] = values[input][i]
    r = op(inputs)
    for j, output_name in stmt.outputs
        values[output_name][i] = r[j]
```

### Native Operation

Kind: `op.g`

Reference: [statements/op.py](../interpreter/src/lira_interp/statements/op.py#op.py#L71)

Specifier: name of the native operation

Semantic: like `op`, but the operation is resolved from the fixed set of native operations

Pseudocode: same as `op`, with `op` from the native set

### Environment Function Call

Kind: `env`

Reference: [statements/env.py](../interpreter/src/lira_interp/statements/env.py#env.py#L35)

Specifier: name of `EnvironmentFunction`

Semantic: for each lane (in order) call environment function on given inputs

Pseudocode:
```
assert shape of all inputs and outputs is the same
assert inputs and outputs (types) match environment function signature
for i in stmt.shape
    inputs = {}
    for j, input in stmt.inputs
        inputs[j] = values[input][i]
    r = env(inputs)
    for j, output_name in stmt.outputs
        values[output_name][i] = r[j]
```

Note: usually it should be possible to process environments in parallel

### Conditional Environment Function Call

Kind: `cond.env`

Reference: [statements/env.py](../interpreter/src/lira_interp/statements/env.py#env.py#L46)

Specifier: name of `EnvironmentFunction`

Semantic: for each lane (in order) conditionally call environment function on given inputs or return default value
- inputs: condition, on_false (one per output), inputs to the environment function
- this is one of two key concepts to understand about LIRA:
  - there's no control flow, including conditional blocks, but there are (is, but can be more) statements, that have built-in conditional semantic
  - that's different, that's as good as it can be for formal analysis
  - this is still SSA form - even if condition isn't holding - output value is defined (no undefined behavior)

```
assert shape of all inputs and outputs is the same
assert inputs and outputs (types) match environment function signature
for i in stmt.shape
    inputs = {}
    for j, input in stmt.inputs
        inputs[j] = values[input][i]
    if cond[i]
        r = env(inputs)
    else
        r = on_false
    for j, output_name in stmt.outputs
        values[output_name][i] = r[j]
```

### Constant

Kind: `const`

Reference: [statements/constants.py](../interpreter/src/lira_interp/statements/constants.py#constants.py#L17)

Specifier: integer literal (decimal, `0x`/`0b` prefixes and a leading `-` are supported); the value is masked to the output width

Semantic: create constant, implicitly replicates value

Pseudocode: `values[output] = [value for _ in shape]`

### Dynamic Constant

Kind: `dyn_const`

Reference: [statements/constants.py](../interpreter/src/lira_interp/statements/constants.py#constants.py#L29)

Specifier: name of value to bind

Semantic: get value from context
- intendent usage: architecture-defined kinda dynamic part of architecture e.g. length of vector registers
- literal usage: can get arbitrary context-defined value e.g. base for instraction encoding

Pseudocode: `values[output] = ctx.get_dyn_const(name)`

### Index

Kind: `index`

Reference: [statements/vectors/index.py](../interpreter/src/lira_interp/statements/vectors/index.py#index.py#L5)

Specifier: stride (non-negative integer)

Semantic: create the lane index vector `[0, stride, 2*stride, ...]`, each lane masked to the output width

Pseudocode: `values[output] = [(i * stride) masked to width for i in shape]`

### Gather

Kind: `gather`

Reference: [statements/vectors/gather.py](../interpreter/src/lira_interp/statements/vectors/gather.py#gather.py#L5)

Specifier: unused, should be `_`

Semantic: per lane pick the source lane by index, or the default value if out of range
- inputs: source, index, default
- index shape equals statement shape
- default type equals output type

Pseudocode:
```
for i in stmt.shape
    if index[i] < value.shape
        r = value[index[i]]
    else
        r = default[i]
    values[output][i] = r
```

### Broadcast

Kind: `broadcast`

Reference: [statements/vectors/reshape.py](../interpreter/src/lira_interp/statements/vectors/reshape.py#reshape.py#L13)

Specifier: unused, should be `_`

Semantic: replicate scalar value to the statement shape
- input must be scalar (shape 1)
- input width must equal output width

Pseudocode: `values[output] = [value for _ in shape]`

### Extract First

Kind: `extract_first`

Reference: [statements/vectors/reshape.py](../interpreter/src/lira_interp/statements/vectors/reshape.py#reshape.py#L25)

Specifier: unused, should be `_`

Semantic: take first lanes of a vector
- input shape must be at least statement shape
- input width must equal output width

Pseudocode: `values[output] = value[:shape]`

### Extend with Zeros

Kind: `extend_zero`

Reference: [statements/vectors/reshape.py](../interpreter/src/lira_interp/statements/vectors/reshape.py#reshape.py#L47)

Specifier: unused, should be `_`

Semantic: extend vector with all-zero bitvectors
- input shape must be at most statement shape
- input width must equal output width

Pseudocode: `values[output] = value ++ [0 for _ in range(shape - value.shape)]`

### Extend with Ones

Kind: `extend_ones`

Reference: [statements/vectors/reshape.py](../interpreter/src/lira_interp/statements/vectors/reshape.py#reshape.py#L54)

Specifier: unused, should be `_`

Semantic: extend vector with all-one bitvectors
- input shape must be at most statement shape
- input width must equal output width

Pseudocode: `values[output] = value ++ [~0 for _ in range(shape - value.shape)]`

### Conditional Vector Insert

Kind: `cvi`

Reference: [statements/vectors/cvi.py](../interpreter/src/lira_interp/statements/vectors/cvi.py#cvi.py#L5)

Specifier: unused, should be `_`

Semantic: conditionally insert values into a base vector at given indices
- inputs: base, condition, value, index
- condition width is 1
- condition, value and index have the same shape
- base type equals output type

Pseudocode:
```
for i in stmt.shape
    if condition[i]
        values[output][index[i]] = value[i]
    else
        values[output][i] = base[i]
```

### Fold

Kind: `fold.op`

Reference: [statements/vectors/scan_fold.py](../interpreter/src/lira_interp/statements/vectors/scan_fold.py#scan_fold.py#L49)

Specifier: name of `Operation`

Semantic: repeatedly apply operation to a state and slices of the input vectors, return the final state
- the first inputs are the initial state, one per statement output (`state_dim = number of statement outputs`)
- state lanes must divide vector lanes
- operation outputs that correspond to the state must match state widths

Pseudocode:
```
assert state lanes divide vector lanes
state = inputs[:state_dim]
for step in range(vector lanes / state lanes)
    state = op(state, vectors[step])
values[output] = state
```

### Scan

Kind: `scan.op`

Reference: [statements/vectors/scan_fold.py](../interpreter/src/lira_interp/statements/vectors/scan_fold.py#scan_fold.py#L64)

Specifier: name of `Operation`

Semantic: like fold, but also emit the remaining operation outputs at each step
- `state_dim = number of operation outputs - number of statement outputs`
- emitted outputs are `op.outputs[state_dim:]`, one per vector lane

Pseudocode:
```
assert state lanes divide vector lanes
state = inputs[:state_dim]
for step in range(vector lanes / state lanes)
    r = op(state, vectors[step])
    state = r[:state_dim]
    values[outputs[.]][step] = r[state_dim:]
```

### Snippet

Kind: `snippet`

Reference: [statements/snippet.py](../interpreter/src/lira_interp/statements/snippet.py#snippet.py#L15)

Specifier: snippet name

Semantic: executes given snippet in the same context and state
- statement inputs are bound to the snippet inputs
- snippet outputs (ordered by their output ids) become the statement outputs

Pseudocode:
```
values[stmt.outputs...] = execute(snippet.seq, ctx, state, stmt.inputs)
```

### System Register Read

Kind: `sys_reg.read`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L148)

Specifier: `REG` or `REG.field`

Semantic: read full system register or its field

Pseudocode: `values[output] = ctx.{sr}.read(field)`

### Conditional System Register Read

Kind: `cond.sys_reg.read`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L160)

Specifier: `REG` or `REG.field`

Semantic: if condition holds - read system register (field), else return fallback
- inputs: condition, fallback

Pseudocode: `values[output] = ctx.{sr}.read(field) if cond else fallback`

### System Register Write

Kind: `sys_reg.write`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L174)

Specifier: `REG` or `REG.field`

Semantic: write value to system register or its field
- inputs: value

Pseudocode: `ctx.{sr}.write(field, value)`

### Conditional System Register Write

Kind: `cond.sys_reg.write`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L187)

Specifier: `REG` or `REG.field`

Semantic: conditionally write value to system register or its field
- inputs: condition, value

Pseudocode: `if cond: ctx.{sr}.write(field, value)`

### Conditional PC Read

Kind: `cond.pc.read`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L202)

Specifier: unused, should be `_`

Semantic: if condition holds - read PC, else return fallback
- inputs: condition, fallback
- scalar only, width equals PC width

Pseudocode: `values[output] = ctx.pc.read() if cond else fallback`

### Conditional PC Write

Kind: `cond.pc.write`

Reference: [tools/simulator.py](../interpreter/src/lira_interp/tools/simulator.py#simulator.py#L218)

Specifier: unused, should be `_`

Semantic: conditionally write PC
- inputs: condition, value
- scalar only, width equals PC width

Pseudocode: `if cond: ctx.pc.write(value)`

### String

Kind: `string`

Reference: [tools/formatter.py](../interpreter/src/lira_interp/tools/formatter.py#formatter.py#L44)

Specifier: text

Semantic: append literal text to the output string

Pseudocode: `ctx.output_string += specifier`

### Whitespace

Kind: `whitespace`

Reference: [tools/formatter.py](../interpreter/src/lira_interp/tools/formatter.py#formatter.py#L55)

Specifier: unused, should be `_`

Semantic: append a space to the output string

Pseudocode: `ctx.output_string += ' '`

### Dynamic String

Kind: `dyn_string`

Reference: [tools/formatter.py](../interpreter/src/lira_interp/tools/formatter.py#formatter.py#L68)

Specifier: name of value to bind

Semantic: append context-defined string to the output string

Pseudocode: `ctx.output_string += ctx.get_dyn_string(name)`

### Table String

Kind: `table_str`

Reference: [tools/formatter.py](../interpreter/src/lira_interp/tools/formatter.py#formatter.py#L81)

Specifier: name of string table

Semantic: append table value at given index to the output string
- inputs: index

Pseudocode: `ctx.output_string += ctx.{table}[index]`

### Format

Kind: `format`

Reference: [tools/formatter.py](../interpreter/src/lira_interp/tools/formatter.py#formatter.py#L94)

Specifier: format name, `dec` is the only supported one

Semantic: print value in the given format to the output string
- inputs: value
- prints as signed decimal

Pseudocode: `ctx.output_string += str(signed(value))`
