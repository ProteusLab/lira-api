"""Suggested simulator context/state and architectural statement semantics.

Registers are whole integers; vector lane zero holds their least-significant bits.
Register indices wrap within their file. A register tagged zero ignores writes.
The program counter has separate storage; register accesses always cover full bits.
CPU and memory resources are supplied by the implementation for environment calls.
Floating-point control/status may be backed by CPU registers.
"""

from typing import Mapping

from lira import arch, ir

from ..context import Context, State
from ..statements.env import EnvironmentFunction
from ..utils.signatures import Signature, ValueType
from ..stmt import Statement, register, resolve_shape
from ..utils.value import BV, Value


class ContextSim(Context):
    ops: Mapping[str, arch.Operation]
    register_files: Mapping[str, arch.RegisterFile]
    system_registers: Mapping[str, arch.SystemRegister]
    pc_width: int
    snippets: Mapping[str, ir.StatementSeq]
    envs: Mapping[str, EnvironmentFunction]

    def resolve_system_register(self, spec: str) -> tuple[str, arch.SystemRegisterField | None, int]:
        parts = spec.split(".")
        if len(parts) > 2:
            raise ValueError("system-register specifier must be register or register.field")
        name, field_name = parts[0], parts[1] if len(parts) == 2 else None
        register = self.system_registers[name]
        if field_name is None:
            return name, None, register.size
        field = next((field for field in register.fields if field.name == field_name), None)
        if field is None:
            raise ValueError(f"unknown field {spec!r}")
        return name, field, field.msb - field.lsb + 1


class StateSim(State):
    context: ContextSim
    cpu = ...
    memory = ...
    registers: dict[str, list[int]]
    system_registers: dict[str, int]
    pc: BV

    def read_register(self, name: str, index: int, value_type: ValueType) -> Value:
        rf = self.context.register_files[name]
        index %= len(rf.regs)
        bits = 0 if any(attr.name == "zero" for attr in rf.regs[index].attributes) else self.registers[name][index]
        mask = (1 << value_type.width) - 1
        return Value(value_type.width, tuple(BV(value_type.width, (bits >> (lane * value_type.width)) & mask)
                                             for lane in range(value_type.lanes)))

    def write_register(self, name: str, index: int, value: Value):
        rf = self.context.register_files[name]
        index %= len(rf.regs)
        if not any(attr.name == "zero" for attr in rf.regs[index].attributes):
            self.registers[name][index] = sum(int(lane) << (i * value.bit_width)
                                              for i, lane in enumerate(value.values))

    def read_system_register(self, name: str, part: arch.SystemRegisterField | None) -> BV:
        offset = part.lsb if part is not None else 0
        width = part.msb - part.lsb + 1 if part is not None else self.context.system_registers[name].size
        bits = (self.system_registers[name] >> offset) & ((1 << width) - 1)
        return BV(width, bits)

    def write_system_register(self, name: str, part: arch.SystemRegisterField | None, value: BV):
        offset = part.lsb if part is not None else 0
        mask = ((1 << value.width) - 1) << offset
        self.system_registers[name] = (self.system_registers[name] & ~mask) | (int(value) << offset)


class _StatementSim(Statement):
    def __init__(self, context, raw, signature):
        assert isinstance(context, ContextSim)
        super().__init__(context, raw, signature)
        self.context = context

    def verify_state(self, state):
        assert isinstance(state, StateSim)
        assert state.context is self.context


def _register_type(context, name, lanes, width):
    register_file = context.register_files[name]
    if resolve_shape(context, register_file.reg_size) != lanes * width:
        raise ValueError("register bit size does not match the statement view")
    return ValueType(width, lanes)


def _scalar_index_type(index_type):
    if index_type.lanes != 1:
        raise ValueError("register index must be scalar")
    return index_type


@register("read")
class StatementRead(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        signature.require_counts(1, 1)
        self.value_type = _register_type(context, self.spec, self.shape, signature.outputs[0].width)
        signature.check(Signature((_scalar_index_type(signature.inputs[0]),), (self.value_type,)))

    def _execute(self, state, inputs):
        return [state.read_register(self.spec, int(inputs[0][0]), self.value_type)]


@register("write")
class StatementWrite(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        signature.require_counts(2, 0)
        self.value_type = _register_type(context, self.spec, self.shape, signature.inputs[1].width)
        signature.check(Signature((_scalar_index_type(signature.inputs[0]), self.value_type), ()))

    def _execute(self, state, inputs):
        state.write_register(self.spec, int(inputs[0][0]), inputs[1])
        return []


@register("cond.write")
class StatementCondWrite(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        signature.require_counts(3, 0)
        self.value_type = _register_type(context, self.spec, self.shape, signature.inputs[2].width)
        signature.check(Signature((ValueType(1, self.shape),
                                   _scalar_index_type(signature.inputs[1]), self.value_type), ()))

    def _execute(self, state, inputs):
        condition, index, value = inputs
        if not any(lane.value for lane in condition.values):
            return []
        register_index = int(index[0])
        old = state.read_register(self.spec, register_index, self.value_type)
        value = Value(value.bit_width, tuple(new if active.value else previous
                      for active, new, previous in zip(condition.values, value.values, old.values)))
        state.write_register(self.spec, register_index, value)
        return []


@register("sys_reg.read")
class StatementSysRegRead(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        self.register_name, self.field, self.width = context.resolve_system_register(self.spec)
        signature.check(Signature.lanewise([], [self.width], self.shape))

    def _execute(self, state, inputs):
        return [Value(self.width, tuple(state.read_system_register(self.register_name, self.field)
                                       for _ in range(self.shape)))]


@register("cond.sys_reg.read")
class StatementCondSysRegRead(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        self.register_name, self.field, self.width = context.resolve_system_register(self.spec)
        signature.check(Signature.lanewise([], [self.width], self.shape).conditional(self.shape))

    def _execute(self, state, inputs):
        condition, fallback = inputs
        return [Value(self.width, tuple(state.read_system_register(self.register_name, self.field)
                                       if active.value else fallback[index]
                                       for index, active in enumerate(condition.values)))]


@register("sys_reg.write")
class StatementSysRegWrite(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        self.register_name, self.field, self.width = context.resolve_system_register(self.spec)
        signature.check(Signature.lanewise([self.width], [], self.shape))

    def _execute(self, state, inputs):
        for lane in inputs[0].values:
            state.write_system_register(self.register_name, self.field, lane)
        return []


@register("cond.sys_reg.write")
class StatementCondSysRegWrite(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        self.register_name, self.field, self.width = context.resolve_system_register(self.spec)
        signature.check(Signature.lanewise([self.width], [], self.shape).conditional(self.shape))

    def _execute(self, state, inputs):
        condition, values = inputs
        for active, lane in zip(condition.values, values.values):
            if active.value:
                state.write_system_register(self.register_name, self.field, lane)
        return []


@register("cond.pc.read")
class StatementCondPCRead(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        if self.shape != 1:
            raise ValueError("PC statements must be scalar")
        self.width = context.pc_width
        signature.check(Signature.lanewise([], [self.width], 1).conditional(1))

    def _execute(self, state, inputs):
        if not inputs[0][0].value:
            return [inputs[1]]
        result = state.pc
        return [Value(self.width, (result,))]


@register("cond.pc.write")
class StatementCondPCWrite(_StatementSim):
    def __init__(self, context, raw, signature):
        super().__init__(context, raw, signature)
        if self.shape != 1:
            raise ValueError("PC statements must be scalar")
        self.width = context.pc_width
        signature.check(Signature.lanewise([self.width], [], 1).conditional(1))

    def _execute(self, state, inputs):
        if inputs[0][0].value:
            state.pc = inputs[1][0]
        return []
