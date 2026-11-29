"""CH552 SFR/DMA/USB transaction model running the SDCC application bytes.
USB packets are transaction events; hardware CRC rejection and DATA-toggle checks
are modeled at the SIE boundary. No USB PHY or transistor-level MCU model is used.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from mcs51 import CPU

ROOT = Path(__file__).resolve().parents[1]


class Peer(Protocol):
    def update(self, c: CH552) -> None: ...


class CH552(CPU):
    def __init__(
        self,
        rom: bytes | bytearray | None = None,
        peer: Peer | None = None,
        map_path: Path | None = None,
    ) -> None:
        self.peer = peer
        self.peer_low = 0
        self.time_us = 0
        self.timer_div = 0
        self.interrupts = {0x0B: 0, 0x43: 0}
        self.safe_writes: list[tuple[int, int]] = []
        self.last_safe = 0
        self.port_history: list[tuple[int, int, int]] = []
        self.irq_enter: int | None = None
        self.max_irq_steps = 0
        super().__init__(rom or (ROOT / "build/TILink_CH552G.bin").read_bytes())
        for a in (0x90, 0x92, 0x93, 0x96, 0x97, 0xB0):
            super().write(a, 255)
        # WCH CH552DS1 v1.8, USB_MIS_ST.5: SIE_FREE=1 while idle.
        # A test may clear it to hold an in-flight DMA transaction open.
        super().write(0xDA, 0x20)
        self.symbols: dict[str, int] = {}
        for line in (
            Path(map_path or ROOT / "build/TILink_CH552G.map").read_text().splitlines()
        ):
            m = re.match(r"\s*(?:C:\s*)?([0-9A-Fa-f]{8})\s+(_\w+)\s+", line)
            if m:
                self.symbols[m[2]] = int(m[1], 16)

    @property
    def low(self) -> int:
        p = super().read(0x90, True)
        mod = super().read(0x92)
        direction = super().read(0x93)
        # 1k pull-downs keep reset weak pull-ups below the NPN turn-on voltage.
        push = p & ~mod & direction & 0xC0
        return (push >> 3) & 0x18

    def read(self, a: int, latch: bool = False) -> int:
        v = super().read(a, latch)
        if a == 0xB0 and not latch:
            v = (v & ~0x18) | (self.peer_low | self.low)
        return v

    def write(self, a: int, v: int) -> None:
        if a == 0xD8:
            super().write(a, super().read(a) & ~(v & 0x1F))
            return
        if a == 0xA1:
            self.last_safe = (
                2 if self.last_safe == 1 and v == 0xAA else (1 if v == 0x55 else 0)
            )
        if a in (0xB1, 0xB9, 0xA9):
            if self.last_safe != 2:
                raise AssertionError(f"unprotected write to {a:02x}")
            self.safe_writes.append((a, v))
        old = self.low if a == 0x90 else None
        super().write(a, v)
        if old is not None and old != self.low:
            self.port_history.append((self.time_us, self.low, self.peer_low))

    def raw(self, a: int, v: int) -> None:
        super().write(a, v)

    def var(self, name: str) -> int:
        return self.read(self.symbols["_" + name])

    def timers(self) -> None:
        tc = super().read(0x88)
        for run, flag, lo, hi in ((0x10, 0x20, 0x8A, 0x8C), (0x40, 0x80, 0x8B, 0x8D)):
            if tc & run:
                n = super().read(lo) + (super().read(hi) << 8) + 2
                if n > 65535:
                    tc |= flag
                super().write(lo, n)
                super().write(hi, n >> 8)
        super().write(0x88, tc)

    def step(self) -> None:
        if self.peer:
            self.peer.update(self)
        if self.read(0x87) & 2:
            return
        if not self.in_irq and self.read(0xA8) & 0x80:
            vector = None
            if self.read(0xE8) & 4 and self.read(0xD8) & self.read(0xE1) & 0x17:
                vector = 0x43
            elif self.read(0xA8) & 2 and self.read(0x88) & 0x20:
                vector = 0x0B
                self.raw(0x88, self.read(0x88) & ~0x20)
            if vector is not None:
                self.call(vector)
                self.in_irq = True
                self.irq_enter = self.steps
                self.interrupts[vector] += 1
        was_irq = self.in_irq
        super().step()
        self.time_us += 1
        self.timers()
        if was_irq and not self.in_irq:
            assert self.irq_enter is not None
            self.max_irq_steps = max(self.max_irq_steps, self.steps - self.irq_enter)

    def run(self, n: int = 1000) -> None:
        for _ in range(n):
            self.step()

    def until(self, fn: Callable[[], bool | int], limit: int = 1000000) -> None:
        for _ in range(limit):
            if fn():
                return
            self.step()
        raise AssertionError(
            f"run limit pc={self.pc:04x}, state={self.var('wire_state')}, flags={self.read(0xD8):02x}"
        )

    def boot(self) -> None:
        self.until(
            lambda: self.read(0xE2) == 0x29 and self.read(0xA8) & 0x80, limit=10000
        )
        self.run(300)
        assert self.read(0xB9) == 0x86
        assert self.read(0x92) & 0xC0 == 0 and self.read(0x93) & 0xC0 == 0xC0
        assert self.read(0x96) & 0x18 == 0x18 and self.read(0x97) & 0x18 == 0x18
        assert self.low == 0

    def dma(self, ep: int) -> int:
        reg = {0: 0xEC, 1: 0xEE, 2: 0xE4}[ep]
        a = self.read(reg) | (self.read(reg + 1) << 8)
        assert not a & 1 and a + 64 <= 1024
        return a

    def fire(
        self,
        token: int = 0,
        ep: int = 0,
        flag: int = 2,
        rx: bytes = b"",
        toggle_ok: bool = True,
    ) -> None:
        assert not (self.read(0xD8) & 2), "transfer already pending"
        if flag == 2:
            if token in (0, 0x30):
                a = self.dma(ep)
                self.xram[a : a + len(rx)] = rx
                self.raw(0xDB, len(rx))
            self.raw(0xD9, token | ep | (0x40 if toggle_ok else 0))
        self.raw(0xD8, self.read(0xD8) | flag | (0x40 if toggle_ok else 0))
        self.raw(0x87, self.read(0x87) & ~2)
        self.until(
            lambda: not (self.read(0xD8) & flag) and not self.in_irq, limit=30000
        )


class USBHost:
    def __init__(self, chip: CH552 | None = None) -> None:
        self.c = chip or CH552()
        self.c.boot()
        self.trace: list[dict[str, int | str]] = []
        self.in_toggle = 0
        self.out_toggle = 0

    def reset(self) -> None:
        self.c.fire(flag=1)
        self.in_toggle = self.out_toggle = 0

    def setup(
        self, rt: int, req: int, value: int = 0, index: int = 0, length: int = 0
    ) -> None:
        b = bytes(
            (
                rt,
                req,
                value & 255,
                value >> 8,
                index & 255,
                index >> 8,
                length & 255,
                length >> 8,
            )
        )
        self.c.fire(0x30, 0, rx=b)
        self.trace.append({"setup": b.hex(), "ep0": self.c.read(0xDC)})

    def control_read(
        self, rt: int, req: int, value: int = 0, index: int = 0, length: int = 255
    ) -> bytes:
        self.setup(rt, req, value, index, length)
        data = bytearray()
        expected = 1
        while len(data) < length:
            ctrl = self.c.read(0xDC)
            if ctrl & 3 == 3:
                raise OSError("EP0 STALL")
            if ctrl & 3 == 2:
                raise OSError("premature EP0 NAK")
            assert (ctrl >> 6) & 1 == expected, "EP0 DATA toggle"
            n = self.c.read(0xDD)
            assert n <= 8
            a = self.c.dma(0)
            data.extend(self.c.xram[a : a + n])
            self.c.fire(0x20, 0)
            expected ^= 1
            if n < 8:
                break
        self.c.fire(0, 0, rx=b"")
        return bytes(data)

    def control_write(self, rt: int, req: int, value: int = 0, index: int = 0) -> None:
        self.setup(rt, req, value, index, 0)
        if self.c.read(0xDC) & 3 == 3:
            raise OSError("EP0 STALL")
        assert self.c.read(0xDD) == 0 and self.c.read(0xDC) & 0x43 == 0x40
        self.c.fire(0x20, 0)

    def enumerate(self) -> tuple[bytes, bytes, bytes]:
        self.reset()
        head = self.control_read(0x80, 6, 0x100, length=8)
        dev = self.control_read(0x80, 6, 0x100, length=18)
        self.setup(0, 5, value=7)
        assert self.c.read(0xE3) == 0
        self.c.fire(0x20, 0)
        assert self.c.read(0xE3) == 7
        conf = self.control_read(0x80, 6, 0x200, length=32)
        self.control_write(0, 9, 1)
        return head, dev, conf

    def out(self, data: bytes, duplicate: bool = False, crc_ok: bool = True) -> str:
        if not self.c.read(0xEB) & 8:
            return "DISABLED"
        ctrl = self.c.read(0xD4)
        if not crc_ok:
            return "CRC_DROP"
        if ctrl & 0x0C == 8:
            return "NAK"
        if ctrl & 0x0C == 12:
            return "STALL"
        if duplicate:
            # CH55x exposes duplicate packets with TOG_OK=0; firmware must ignore.
            self.c.fire(0, 2, rx=data, toggle_ok=False)
            return "ACK_DUP"
        assert (ctrl >> 7) & 1 == self.out_toggle
        if ctrl & 0x10:
            self.c.raw(0xD4, ctrl ^ 0x80)
        self.c.fire(0, 2, rx=data)
        self.out_toggle ^= 1
        return "ACK"

    def in_(self, ack: bool = True) -> bytes | None:
        ctrl = self.c.read(0xD2)
        if not self.c.read(0xEA) & 0x40:
            return None
        if ctrl & 3 == 2:
            return None
        if ctrl & 3 == 3:
            raise OSError("EP1 STALL")
        assert (ctrl >> 6) & 1 == self.in_toggle, "EP1 DATA toggle"
        n = self.c.read(0xD3)
        assert n <= 32
        a = self.c.dma(1)
        data = bytes(self.c.xram[a : a + n])
        if ack:
            if ctrl & 0x10:
                self.c.raw(0xD2, ctrl ^ 0x40)
            self.c.fire(0x20, 1)
            self.in_toggle ^= 1
        return data

    def clear_halt(self, ep: int) -> None:
        self.control_write(2, 1, 0, ep)
        if ep == 0x81:
            self.in_toggle = 0
        else:
            self.out_toggle = 0

    def suspend(self) -> None:
        self.c.raw(0xDA, 0x24)
        self.c.fire(flag=4)
        self.c.run(300)

    def resume(self) -> None:
        self.c.raw(0xDA, 0x20)
        self.c.fire(flag=4)
        self.c.run(300)


class Receiver:
    def __init__(
        self, latency: int = 3, fail_bit: int | None = None, stuck_ack: bool = False
    ) -> None:
        self.latency = latency
        self.fail_bit = fail_bit
        self.stuck_ack = stuck_ack
        self.bits: list[int] = []
        self.state = "idle"
        self.deadline = 0
        self.line = 0

    def update(self, c: CH552) -> None:
        if self.state == "idle" and c.low in (8, 16):
            if len(self.bits) == self.fail_bit:
                return
            self.line = c.low
            self.bits.append(int(self.line == 16))
            self.deadline = c.steps + self.latency
            self.state = "ack"
        elif self.state == "ack" and c.steps >= self.deadline:
            c.peer_low = self.line ^ 24
            self.state = "release"
        elif self.state == "release" and not (c.low & self.line) and not self.stuck_ack:
            self.deadline = c.steps + self.latency
            self.state = "idle_wait"
        elif self.state == "idle_wait" and c.steps >= self.deadline:
            c.peer_low = 0
            self.state = "idle"

    def data(self) -> bytes:
        return bytes(
            sum(b << i for i, b in enumerate(self.bits[j : j + 8]))
            for j in range(0, len(self.bits) // 8 * 8, 8)
        )


class Sender:
    def __init__(
        self,
        data: bytes,
        latency: int = 3,
        stuck_bit: int | None = None,
        disconnect_bit: int | None = None,
    ) -> None:
        self.bits = [v >> i & 1 for v in data for i in range(8)]
        self.latency = latency
        self.stuck_bit = stuck_bit
        self.disconnect_bit = disconnect_bit
        self.index = 0
        self.state = "idle"
        self.deadline = 0
        self.line = 0

    def update(self, c: CH552) -> None:
        if self.state == "idle" and self.index < len(self.bits) and not c.low:
            if self.index == self.disconnect_bit:
                return
            self.line = 16 if self.bits[self.index] else 8
            c.peer_low = self.line
            self.state = "ack"
        elif (
            self.state == "ack"
            and c.low == self.line ^ 24
            and self.index != self.stuck_bit
        ):
            self.deadline = c.steps + self.latency
            self.state = "release"
        elif self.state == "release" and c.steps >= self.deadline:
            c.peer_low = 0
            self.state = "idle_wait"
        elif self.state == "idle_wait" and not c.low:
            self.index += 1
            self.deadline = c.steps + self.latency
            self.state = "gap"
        elif self.state == "gap" and c.steps >= self.deadline:
            self.state = "idle"
