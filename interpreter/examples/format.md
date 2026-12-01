# Format an instruction

Run these commands from the repository root with the Python dependencies available.
The shared architecture defines operand order, widths, and syntax snippets.

```sh
PYTHONPATH=python:interpreter/src python3 -m lira_interp format tests/integration/reference.yaml add --inputs 7 5 3
# add x3, x5, x7

PYTHONPATH=python:interpreter/src python3 -m lira_interp format tests/integration/reference.yaml beq --inputs -16 5 7
# beq x5, x7, -16

PYTHONPATH=python:interpreter/src python3 -m lira_interp format tests/integration/reference.yaml ecall
# ecall
```
