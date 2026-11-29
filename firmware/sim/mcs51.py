"""MCS-51 instruction interpreter with separated IRAM/SFR spaces.
All normal 8051 opcodes are explicit; reserved A5 raises instead of passing.
Instruction time is an adjustable behavioral-model time quantum, not silicon timing.
"""


class CPU:
    def __init__(self, rom: bytes | bytearray) -> None:
        self.code = bytes(rom) + b"\xff" * (65536 - len(rom))
        self.iram = bytearray(256)
        self.sfr = bytearray(128)
        self.xram = bytearray(1024)
        self.pc = 0
        self.steps = 0
        self.max_sp = 7
        self.in_irq = False
        self.write(0x81, 7)
        self.visited: set[int] = set()
        self.opcodes: set[int] = set()

    def read(self, a: int, latch: bool = False) -> int:
        return self.iram[a] if a < 128 else self.sfr[a - 128]

    def write(self, a: int, v: int) -> None:
        if a < 128:
            self.iram[a] = v & 255
        else:
            self.sfr[a - 128] = v & 255

    @property
    def a(self) -> int:
        return self.read(0xE0)

    @a.setter
    def a(self, v: int) -> None:
        self.write(0xE0, v)

    @property
    def psw(self) -> int:
        return self.read(0xD0)

    @psw.setter
    def psw(self, v: int) -> None:
        self.write(0xD0, v)

    @property
    def c(self) -> int:
        return self.psw >> 7

    @c.setter
    def c(self, v: int) -> None:
        self.psw = (self.psw & 127) | ((1 if v else 0) << 7)

    @property
    def dptr(self) -> int:
        return self.read(0x82) | (self.read(0x83) << 8)

    @dptr.setter
    def dptr(self, v: int) -> None:
        self.write(0x82, v)
        self.write(0x83, v >> 8)

    def r(self, n: int) -> int:
        return self.iram[(self.psw & 0x18) + n]

    def wr(self, n: int, v: int) -> None:
        self.iram[(self.psw & 0x18) + n] = v & 255

    def fetch(self) -> int:
        v = self.code[self.pc]
        self.pc = (self.pc + 1) & 65535
        return v

    def word(self) -> int:
        return (self.fetch() << 8) | self.fetch()

    def rel(self, condition: bool | int) -> None:
        n = self.fetch()
        if condition:
            self.pc = (self.pc + (n if n < 128 else n - 256)) & 65535

    def bit(self, b: int, latch: bool = False) -> int:
        a = (b & 0xF8) if b >= 128 else 0x20 + (b >> 3)
        return (self.read(a, latch) >> (b & 7)) & 1

    def wbit(self, b: int, v: int) -> None:
        a = (b & 0xF8) if b >= 128 else 0x20 + (b >> 3)
        self.write(
            a, (self.read(a, True) & ~(1 << (b & 7))) | ((1 if v else 0) << (b & 7))
        )

    def push(self, v: int) -> None:
        sp = (self.read(0x81) + 1) & 255
        if not sp:
            raise AssertionError("stack overflow")
        self.write(0x81, sp)
        self.iram[sp] = v & 255
        self.max_sp = max(self.max_sp, sp)

    def pop(self) -> int:
        sp = self.read(0x81)
        v = self.iram[sp]
        self.write(0x81, sp - 1)
        return v

    def call(self, a: int) -> None:
        self.push(self.pc & 255)
        self.push(self.pc >> 8)
        self.pc = a

    def operand(self, op: int) -> int:
        n = op & 15
        if n == 4:
            return self.fetch()
        if n == 5:
            return self.read(self.fetch())
        if n in (6, 7):
            return self.iram[self.r(n - 6)]
        return self.r(n - 8)

    def arithmetic(self, b: int, sub: bool = False, carry: bool = False) -> None:
        a = self.a
        c = self.c if carry else 0
        n = a - b - c if sub else a + b + c
        cy = n < 0 if sub else n > 255
        ac = (a & 15) < ((b & 15) + c) if sub else (a & 15) + (b & 15) + c > 15
        result = n & 255
        ov = (
            ((a ^ b) & (a ^ result) & 128) != 0
            if sub
            else ((~(a ^ b)) & (a ^ result) & 128) != 0
        )
        self.psw = (self.psw & 0x3B) | (int(cy) << 7) | (int(ac) << 6) | (int(ov) << 2)
        self.a = result

    def step(self) -> None:
        start = self.pc
        op = self.fetch()
        self.steps += 1
        self.visited.add(start)
        self.opcodes.add(op)
        if op == 0:
            pass
        elif op & 31 in (1, 17):
            a = (self.pc + 1) & 0xF800 | (op & 0xE0) << 3 | self.fetch()
            if op & 31 == 17:
                self.call(a)
            else:
                self.pc = a
        elif op == 2:
            self.pc = self.word()
        elif op == 0x12:
            self.call(self.word())
        elif op in (0x22, 0x32):
            hi = self.pop()
            self.pc = (hi << 8) | self.pop()
            if op == 0x32:
                self.in_irq = False
        elif op == 0x73:
            self.pc = (self.dptr + self.a) & 65535
        elif op == 0x80:
            self.rel(True)
        elif op in (0x40, 0x50, 0x60, 0x70):
            self.rel(
                {
                    0x40: bool(self.c),
                    0x50: not self.c,
                    0x60: self.a == 0,
                    0x70: self.a != 0,
                }[op]
            )
        elif op in (0x10, 0x20, 0x30):
            b = self.fetch()
            v = self.bit(b, op == 0x10)
            if op == 0x10 and v:
                self.wbit(b, 0)
            self.rel(not v if op == 0x30 else v)
        elif op in (3, 0x13, 0x23, 0x33):
            a = self.a
            c = self.c
            if op == 3:
                self.a = (a >> 1) | (a << 7)
            elif op == 0x23:
                self.a = (a << 1) | (a >> 7)
            elif op == 0x13:
                self.a = (a >> 1) | (c << 7)
                self.c = a & 1
            else:
                self.a = (a << 1) | c
                self.c = a >> 7
        elif 4 <= op <= 15 or 0x14 <= op <= 0x1F:
            d = 1 if op < 16 else -1
            n = op & 15
            if n == 4:
                self.a += d
            elif n == 5:
                a = self.fetch()
                self.write(a, self.read(a, True) + d)
            elif n in (6, 7):
                a = self.r(n - 6)
                self.iram[a] = (self.iram[a] + d) & 255
            else:
                self.wr(n - 8, self.r(n - 8) + d)
        elif 0x24 <= op <= 0x2F:
            self.arithmetic(self.operand(op))
        elif 0x34 <= op <= 0x3F:
            self.arithmetic(self.operand(op), carry=True)
        elif 0x94 <= op <= 0x9F:
            self.arithmetic(self.operand(op), sub=True, carry=True)
        elif 0x42 <= op <= 0x6F and (op & 15) >= 2:
            kind = op >> 4
            n = op & 15

            def fn(a: int, b: int) -> int:
                return (a | b) if kind == 4 else ((a & b) if kind == 5 else (a ^ b))

            if n in (2, 3):
                a = self.fetch()
                v = self.a if n == 2 else self.fetch()
                self.write(a, fn(self.read(a, True), v))
            else:
                self.a = fn(self.a, self.operand(op))
        elif op in (0x72, 0x82, 0xA0, 0xB0):
            b = self.bit(self.fetch())
            if op in (0xA0, 0xB0):
                b ^= 1
            self.c = self.c | b if op in (0x72, 0xA0) else self.c & b
        elif op == 0x74:
            self.a = self.fetch()
        elif op == 0x75:
            a = self.fetch()
            self.write(a, self.fetch())
        elif op in (0x76, 0x77):
            self.iram[self.r(op - 0x76)] = self.fetch()
        elif 0x78 <= op <= 0x7F:
            self.wr(op - 0x78, self.fetch())
        elif op in (0x83, 0x93):
            self.a = self.code[
                (self.a + (self.pc if op == 0x83 else self.dptr)) & 65535
            ]
        elif op == 0x84:
            b = self.read(0xF0)
            self.c = 0
            if b:
                self.a, q = divmod(self.a, b)
                self.write(0xF0, q)
                self.psw &= ~4
            else:
                self.psw |= 4
        elif op == 0x85:
            a = self.fetch()
            b = self.fetch()
            self.write(b, self.read(a))
        elif op in (0x86, 0x87):
            self.write(self.fetch(), self.iram[self.r(op - 0x86)])
        elif 0x88 <= op <= 0x8F:
            self.write(self.fetch(), self.r(op - 0x88))
        elif op == 0x90:
            self.dptr = self.word()
        elif op == 0x92:
            self.wbit(self.fetch(), self.c)
        elif op == 0xA2:
            self.c = self.bit(self.fetch())
        elif op == 0xA3:
            self.dptr = (self.dptr + 1) & 65535
        elif op == 0xA4:
            n = self.a * self.read(0xF0)
            self.a = n
            self.write(0xF0, n >> 8)
            self.c = 0
            self.psw = (self.psw & ~4) | (4 if n > 255 else 0)
        elif op in (0xA6, 0xA7):
            self.iram[self.r(op - 0xA6)] = self.read(self.fetch())
        elif 0xA8 <= op <= 0xAF:
            self.wr(op - 0xA8, self.read(self.fetch()))
        elif op in (0xB2, 0xC2, 0xD2):
            b = self.fetch()
            self.wbit(b, 1 - self.bit(b, True) if op == 0xB2 else int(op == 0xD2))
        elif op in (0xB3, 0xC3, 0xD3):
            self.c = 1 - self.c if op == 0xB3 else int(op == 0xD3)
        elif 0xB4 <= op <= 0xBF:
            n = op & 15
            if n == 4:
                a = self.a
                b = self.fetch()
            elif n == 5:
                a = self.a
                b = self.read(self.fetch())
            elif n in (6, 7):
                a = self.iram[self.r(n - 6)]
                b = self.fetch()
            else:
                a = self.r(n - 8)
                b = self.fetch()
            self.c = a < b
            self.rel(a != b)
        elif op == 0xC0:
            self.push(self.read(self.fetch()))
        elif op == 0xD0:
            a = self.fetch()
            self.write(a, self.pop())
        elif op == 0xC4:
            self.a = (self.a << 4) | (self.a >> 4)
        elif 0xC5 <= op <= 0xCF:
            n = op & 15
            v = self.a
            if n == 5:
                a = self.fetch()
                self.a = self.read(a)
                self.write(a, v)
            elif n in (6, 7):
                a = self.r(n - 6)
                self.a = self.iram[a]
                self.iram[a] = v
            else:
                self.a = self.r(n - 8)
                self.wr(n - 8, v)
        elif op == 0xD4:
            a = self.a
            c = self.c
            if (a & 15) > 9 or self.psw & 0x40:
                a += 6
            if a > 0x9F or c:
                a += 0x60
            self.c = c or a > 255
            self.a = a
        elif op == 0xD5:
            a = self.fetch()
            v = (self.read(a, True) - 1) & 255
            self.write(a, v)
            self.rel(v != 0)
        elif op in (0xD6, 0xD7):
            a = self.r(op - 0xD6)
            v = self.iram[a]
            self.iram[a] = (v & 0xF0) | (self.a & 15)
            self.a = (self.a & 0xF0) | (v & 15)
        elif 0xD8 <= op <= 0xDF:
            n = op - 0xD8
            v = (self.r(n) - 1) & 255
            self.wr(n, v)
            self.rel(v != 0)
        elif op in (0xE0, 0xE2, 0xE3, 0xF0, 0xF2, 0xF3):
            a = self.dptr if op & 15 == 0 else (self.read(0xA0) << 8) | self.r(op & 1)
            if a >= len(self.xram):
                raise AssertionError(f"XRAM {a:04x} outside CH552 at {start:04x}")
            if op & 0x10:
                self.xram[a] = self.a
            else:
                self.a = self.xram[a]
        elif op == 0xE4:
            self.a = 0
        elif op == 0xE5:
            self.a = self.read(self.fetch())
        elif op in (0xE6, 0xE7):
            self.a = self.iram[self.r(op - 0xE6)]
        elif 0xE8 <= op <= 0xEF:
            self.a = self.r(op - 0xE8)
        elif op == 0xF4:
            self.a ^= 255
        elif op == 0xF5:
            self.write(self.fetch(), self.a)
        elif op in (0xF6, 0xF7):
            self.iram[self.r(op - 0xF6)] = self.a
        elif 0xF8 <= op <= 0xFF:
            self.wr(op - 0xF8, self.a)
        else:
            raise AssertionError(f"Unsupported/reserved opcode {op:02x} at {start:04x}")
        self.psw = (self.psw & 254) | (self.a.bit_count() & 1)
