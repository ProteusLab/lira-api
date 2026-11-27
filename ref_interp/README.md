# LIRA reference interpreter

`ref_interp` is a reference interpreter for the textual LIRA IR.

It interprets the standard data-flow statements and the standard
operations.
No architectural state (registers, PC, system registers) is modelled. 
Standard statements that are not supported yet are skipped with a warning.

## Build

The reference interpreter is a Python3 package. 
The `ref_interp` executable is generated with CMake (the `LIRA_REF_INTERP` option is `ON` by default).

```bash
cmake -S . -B build -DLIRA_REF_INTERP=ON
cmake --build build --target ref_interp
```

## Run LIRA IR

Standalone script:

```
python -m ref_interp /path/to/program [--inputs VALUE ...] [--dump]
```

Or via the launcher:

```
ref_interp PROGRAM [--inputs VALUE ...] [--dump]
```

## Example

Program that adds two inputs:

```bash
$ cat add.lira
1 8 a = input 0;
1 8 b = input 1;
1 8 s = op add a b;
1 8 _ = output 0 s;

$ build/ref_interp/ref_interp add.lira --inputs 3 4 --dump
output[0] = [7]
```

More examples in [`ref_interp/examples/`](ref_interp/examples).