import pytest

from python.lira.ir import Shape
from python.lira.arch import (
    Attribute,
    Register,
    RegisterFile,
    EnvironmentFunction,
    InstructionEncoding,
    SystemRegister,
    SystemRegisterField,
)
from python.lira.ir_builder import (
    SeqBuilder,
    SnippetBuilder,
    InstructionBuilder,
    ArchBuilder,
)
from python.lira.ir_ops import Add


@pytest.fixture(scope="module")
def rv32i_rf():
    return RegisterFile(
        "XRegs",
        [],
        Shape(32),
        [Register("x0", Shape(32), [Attribute("zero", "")])]
        + [Register(f"x{i}", Shape(32)) for i in range(1, 32)],
    )


@pytest.fixture(scope="module")
def rv32i_envs():
    return {
        "sysCall": EnvironmentFunction("sysCall", [], [], []),
        "readMem16": EnvironmentFunction("readMem16", [], [32], [16]),
        "getPC": EnvironmentFunction("getPC", [], [], [32]),
        "setPC": EnvironmentFunction("setPC", [], [32], []),
        "writeMem32": EnvironmentFunction("writeMem32", [], [32, 32], []),
    }


class TestSeqBuilder:
    def test_const(self):
        seq = SeqBuilder()
        v = seq.const(42, 32)
        assert v.width == 32
        assert v.name.startswith("_t")

    def test_add_sub_mul(self):
        seq = SeqBuilder()
        a = seq.const(3, 32)
        b = seq.const(2, 32)
        assert seq.add(a, b).width == 32
        assert seq.sub(a, b).width == 32
        assert seq.mul(a, b).width == 32

    def test_bitwise_ops(self):
        seq = SeqBuilder()
        a = seq.const(0xFF, 32)
        b = seq.const(0x0F, 32)
        assert seq.and_(a, b).width == 32
        assert seq.orr(a, b).width == 32
        assert seq.xor(a, b).width == 32

    def test_shift_ops(self):
        seq = SeqBuilder()
        a = seq.const(1, 32)
        b = seq.const(4, 32)
        assert seq.lsl(a, b).width == 32
        assert seq.lsr(a, b).width == 32
        assert seq.asr(a, b).width == 32

    def test_slt(self):
        seq = SeqBuilder()
        a = seq.const(10, 32)
        b = seq.const(20, 32)
        r = seq.slt(a, b)
        assert r.width == 1

    def test_extract_low(self):
        seq = SeqBuilder()
        a = seq.const(0xFF, 32)
        r = seq.extract_low(a, 8)
        assert r.width == 8

    def test_extend_sign(self):
        seq = SeqBuilder()
        a = seq.const(1, 8)
        r = seq.extend_sign(a, 32)
        assert r.width == 32

    def test_extend_zero(self):
        seq = SeqBuilder()
        a = seq.const(1, 8)
        r = seq.extend_zero(a, 32)
        assert r.width == 32

    def test_input_output(self):
        seq = SeqBuilder()
        inp = seq.input(0, 32)
        seq.output(inp, 0)
        s = seq.build()
        assert s.stmts[0].kind == "input"
        assert s.stmts[1].kind == "output"

    def test_operations_map(self):
        snip = SnippetBuilder("test")
        a = snip.const(1, 32)
        b = snip.const(2, 32)
        snip.add(a, b)
        snip.sub(a, b)
        snip.slt(a, b)
        omap = snip.operations_map
        assert "add_32" in omap
        assert "slt_32" in omap

    def test_read_write(self, rv32i_rf):
        seq = SeqBuilder()
        reg = seq.input(0, 5)
        v = seq.read(rv32i_rf, reg)
        assert v.width == 32
        seq.write(rv32i_rf, reg, v)
        kinds = {stmt.kind for stmt in seq.build().stmts}
        assert "read" in kinds
        assert "write" in kinds

    def test_env(self, rv32i_envs):
        seq = SeqBuilder()
        pc_read = rv32i_envs["getPC"]
        result = seq.env(pc_read, [])
        assert len(result) == 1
        assert result[0].width == 32

    def test_cond_env(self, rv32i_envs):
        seq = SeqBuilder()
        cond = seq.const(1, 1)
        addr = seq.const(100, 32)
        fallback = seq.const(200, 32)
        write_mem = rv32i_envs["writeMem32"]
        result = seq.cond_env(write_mem, cond, [addr], [fallback])
        assert len(result) == 0

    def test_sys_reg_read_write(self):
        seq = SeqBuilder()
        sr = SystemRegister(
            "PSTATE", [],
            size=64,
            fields=[SystemRegisterField(name="C", attributes=[], lsb=1, msb=1),
                    SystemRegisterField(name="EL", attributes=[], lsb=2, msb=3)],
        )
        v = seq.sys_reg_read(sr, sr.fields[0])
        assert v.width == 1
        seq.sys_reg_write(sr, sr.fields[0], v)
        el = seq.sys_reg_read(sr, sr.fields[1])
        assert el.width == 2
        stmts = seq.build().stmts
        read = stmts[0]
        assert read.kind == "sys_reg.read"
        assert read.specifier == "PSTATE.C"
        write = stmts[1]
        assert write.kind == "sys_reg.write"
        assert write.inputs == [v.name]
        # width mismatch must raise
        with pytest.raises(ValueError):
            seq.sys_reg_write(sr, sr.fields[0], el)

    def test_cond_sys_reg_read_write(self):
        seq = SeqBuilder()
        sr = SystemRegister(
            "PSTATE", [],
            size=64,
            fields=[SystemRegisterField(name="C", attributes=[], lsb=1, msb=1)],
        )
        cond = seq.const(1, 1)
        fallback = seq.const(0, 1)
        v = seq.cond_sys_reg_read(sr, sr.fields[0], cond, fallback)
        assert v.width == 1
        seq.cond_sys_reg_write(sr, sr.fields[0], cond, v)
        stmts = seq.build().stmts
        read = stmts[2]
        assert read.kind == "cond.sys_reg.read"
        assert read.inputs == [cond.name, fallback.name]
        write = stmts[3]
        assert write.kind == "cond.sys_reg.write"
        assert write.inputs == [cond.name, v.name]

    def test_shape_aware_op_select(self):
        seq = SeqBuilder()
        shape = Shape(16, "VL_div_128")
        a = seq.const(5, 8)
        b = seq.const(3, 8)
        cond = seq.const(1, 1)
        v = seq.op(Add(8), [a, b], shape)
        assert v.width == 8
        s = seq.select(cond, v, a, shape)
        stmts = seq.build().stmts
        assert stmts[3].kind == "op" and stmts[3].shape == shape
        assert stmts[4].kind == "op" and stmts[4].shape == shape
        # default shape stays scalar
        scalar = seq.op(Add(8), [a, b])
        assert seq.build().stmts[5].shape == Shape(1)

    def test_shape_aware_read(self):
        seq = SeqBuilder()
        rf = RegisterFile(
            "Z", [], Shape(128, "VL_div_128"),
            [Register(f"z{i}", Shape(128, "VL_div_128")) for i in range(4)],
        )
        idx = seq.const(2, 32)
        shape = Shape(16)
        v = seq.read(rf, idx, shape, width=8)
        assert v.width == 8
        stmts = seq.build().stmts
        assert stmts[1].kind == "read"
        assert stmts[1].shape == shape
        assert stmts[1].outputs_types == [8]
        # without width override the register width is used
        full = seq.read(rf, idx, shape)
        assert full.width == 128

    def test_replicate_reduce_gather_alias(self):
        seq = SeqBuilder()
        shape = Shape(8, "VL_div_128")
        src = seq.const(7, 16)
        rep = seq.replicate(src, shape)
        assert rep.width == 16
        red = seq.reduce(Add(8), [rep, rep])
        assert red.width == 8
        idx = seq.const(0, 16)
        zero = seq.const(0, 16)
        el = seq.gather(src, idx, zero)
        assert el.width == 16
        outs = seq.alias("AddWithCarry_64", [src, src, zero], [64, 4])
        assert [o.width for o in outs] == [64, 4]
        stmts = seq.build().stmts
        kinds = [(s.kind, s.shape) for s in stmts]
        assert ("replicate", shape) in kinds
        assert ("reduce", Shape(1)) in kinds
        assert ("gather", Shape(1)) in kinds
        alias_stmt = stmts[-1]
        assert alias_stmt.kind == "alias"
        assert alias_stmt.specifier == "AddWithCarry_64"
        assert alias_stmt.outputs_types == [64, 4]

    def test_cond_write(self):
        seq = SeqBuilder()
        rf = RegisterFile(
            "X", [], Shape(64),
            [Register(f"x{i}", Shape(64)) for i in range(4)],
        )
        idx = seq.const(2, 32)
        cond = seq.const(1, 1)
        val = seq.const(42, 64)
        seq.cond_write(rf, idx, cond, val)
        stmts = seq.build().stmts
        write = stmts[-1]
        assert write.kind == "cond.write"
        assert write.inputs == [cond.name, idx.name, val.name]
        assert write.specifier == "X"


class TestSnippetBuilder:
    def test_build_snippet(self):
        sb = SnippetBuilder("test")
        a = sb.input(0, 32)
        sb.output(a, 0)
        snip = sb.build()
        assert snip.name == "test"
        assert len(snip.seq.stmts) == 2

    def test_build_decode(self):
        sb = SnippetBuilder("decode_rs2")
        enc = sb.input(0, 32)
        shift = sb.const(20, 32)
        shifted = sb.lsr(enc, shift)
        r = sb.extract_low(shifted, 5)
        sb.output(r, 0)
        snip = sb.build()
        assert len(snip.seq.stmts) == 5

    def test_build_constraint(self):
        sb = SnippetBuilder("constraint")
        enc = sb.input(0, 32)
        mask = sb.const(0xFF, 32)
        masked = sb.and_(enc, mask)
        expected = sb.const(0x33, 32)
        ok = sb.slt(masked, expected)
        sb.output(ok, 0)
        snip = sb.build()
        assert len(snip.seq.stmts) == 6


class TestInstructionBuilder:
    def test_build_add(self, rv32i_rf):
        enc = InstructionEncoding(32, 51, 4261441663, [], "", "", "")
        sb = SnippetBuilder("semantic_add")
        rd = sb.input(0, 5)
        rs1 = sb.input(1, 5)
        rs2 = sb.input(2, 5)
        v1 = sb.read(rv32i_rf, rs1)
        v2 = sb.read(rv32i_rf, rs2)
        r = sb.add(v1, v2)
        sb.write(rv32i_rf, rd, r)
        semantic = sb.build()
        ib = InstructionBuilder("add", [5, 5, 5], ["rd", "rs1", "rs2"], enc, semantic=semantic)
        instr = ib.build()
        assert instr.name == "add"
        assert instr.semantic == semantic.name
        assert len(semantic.seq.stmts) == 7

    def test_build_lhu(self, rv32i_rf, rv32i_envs):
        enc = InstructionEncoding(32, 20483, 28799, [], "", "", "")
        sb = SnippetBuilder("semantic_lhu")
        imm = sb.input(0, 32)
        rs1 = sb.input(1, 32)
        rd = sb.input(2, 32)
        v = sb.read(rv32i_rf, rs1)
        addr = sb.add(v, imm)
        val16 = sb.env(rv32i_envs["readMem16"], [addr])
        r = sb.extend_zero(val16[0], 32)
        sb.write(rv32i_rf, rd, r)
        semantic = sb.build()
        ib = InstructionBuilder("lhu", [32, 32, 32], ["imm", "rs1", "rd"], enc, semantic=semantic)
        instr = ib.build()
        assert instr.name == "lhu"

    def test_build_beq(self, rv32i_rf, rv32i_envs):
        enc = InstructionEncoding(32, 99, 28799, [], "", "", "")
        sb = SnippetBuilder("semantic_beq")
        imm = sb.input(0, 32)
        rs1 = sb.input(1, 32)
        rs2 = sb.input(2, 32)
        v1 = sb.read(rv32i_rf, rs1)
        v2 = sb.read(rv32i_rf, rs2)
        eq = sb.eq(v1, v2)
        base = sb.env(rv32i_envs["getPC"], [])
        dest = sb.add(base[0], imm)
        c4 = sb.const(4, 32)
        fallback = sb.add(base[0], c4)
        sb.cond_env(rv32i_envs["setPC"], eq, [dest], [fallback])
        semantic = sb.build()
        ib = InstructionBuilder("beq", [32, 32, 32], ["imm", "rs1", "rs2"], enc, semantic=semantic)
        instr = ib.build()
        assert instr.name == "beq"

    def test_build_ecall(self, rv32i_envs):
        enc = InstructionEncoding(32, 115, 0xFFFFFFFF, [], "", "", "")
        sb = SnippetBuilder("semantic_ecall")
        sb.env(rv32i_envs["sysCall"], [])
        semantic = sb.build()
        ib = InstructionBuilder("ecall", [], [], enc, semantic=semantic)
        instr = ib.build()
        assert instr.name == "ecall"
        assert instr.semantic == semantic.name
        assert semantic.seq.stmts[0].kind == "env"


class TestArchBuilder:
    def test_build_arch(self, rv32i_rf):
        ab = ArchBuilder("test", Register("PC", Shape(32)), [Attribute("key", "value")])
        ab.add_register_file(rv32i_rf)
        arch = ab.build()
        assert arch.name == "test"
        assert len(arch.register_files) == 1

    def test_add_env_operation_snippet(self):
        ab = ArchBuilder("test", Register("PC", Shape(32)))
        env = EnvironmentFunction("ld", [Attribute("kind", "mem")], [32], [32])
        op = Add(32)
        sb = SnippetBuilder("s1")
        a = sb.input(0, 32)
        sb.output(a, 0)
        snip = sb.build()
        ab.add_env_func(env).add_operation(op).add_snippet(snip)
        arch = ab.build()
        assert len(arch.environment_functions) == 1
        assert len(arch.operations) == 1
        assert len(arch.snippets) == 1


def test_stmt_kinds():
    from python.lira.ir_std import (
        CondEnv,
        StmtConst,
        StmtDynConst,
        StmtEnv,
        StmtInput,
        StmtOp,
        StmtOutput,
        StmtRead,
        StmtWrite,
        StmtKind,
    )

    assert StmtInput.kind is StmtKind.INPUT
    assert StmtOutput.kind is StmtKind.OUTPUT
    assert StmtConst.kind is StmtKind.CONST
    assert StmtOp.kind is StmtKind.OP
    assert StmtRead.kind is StmtKind.READ
    assert StmtWrite.kind is StmtKind.WRITE
    assert StmtEnv.kind is StmtKind.ENV
    assert CondEnv.kind is StmtKind.COND_ENV
    assert StmtDynConst.kind is StmtKind.DYN_CONST

    for member in StmtKind:
        assert member == member.value
