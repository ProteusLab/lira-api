from dataclasses import dataclass


@dataclass(frozen=True)
class BV:
    width: int
    value: int

    def __post_init__(self):
        if not isinstance(self.width, int) or self.width <= 0:
            raise ValueError("bit width must be a positive integer")
        if not isinstance(self.value, int) or not 0 <= self.value < (1 << self.width):
            raise ValueError("BV storage must be an unsigned integer fitting its width")

    def __int__(self) -> int:
        return self.value

    @staticmethod
    def from_int(value: int, width: int) -> "BV":
        return BV(width, value)

    def bv2u(self) -> int:
        return self.value

    def bv2s(self) -> int:
        return self.value - (1 << self.width) if self.value >> (self.width - 1) else self.value


@dataclass(frozen=True)
class Value:
    bit_width: int
    values: tuple[BV, ...]

    def __post_init__(self):
        if not isinstance(self.bit_width, int) or self.bit_width <= 0:
            raise ValueError("bit width must be a positive integer")
        object.__setattr__(self, "values", tuple(self.values))
        if not self.values:
            raise ValueError("values must have at least one lane")
        if any(lane.width != self.bit_width for lane in self.values):
            raise ValueError("all lanes must have the declared bit width")

    def __len__(self) -> int:
        return len(self.values)

    def __getitem__(self, index: int) -> BV:
        return self.values[index]
