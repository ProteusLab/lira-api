import pytest

from python.lira.arch import Attribute, Register
from python.lira.arch_attrs import PC, ZERO


def test_pc_and_zero_are_attributes():
    assert PC == Attribute("pc", "")
    assert ZERO == Attribute("zero", "")


def test_attributes_match_registers():
    pc = Register("pc", [PC])
    zero = Register("x0", [ZERO])

    assert PC in pc.attributes
    assert ZERO in zero.attributes
    assert PC not in zero.attributes