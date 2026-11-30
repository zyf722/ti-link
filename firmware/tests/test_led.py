#!/usr/bin/env python3
"""Foreground indicator and timing tests on actual SDCC firmware bytes.
Timer events are injected only through the modeled Timer0 SFR, never by
patching application state. Timing is in model instructions, not calibrated
CH552 clock cycles or physical USB timing.
"""

import hashlib
import json
import sys
import time
import unittest
from pathlib import Path
from typing import TypeVar, overload

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from ch552 import CH552, Peer, Receiver, Sender, USBHost  # noqa: E402
from test_firmware import CONF, DEV, receive, transmit  # noqa: E402

OFF, WAIT, IDLE, BUSY = range(4)
NEW = ROOT / "build"
METRICS: dict[str, object] = {}
ChipT = TypeVar("ChipT", bound=CH552)


def lit(c: CH552) -> bool:
    return not bool(c.read(0xB0, True) & 1)


def tick(c: CH552) -> None:
    n = c.interrupts[0x0B] + 1
    c.raw(0x88, c.read(0x88) | 0x20)
    c.until(lambda: c.interrupts[0x0B] >= n and not c.in_irq, limit=5000)
    c.run(160)


def display(c: CH552) -> bool:
    prev = c.var("led_sample_tick")
    for _ in range(32):
        tick(c)
        if c.var("led_sample_tick") != prev:
            return lit(c)
    raise AssertionError("foreground sample failed to advance")


def host(absent: bool = False, chip: CH552 | None = None) -> USBHost:
    c = chip or CH552()
    c.peer_low = 24 if absent else 0
    h = USBHost(c)
    _, d, k = h.enumerate()
    assert d == DEV and k == CONF
    c.run(3000)
    return h


def mode(c: CH552, want: int) -> None:
    for _ in range(25):
        if c.var("led_mode") == want:
            return
        display(c)
    raise AssertionError((c.var("led_mode"), want))


@overload
def image_chip(folder: Path) -> CH552: ...


@overload
def image_chip[ChipT: CH552](folder: Path, cls: type[ChipT]) -> ChipT: ...


def image_chip(folder: Path, cls: type[CH552] = CH552) -> CH552:
    return cls(
        (folder / "TILink_CH552G.bin").read_bytes(),
        map_path=folder / "TILink_CH552G.map",
    )


class TimingChip(CH552):
    def __init__(
        self,
        rom: bytes | bytearray | None = None,
        peer: Peer | None = None,
        map_path: Path | None = None,
    ) -> None:
        self.timer_lengths: list[int] = []
        self.timer_start: int | None = None
        self.led_writes: list[tuple[int, int, int, int]] = []
        self.link_entries: list[tuple[int, int, int, int]] = []
        self.guard = False
        super().__init__(rom=rom, peer=peer, map_path=map_path)

    def boot(self) -> None:
        super().boot()
        self.guard = True

    def write(self, a: int, v: int) -> None:
        if self.guard and a == 0xB0 and "_led_task" in self.symbols:
            old = self.read(a, True)
            assert (old ^ v) & 0xFE == 0, (
                "LED changed non-LED pins",
                hex(old),
                hex(v),
                hex(self.pc),
            )
            assert not self.in_irq, ("LED write in interrupt", hex(self.pc))
            state = self.var("wire_state")
            tx = self.var("tx_bit")
            rx = self.var("rx_bit")
            if not self.var("suspended") and self.var("configured"):
                assert state == 4 or (state == 0 and tx == rx == 0), (
                    "LED wrote during partial byte",
                    state,
                    tx,
                    rx,
                )
            self.led_writes.append((self.steps, state, tx, rx))
        super().write(a, v)

    def step(self) -> None:
        old = self.interrupts[0x0B]
        start = self.steps
        if self.guard and self.pc == self.symbols["_link_task"] and not self.in_irq:
            self.link_entries.append(
                (start, self.var("wire_state"), self.var("tx_bit"), self.var("rx_bit"))
            )
        super().step()
        if self.interrupts[0x0B] != old:
            self.timer_start = start
        if self.timer_start is not None and not self.in_irq:
            self.timer_lengths.append(self.steps - self.timer_start)
            self.timer_start = None


def finish_rx(h: USBHost, data: bytes) -> None:
    c = h.c
    received = bytearray()
    for _ in range(100000):
        c.step()
        if not (c.read(0xD2) & 3):
            packet = h.in_()
            assert packet is not None
            received.extend(packet)
        if len(received) == len(data):
            break
    assert bytes(received) == data, (received, data)


class LED(unittest.TestCase):
    def test_01_timer_body_and_layout(self) -> None:
        c = image_chip(NEW)
        start = c.symbols["_timer0_isr"]
        end = c.symbols["__sdcc_external_startup"]
        body = c.code[start:end]
        # Timer0 must only reload the timer and increment the millisecond clock.
        self.assertEqual(body, bytes.fromhex("c0e0758cf8758a30e52204f522d0e032"))
        METRICS["timer0_body_hex"] = body.hex()

    def test_02_off(self) -> None:
        c = CH552()
        USBHost(c)
        self.assertEqual([display(c) for _ in range(3)], [False] * 3)
        self.assertEqual(c.var("led_mode"), OFF)

    def test_03_wait_wave(self) -> None:
        c = host(True).c
        self.assertEqual(
            [display(c) for _ in range(160)], ([True] * 8 + [False] * 72) * 2
        )
        self.assertEqual(c.var("led_mode"), WAIT)
        self.assertEqual(c.low, 0)
        self.assertEqual(c.read(0xB0, True) & 0x18, 0x18)

    def test_04_connect_disconnect(self) -> None:
        h = host(True)
        c = h.c
        mode(c, WAIT)
        c.peer_low = 0
        c.until(lambda: c.var("wire_state") == 0, limit=12000)
        mode(c, IDLE)
        self.assertTrue(lit(c))
        transmit(h, b"connected")
        receive(h, b"connected")
        mode(c, BUSY)
        c.peer = None
        c.peer_low = 24
        c.until(lambda: c.var("wire_state") == 4, limit=12000)
        for _ in range(3):
            display(c)
            self.assertNotEqual(c.var("led_mode"), WAIT)
        display(c)
        self.assertEqual(c.var("led_mode"), WAIT)
        self.assertEqual(h.out(b"x"), "NAK")
        self.assertEqual(c.low, 0)
        c.peer_low = 0
        c.until(lambda: c.var("wire_state") == 0, limit=12000)
        mode(c, IDLE)
        self.assertTrue(lit(c))
        transmit(h, b"connected")
        receive(h, b"connected")

    def wave(self, direction: str) -> None:
        h = host()
        c = h.c
        mode(c, IDLE)
        (transmit if direction == "tx" else receive)(h, b"\x23\x6d\x00\x00")
        mode(c, BUSY)
        self.assertFalse(lit(c))
        self.assertEqual(c.var("led_phase"), 1)
        self.assertEqual(
            [display(c) for _ in range(19)],
            [False] * 4 + [True] * 5 + [False] * 5 + [True] * 5,
        )
        self.assertTrue(display(c))
        self.assertEqual(c.var("led_mode"), IDLE)

    def test_05_tx_wave(self) -> None:
        self.wave("tx")

    def test_06_rx_wave(self) -> None:
        self.wave("rx")

    def test_07_control_not_activity(self) -> None:
        h = host()
        c = h.c
        mode(c, IDLE)
        for _ in range(12):
            self.assertEqual(
                h.control_read(0xC1, 0x83, length=4), bytes([32, 180, 0, 0])
            )
            self.assertEqual(h.out(b""), "ACK")
            self.assertTrue(display(c))
            self.assertEqual(c.var("led_mode"), IDLE)
        self.assertEqual(c.var("led_byte_completed"), 0)

    def test_08_failed_first_byte(self) -> None:
        h = host()
        c = h.c
        mode(c, IDLE)
        c.peer = Receiver(fail_bit=0)
        self.assertEqual(h.out(b"x"), "ACK")
        c.until(lambda: c.var("wire_state") == 1)
        for _ in range(30):
            tick(c)
        self.assertEqual(c.var("led_byte_completed"), 0)
        self.assertEqual(c.var("led_activity"), 0)
        self.assertNotEqual(c.var("led_mode"), BUSY)
        self.assertEqual(c.var("wire_state"), 1)

    def test_09_suspend_and_reset(self) -> None:
        h = host()
        c = h.c
        mode(c, IDLE)
        self.assertTrue(lit(c))
        h.suspend()
        self.assertFalse(lit(c))
        self.assertEqual(c.var("led_mode"), OFF)
        h.resume()
        mode(c, IDLE)
        h.control_write(0, 9, 0)
        display(c)
        self.assertFalse(lit(c))
        h.control_write(0, 9, 1)
        mode(c, IDLE)
        h.reset()
        display(c)
        self.assertFalse(lit(c))

    def test_10_activity_refresh_and_tick_wrap(self) -> None:
        h = host()
        c = h.c
        mode(c, IDLE)
        for n in range(8):
            transmit(h, bytes([n]))
            receive(h, bytes([n ^ 255]))
            mode(c, BUSY)
            for _ in range(8):
                display(c)
                self.assertEqual(c.var("led_mode"), BUSY)
        for _ in range(21):
            display(c)
        self.assertTrue(lit(c))
        self.assertEqual(c.var("led_mode"), IDLE)

    def test_11_irq_paths(self) -> None:
        c = image_chip(NEW, TimingChip)
        host(chip=c)
        for _ in range(85):
            tick(c)
        self.assertTrue(c.timer_lengths)
        self.assertEqual(set(c.timer_lengths), {9})
        METRICS["timer0_instruction_counts"] = {
            "min": min(c.timer_lengths),
            "max": max(c.timer_lengths),
            "count": len(c.timer_lengths),
        }

    def test_12_active_paths(self) -> None:
        c = image_chip(NEW, TimingChip)
        h = host(chip=c)
        for latency in (1, 7, 200):
            transmit(h, bytes(range(16)), latency)
            receive(h, bytes(range(16)), latency)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3], 0)
        gaps = [
            b[0] - a[0]
            for a, b in zip(c.link_entries, c.link_entries[1:], strict=False)
            if (a[1] in (1, 2, 3) or a[2] or a[3])
            and (b[1] in (1, 2, 3) or b[2] or b[3])
        ]
        self.assertTrue(gaps)
        self.assertTrue(c.led_writes)
        METRICS["active_loop"] = {
            "min": min(gaps),
            "max": max(gaps),
            "samples": len(gaps),
            "max_stack": c.max_sp,
            "led_writes": len(c.led_writes),
        }

    def test_13_timer_injection_at_wire_phases(self) -> None:
        count = 0
        for folder in (NEW,):
            for direction in ("tx", "rx"):
                for offset in range(16):
                    c = image_chip(folder)
                    h = USBHost(c)
                    h.enumerate()
                    data = b"\x96\x69"
                    p: Receiver | Sender
                    if direction == "tx":
                        p = Receiver(7)
                        c.peer = p
                        self.assertEqual(h.out(data), "ACK")

                        def transmit_started(c: CH552 = c) -> bool:
                            return c.var("wire_state") == 1

                        c.until(transmit_started)
                    else:
                        p = Sender(data, 7)
                        c.peer = p

                        def receive_started(c: CH552 = c) -> bool:
                            return c.var("wire_state") == 3

                        c.until(receive_started)
                    c.run(offset)
                    c.raw(0x88, c.read(0x88) | 0x20)
                    if direction == "tx":

                        def transmit_finished(c: CH552 = c) -> bool:
                            return c.var("out_len") == 0

                        c.until(transmit_finished, limit=100000)
                        assert isinstance(p, Receiver)
                        self.assertEqual(p.data(), data)
                    else:
                        finish_rx(h, data)
                    self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3], 0)
                    count += 1
        METRICS["timer_overflow_offset_cases"] = count

    def test_14_usb_irq_during_led_task(self) -> None:
        # Snapshot all executed instruction boundaries of a real idle render.
        def fixture() -> tuple[USBHost, CH552]:
            c = image_chip(NEW)
            h = host(chip=c)
            mode(c, IDLE)
            c.until(lambda: c.pc == c.symbols["_led_task"], limit=40000)
            return h, c

        h, c = fixture()
        sp = c.read(0x81)
        ret = c.iram[sp - 1] | (c.iram[sp] << 8)
        path = []
        while c.pc != ret:
            path.append(c.pc)
            c.step()
            assert len(path) < 200
        count = 0
        for n in range(len(path)):
            h, c = fixture()
            c.run(n)
            self.assertEqual(c.pc, path[n])
            self.assertTrue(c.read(0xA8) & 128)
            self.assertEqual(
                h.control_read(0xC1, 0x83, length=4), bytes([32, 180, 0, 0])
            )
            c.run(500)
            transmit(h, b"\xa5")
            receive(h, b"\x5a")
            self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3], 0)
            count += 1
        METRICS["usb_control_at_idle_led_instruction_boundaries"] = count


if __name__ == "__main__":
    start = time.monotonic()
    r = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(LED)
    )
    METRICS.update(
        status="PASS" if r.wasSuccessful() else "FAIL",
        tests=r.testsRun,
        failures=len(r.failures),
        errors=len(r.errors),
        elapsed_seconds=round(time.monotonic() - start, 3),
        rom_sha256=hashlib.sha256((NEW / "TILink_CH552G.bin").read_bytes()).hexdigest(),
        scope="Actual SDCC image, modeled CH552 SFR/DMA/IRQ and USB/TI peer events; instruction counts are not physical timing.",
    )
    (NEW / "led_summary.json").write_text(json.dumps(METRICS, indent=2) + "\n")
    sys.exit(not r.wasSuccessful())
