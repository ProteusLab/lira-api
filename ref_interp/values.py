from dataclasses import dataclass


def bit_mask(width: int) -> int:
    return (1 << width) - 1


@dataclass(frozen=True)
class BV:
    width: int
    value: int

    def __int__(self) -> int:
        return self.value


def bv2u(bv: BV) -> int:
    return bv.value


def bv2s(bv: BV) -> int:
    return bv.value - (1 << bv.width) if bv.value >> (bv.width - 1) else bv.value


def i2bv(value: int, width: int) -> BV:
    return BV(width, value & bit_mask(width))


@dataclass
class Value:
    bit_width: int
    values: list[BV]

    def __post_init__(self) -> None:
        if any(lane.width != self.bit_width for lane in self.values):
            raise ValueError(
                f"all lanes must be {self.bit_width}-bit, got widths "
                f"{sorted({lane.width for lane in self.values})}"
            )

    def __len__(self) -> int:
        return len(self.values)

    def __getitem__(self, i: int) -> BV:
        return self.values[i]

    def __setitem__(self, i: int, value: BV):
        self.values[i] = value
