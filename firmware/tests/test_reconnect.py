#!/usr/bin/env python3
"""Reconnection regression tests executing the compiled SDCC BIN, not a Python FSM.

Electrical absence = both inverted sense inputs HIGH (0x18), although neither
output transistor is driven. USB endpoint auto toggles and host expected toggles
are checked on every ordinary transaction by USBHost. Explicit races inject SIE
completion events; no instruction or firmware variable is patched for recovery.
"""

import hashlib
import json
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from ch552 import CH552, Peer, Receiver, Sender, USBHost  # noqa: E402
from test_firmware import receive, transmit  # noqa: E402


class GuardChip(CH552):
    def __init__(
        self,
        *,
        rom: bytes | bytearray | None = None,
        peer: Peer | None = None,
        map_path: Path | None = None,
    ) -> None:
        self.allow_usb_halt = False
        self.stalls: list[tuple[int, int, int]] = []
        super().__init__(rom=rom, peer=peer, map_path=map_path)

    def write(self, a: int, v: int) -> None:
        if (a == 0xD2 and v & 3 == 3) or (a == 0xD4 and v & 12 == 12):
            self.stalls.append((self.steps, a, v))
            assert self.allow_usb_halt, (
                "unexpected bulk STALL",
                self.steps,
                hex(a),
                hex(v),
            )
        super().write(a, v)


CASES: list[str] = []


def fresh(absent: bool = False) -> USBHost:
    c = GuardChip()
    c.peer_low = 24 if absent else 0
    h = USBHost(c)
    h.enumerate()
    return h


def idle(h: USBHost) -> None:
    h.c.peer = None
    h.c.peer_low = 0
    h.c.until(
        lambda: h.c.var("wire_state") == 0 and not h.c.var("purge_pending"), limit=12000
    )
    h.c.run(200)


def detached(h: USBHost, limit: int = 240000) -> None:
    h.c.peer = None
    h.c.peer_low = 24
    h.c.until(
        lambda: h.c.var("wire_state") == 4 and not h.c.var("purge_pending"), limit=limit
    )
    assert h.c.low == 0
    assert (
        h.c.var("out_len")
        == h.c.var("out_pos")
        == h.c.var("in_count")
        == h.c.var("in_busy")
        == 0
    )
    assert h.c.var("tx_bit") == h.c.var("rx_bit") == h.c.var("rx_byte") == 0
    assert h.c.read(0xD3) == 0


def both(h: USBHost, payload: bytes = b"fresh\x00\x55\xaa\xff") -> None:
    transmit(h, payload)
    receive(h, payload[::-1])


def toggles(h: USBHost) -> tuple[int, int, int, int]:
    return (h.c.read(0xD2) & 0x40, h.c.read(0xD4) & 0x80, h.in_toggle, h.out_toggle)


class ReconnectTests(unittest.TestCase):
    def tearDown(self) -> None:
        CASES.append(self.id().rsplit(".", 1)[-1])

    def test_01_usb_first_no_calculator_then_first_both_directions(self) -> None:
        h = fresh(True)
        h.c.run(100000)
        self.assertIsNone(h.in_())
        self.assertEqual(h.out(b"unaccepted"), "NAK")
        self.assertEqual(h.c.var("cable_status"), 0)
        self.assertEqual(h.control_read(0x82, 0, index=0x81, length=2), b"\0\0")
        idle(h)
        both(h)

    def test_02_calculator_first_baseline(self) -> None:
        both(fresh())

    def test_03_calculator_power_cycle_after_odd_toggles(self) -> None:
        h = fresh()
        both(h, b"x")
        old = toggles(h)
        self.assertEqual(old, (64, 128, 1, 1))
        detached(h)
        h.c.run(300000)
        self.assertEqual(toggles(h), old)
        idle(h)
        both(h, b"power-on")

    def test_04_trs_unplug_replug_repeated_both_toggle_phases(self) -> None:
        h = fresh()
        for n in range(12):
            both(h, bytes([n, 255 - n]))
            old = toggles(h)
            detached(h)
            h.c.run(10000)
            idle(h)
            self.assertEqual(toggles(h), old)
        both(h, b"last")

    def test_05_long_absence_tick_and_timer_wrap(self) -> None:
        h = fresh(True)
        h.c.run(1100000)  # > four 8-bit millisecond timer wraps.
        # Thirty further minutes with timer-only idle fast-forward. Actual ROM
        # executes after each advance; no queue/FSM/halt variable is changed.
        advanced = 0
        while advanced < 1800000000:
            us = 231000
            advanced += us
            c = h.c
            c.raw(c.symbols["_tick_ms"], (c.var("tick_ms") + 231) & 255)
            t = (c.read(0x8B) + (c.read(0x8D) << 8) + us * 2) & 65535
            c.raw(0x8B, t & 255)
            c.raw(0x8D, t >> 8)
            c.time_us += us
            c.run(200)
        self.assertIsNone(h.in_())
        self.assertEqual(h.out(b"x"), "NAK")
        self.assertEqual(h.c.var("cable_status"), 0)
        idle(h)
        both(h, b"after-long-idle")

    def test_06_armed_unacknowledged_in_is_discarded(self) -> None:
        for phase in range(2):
            h = fresh()
            if phase:
                both(h, b"x")
            h.control_write(0x41, 0x82, 0x0100)
            h.c.peer = Sender(b"OLD")

            def in_ready(h: USBHost = h) -> bool:
                return h.c.read(210) & 3 == 0

            h.c.until(in_ready)
            self.assertEqual(h.in_(ack=False), b"O")
            old = toggles(h)
            detached(h)
            self.assertIsNone(h.in_())
            idle(h)
            self.assertEqual(toggles(h), old)
            receive(h, b"NEW")

    def test_07_partial_rx_each_bit_discarded(self) -> None:
        for bit in range(8):
            h = fresh()
            p = Sender(b"\xa5", stuck_bit=bit)
            h.c.peer = p

            def receive_bit_ready(
                p: Sender = p, bit: int = bit, h: USBHost = h
            ) -> bool:
                return p.index == bit and h.c.var("wire_state") == 3

            h.c.until(receive_bit_ready)
            detached(h)
            idle(h)
            both(h, bytes([bit, 0x5A]))

    def test_08_partial_tx_each_bit_discarded(self) -> None:
        for bit in range(8):
            h = fresh()
            p = Receiver(fail_bit=bit)
            h.c.peer = p
            h.out(b"OLD")

            def send_bit_ready(p: Receiver = p, bit: int = bit, h: USBHost = h) -> bool:
                return len(p.bits) == bit and h.c.var("wire_state") == 1

            h.c.until(send_bit_ready)
            old = toggles(h)
            detached(h)
            idle(h)
            self.assertEqual(toggles(h), old)
            both(h, bytes([bit, 0xA5]))

    def test_09_out_accepted_during_partial_rx_never_replayed(self) -> None:
        h = fresh()
        p = Sender(b"\xa5", disconnect_bit=3)
        h.c.peer = p
        h.c.until(lambda: p.index == 3 and h.c.var("wire_state") == 0)
        self.assertEqual(h.out(b"old queued request"), "ACK")
        detached(h)
        idle(h)
        both(h, b"NEW")

    def test_10_completed_buffered_byte_plus_partial_byte_discarded(self) -> None:
        h = fresh()
        p = Sender(b"\xa5\x5a", stuck_bit=11)
        h.c.peer = p
        h.c.until(lambda: p.index == 11 and h.c.var("wire_state") == 3)
        self.assertGreater(h.c.var("in_count") + h.c.var("in_busy"), 0)
        detached(h)
        idle(h)
        receive(h, b"NEW")

    def test_11_each_single_stuck_line_bounds_drive_and_recovers(self) -> None:
        for line in (8, 16):
            h = fresh()
            h.c.peer_low = line

            def wire_stalled(h: USBHost = h) -> bool:
                return h.c.var("wire_state") == 4

            h.c.until(wire_stalled, limit=240000)
            self.assertEqual(h.c.low, 0)
            h.c.run(300000)
            self.assertIsNone(h.in_())
            self.assertEqual(h.out(b"not accepted"), "NAK")
            idle(h)
            both(h)

    def test_12_double_line_fault_never_halts(self) -> None:
        h = fresh()
        detached(h)
        h.c.run(300000)
        idle(h)
        both(h)

    def test_13_release_glitch_restarts_two_ms_qualification(self) -> None:
        h = fresh(True)
        h.c.peer_low = 0
        h.c.run(1000)
        self.assertEqual(h.c.var("wire_state"), 4)
        h.c.peer_low = 8
        h.c.run(1000)
        h.c.peer_low = 0
        h.c.run(1000)
        self.assertEqual(h.c.var("wire_state"), 4)
        idle(h)
        both(h)

    def test_14_usb_suspend_resume_idle_preserves_toggles(self) -> None:
        h = fresh()
        both(h, b"x")
        old = toggles(h)
        h.suspend()
        h.resume()
        idle(h)
        self.assertEqual(toggles(h), old)
        both(h)

    def test_15_usb_suspend_aborts_partial_tx_and_rx(self) -> None:
        for direction in ("tx", "rx"):
            h = fresh()
            if direction == "tx":
                h.out(b"OLD")

                def line_driven(h: USBHost = h) -> bool:
                    return h.c.low != 0

                h.c.until(line_driven)
            else:
                h.c.peer = Sender(b"OLD", stuck_bit=3)

                def receive_in_progress(h: USBHost = h) -> bool:
                    return h.c.var("rx_bit") == 3 and h.c.low != 0

                h.c.until(receive_in_progress)
            old = toggles(h)
            h.suspend()
            self.assertEqual(h.c.low, 0)
            h.c.peer = None
            h.c.peer_low = 0
            h.resume()
            idle(h)
            self.assertEqual(toggles(h), old)
            both(h, b"NEW")

    def test_16_usb_suspend_discards_held_in(self) -> None:
        h = fresh()
        h.c.peer = Sender(b"OLD")
        h.c.until(lambda: h.c.read(0xD2) & 3 == 0)
        old = toggles(h)
        h.suspend()
        h.c.peer = None
        h.c.peer_low = 0
        h.resume()
        idle(h)
        self.assertEqual(toggles(h), old)
        self.assertIsNone(h.in_())
        receive(h, b"NEW")

    def test_17_usb_reset_during_recovery_requires_configuration(self) -> None:
        h = fresh(True)
        h.reset()
        self.assertEqual(h.c.var("configured"), 0)
        self.assertEqual(h.out(b"x"), "NAK")
        h.c.peer_low = 0
        h.enumerate()
        both(h)

    def test_18_host_halt_survives_line_recovery_and_suspend(self) -> None:
        for ep in (0x81, 2):
            h = fresh()
            assert isinstance(h.c, GuardChip)
            h.c.allow_usb_halt = True
            h.control_write(2, 3, 0, ep)
            h.c.peer_low = 24
            h.c.run(10000)
            h.c.peer_low = 0
            idle(h)
            h.suspend()
            h.resume()
            idle(h)
            self.assertEqual(h.control_read(0x82, 0, index=ep, length=2), b"\1\0")
            if ep == 0x81:
                self.assertEqual(h.c.read(0xD2) & 3, 3)
            else:
                self.assertEqual(h.out(b"x"), "STALL")
            h.clear_halt(ep)
            idle(h)
            both(h)

    def test_19_two_host_halts_clear_one_does_not_clear_other(self) -> None:
        h = fresh()
        assert isinstance(h.c, GuardChip)
        h.c.allow_usb_halt = True
        h.control_write(2, 3, 0, 0x81)
        h.control_write(2, 3, 0, 2)
        h.clear_halt(0x81)
        idle(h)
        self.assertEqual(h.c.var("halt_out"), 1)
        self.assertEqual(h.c.var("halt_in"), 0)
        h.clear_halt(2)
        idle(h)
        both(h)

    def test_20_active_sie_defers_dma_purge_and_ack_race_preserves_toggle(self) -> None:
        h = fresh()
        h.c.peer = Sender(b"OLD")
        h.c.until(lambda: h.c.read(0xD2) & 3 == 0)
        h.c.peer = None
        h.c.peer_low = 24
        h.c.raw(0xDA, 0)
        h.c.run(10000)
        self.assertEqual(h.c.var("wire_state"), 4)
        self.assertEqual(h.c.var("purge_pending"), 1)
        self.assertGreater(h.c.read(0xD3), 0)
        self.assertIsNone(h.in_())
        # An IN already in flight completes. Hardware increments the toggle;
        # ISR retirement must precede the deferred queue purge.
        h.c.raw(0xD2, h.c.read(0xD2) ^ 0x40)
        h.in_toggle ^= 1
        h.c.raw(0xDA, 0x20)
        h.c.fire(0x20, 1)
        h.c.run(1000)
        self.assertEqual(h.c.var("purge_pending"), 0)
        idle(h)
        receive(h, b"NEW")

    def test_21_in_flight_out_completion_during_abort_is_not_replayed(self) -> None:
        h = fresh()
        detached(h)
        # Simulate an OUT whose ACK preceded the NAK transition but whose
        # completion IRQ arrives while the application is recovering.
        h.c.raw(0xD4, h.c.read(0xD4) ^ 0x80)
        h.out_toggle ^= 1
        h.c.fire(0, 2, rx=b"OLD")
        h.c.run(1000)
        self.assertEqual(h.c.var("out_len"), 0)
        idle(h)
        both(h, b"NEW")

    def test_22_control_ep_remains_live_during_absence(self) -> None:
        h = fresh(True)
        for _ in range(15):
            self.assertEqual(h.control_read(0x80, 8, length=1), b"\1")
            self.assertEqual(
                h.control_read(0xC1, 0x83, length=4), bytes([32, 180, 0, 0])
            )
        idle(h)
        both(h)

    def test_23_fifo_overflow_aborts_without_endpoint_halt(self) -> None:
        h = fresh()
        h.out(b"OLD")
        h.c.fire(flag=0x10)
        idle(h)
        both(h, b"NEW")

    def test_24_sticky_vendor_diagnostic_does_not_block_new_stream(self) -> None:
        h = fresh()
        h.c.peer = Receiver(fail_bit=0)
        h.out(b"OLD")
        h.c.until(lambda: h.c.var("wire_state") == 4, limit=240000)
        idle(h)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3], 2)
        both(h, b"NEW after timeout")
        self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3], 2)
        h.control_write(0x41, 0x81, 0x8000)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3], 0)
        self.assertEqual(h.c.var("halt_in"), 0)
        self.assertEqual(h.c.var("halt_out"), 0)


if __name__ == "__main__":
    start = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ReconnectTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {
        "status": "PASS" if result.wasSuccessful() else "FAIL",
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "cases": CASES,
        "bin_sha256": hashlib.sha256(
            (ROOT / "build/TILink_CH552G.bin").read_bytes()
        ).hexdigest(),
        "elapsed_seconds": round(time.monotonic() - start, 3),
        "scope": "actual SDCC machine code; independent host toggle expectations; CH552 SFR/IRQ model",
        "long_idle": "1.1 million instruction-time quanta plus 30 minutes timer-only fast-forward",
        "limits": "USB packet-level model, not PHY or a physical calculator/Windows bench test",
    }
    (ROOT / "build/reconnect_summary.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    sys.exit(not result.wasSuccessful())
