#!/usr/bin/env python3
import hashlib
import json
import sys
import time
import unittest
from pathlib import Path
from typing import NotRequired, TypedDict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from ch552 import CH552, Receiver, Sender, USBHost  # noqa: E402

DEV = bytes.fromhex("1201100100000008510401e0080201020001")
CONF = bytes.fromhex("0902200001010080320904000002ff0000000705810220000007050202200000")


class FirmwareMetrics(TypedDict):
    rom_sha256: str
    max_stack_pointer: int
    max_usb_isr_instructions: int
    executed_opcodes: set[int]
    executed_addresses: set[int]
    all_byte_direction_delay_cases: int
    stream_1k_sha256: NotRequired[str]
    negative_controls: NotRequired[int]
    tests: NotRequired[int]
    failures: NotRequired[int]
    errors: NotRequired[int]
    elapsed_seconds: NotRequired[float]
    status: NotRequired[str]
    model: NotRequired[str]
    time_axis: NotRequired[str]


METRICS: FirmwareMetrics = {
    "rom_sha256": hashlib.sha256(
        (ROOT / "build/TILink_CH552G.bin").read_bytes()
    ).hexdigest(),
    "max_stack_pointer": 0,
    "max_usb_isr_instructions": 0,
    "executed_opcodes": set(),
    "executed_addresses": set(),
    "all_byte_direction_delay_cases": 0,
}


def ready() -> USBHost:
    h = USBHost()
    h.enumerate()
    return h


def recover(h: USBHost) -> None:
    h.c.peer = None
    h.c.peer_low = 0
    h.c.until(
        lambda: h.c.var("wire_state") == 0 and not h.c.var("purge_pending"), limit=10000
    )
    assert h.c.var("halt_in") == h.c.var("halt_out") == 0


def collect(c: CH552) -> None:
    METRICS["max_stack_pointer"] = max(METRICS["max_stack_pointer"], c.max_sp)
    METRICS["max_usb_isr_instructions"] = max(
        METRICS["max_usb_isr_instructions"], c.max_irq_steps
    )
    METRICS["executed_opcodes"] |= c.opcodes
    METRICS["executed_addresses"] |= c.visited


def transmit(h: USBHost, data: bytes, latency: int = 3, chunk: int = 32) -> Receiver:
    p = Receiver(latency)
    h.c.peer = p
    h.c.peer_low = 0
    for i in range(0, len(data), chunk):
        h.c.until(lambda: (h.c.read(0xD4) & 12) == 0)
        assert h.out(data[i : i + chunk]) == "ACK"
        h.c.until(lambda: h.c.var("out_len") == 0)
    collect(h.c)
    assert p.data() == data, (len(p.data()), len(data))
    return p


def receive(h: USBHost, data: bytes, latency: int = 3) -> list[int]:
    p = Sender(data, latency)
    h.c.peer = p
    h.c.peer_low = 0
    result = bytearray()
    sizes = []
    for _ in range(max(100000, len(data) * 20000)):
        h.c.step()
        if not (h.c.read(0xD2) & 3):
            pkt = h.in_()
            assert pkt is not None
            result += pkt
            sizes.append(len(pkt))
            if len(result) >= len(data):
                break
    collect(h.c)
    assert bytes(result) == data, (len(result), len(data))
    return sizes


class FirmwareTests(unittest.TestCase):
    def test_01_actual_sdcc_binary_resources(self) -> None:
        j = json.loads((ROOT / "build/build_summary.json").read_text())
        self.assertIn("SDCC", j["compiler"])
        self.assertLess(j["rom_extent_bytes"], 0x3800)
        h = ready()
        self.assertEqual([h.c.dma(i) for i in range(3)], [0, 64, 128])
        collect(h.c)

    def test_02_exact_silverlink_descriptors(self) -> None:
        h = USBHost()
        a, b, c = h.enumerate()
        self.assertEqual(a, DEV[:8])
        self.assertEqual(b, DEV)
        self.assertEqual(c, CONF)

    def test_03_ep0_short_reads_and_terminating_zlp(self) -> None:
        h = ready()
        for n in (1, 7, 8, 9, 17, 18, 64, 255):
            self.assertEqual(h.control_read(0x80, 6, 0x100, length=n), DEV[:n])
        self.assertEqual(h.control_read(0x80, 6, 0x200, length=255), CONF)

    def test_04_strings(self) -> None:
        h = ready()
        self.assertEqual(h.control_read(0x80, 6, 0x300, length=4), b"\x04\x03\x09\x04")
        for n, s in ((1, "Texas Instruments"), (2, "TI-GRAPH LINK USB")):
            d = h.control_read(0x80, 6, 0x300 + n, index=0x409, length=255)
            self.assertEqual(d[0], len(d))
            self.assertEqual(d[2:].decode("utf-16le"), s)

    def test_05_address_after_status_only(self) -> None:
        h = USBHost()
        h.reset()
        h.setup(0, 5, 42)
        self.assertEqual(h.c.read(0xE3), 0)
        h.c.fire(0x20, 0)
        self.assertEqual(h.c.read(0xE3), 42)

    def test_06_configuration_zero_naks(self) -> None:
        h = ready()
        h.control_write(0, 9, 0)
        self.assertEqual(h.out(b"x"), "NAK")
        self.assertIsNone(h.in_())
        h.control_write(0, 9, 1)
        transmit(h, b"\xa5")

    def test_07_unknown_and_malformed_setup_stall_recover(self) -> None:
        h = ready()
        for rt, req, val, idx, n in (
            (0x80, 6, 0x400, 0, 9),
            (0, 5, 128, 0, 0),
            (0, 9, 2, 0, 0),
            (2, 3, 1, 0x81, 0),
            (0x80, 0, 0, 1, 2),
            (0xC1, 0x83, 0, 0, 5),
            (0x41, 0x82, 0x2101, 0, 0),
            (0x40, 0xA2, 0, 0, 0),
        ):
            h.setup(rt, req, val, idx, n)
            self.assertEqual(h.c.read(0xDC) & 15, 15)
            self.assertEqual(h.control_read(0x80, 8, length=1), b"\x01")
        h.c.fire(0x30, 0, rx=b"bad")
        self.assertEqual(h.c.read(0xDC) & 15, 15)

    def test_08_get_status_and_halts(self) -> None:
        h = ready()
        self.assertEqual(h.control_read(0x80, 0, length=2), b"\0\0")
        for ep in (0x81, 2):
            h.control_write(2, 3, 0, ep)
            self.assertEqual(h.control_read(0x82, 0, index=ep, length=2), b"\1\0")
            h.clear_halt(ep)
            self.assertEqual(h.control_read(0x82, 0, index=ep, length=2), b"\0\0")

    def test_09_interface_alt_zero(self) -> None:
        h = ready()
        self.assertEqual(h.control_read(0x81, 10, length=1), b"\0")
        h.control_write(1, 11)
        h.setup(1, 11, 1)
        self.assertEqual(h.c.read(0xDC) & 15, 15)

    def test_10_vendor_defaults_and_parameters(self) -> None:
        h = ready()
        self.assertEqual(h.control_read(0xC1, 0x83, length=4), bytes([32, 180, 0, 0]))
        h.control_write(0x41, 0x82, 0x07A0)
        h.control_write(0x41, 0x81, 0x0120)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4), bytes([7, 160, 32, 128]))
        sizes = receive(h, bytes(range(30)))
        self.assertTrue(all(n <= 7 for n in sizes))
        h.control_write(0x41, 0x82, 0)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4)[:2], bytes([32, 180]))

    def test_11_all_256_bytes_three_latencies_both_directions(self) -> None:
        for latency in (1, 7, 200):
            h = ready()
            transmit(h, bytes(range(256)), latency)
            receive(h, bytes(range(256)), latency)
            METRICS["all_byte_direction_delay_cases"] += 512

    def test_12_one_kib_bidirectional(self) -> None:
        data = bytes((n * 73 + 51) & 255 for n in range(1024))
        h = ready()
        transmit(h, data)
        receive(h, data)
        METRICS["stream_1k_sha256"] = hashlib.sha256(data).hexdigest()

    def test_13_packet_boundaries(self) -> None:
        for n in (1, 7, 8, 31, 32, 33, 63, 64, 65):
            h = ready()
            d = bytes((i * 59) & 255 for i in range(n))
            transmit(h, d)
            receive(h, d)

    def test_14_out_nak_prevents_overwrite(self) -> None:
        h = ready()
        h.c.peer = Receiver(latency=200)
        h.out(b"first")
        self.assertEqual(h.out(b"second"), "NAK")
        h.c.until(lambda: h.c.var("out_len") == 0)
        assert isinstance(h.c.peer, Receiver)
        self.assertEqual(h.c.peer.data(), b"first")

    def test_15_in_retry_without_ack_preserves_data_toggle(self) -> None:
        h = ready()
        h.c.peer = Sender(b"abc")
        h.c.until(lambda: h.c.read(0xD2) & 3 == 0)
        a = h.in_(ack=False)
        self.assertEqual(h.in_(ack=False), a)
        self.assertEqual(h.in_(), a)

    def test_16_in_backpressure_does_not_overwrite(self) -> None:
        h = ready()
        h.control_write(0x41, 0x82, 0x0100)
        p = Sender(b"abc")
        h.c.peer = p
        h.c.until(lambda: h.c.read(0xD2) & 3 == 0)
        h.c.run(5000)
        self.assertEqual(h.in_(), b"a")
        h.c.until(lambda: h.c.read(0xD2) & 3 == 0)
        self.assertEqual(h.in_(), b"b")
        h.c.until(lambda: h.c.read(0xD2) & 3 == 0)
        self.assertEqual(h.in_(), b"c")

    def test_17_duplicate_and_bad_crc_not_redelivered(self) -> None:
        h = ready()
        p = Receiver()
        h.c.peer = p
        self.assertEqual(h.out(b"\xa5", crc_ok=False), "CRC_DROP")
        self.assertEqual(h.out(b"\xa5"), "ACK")
        h.c.until(lambda: h.c.var("out_len") == 0)
        h.c.until(lambda: (h.c.read(0xD4) & 12) == 0)
        self.assertEqual(h.out(b"\xa5", duplicate=True), "ACK_DUP")
        h.c.run(1000)
        self.assertEqual(p.data(), b"\xa5")
        self.assertEqual(h.out(b"\x5a"), "ACK")
        h.c.until(lambda: h.c.var("out_len") == 0)
        self.assertEqual(p.data(), b"\xa5\x5a")

    def test_18_zero_length_out_is_noop(self) -> None:
        h = ready()
        self.assertEqual(h.out(b""), "ACK")
        h.c.run(100)
        self.assertEqual(h.c.low, 0)
        transmit(h, b"next")

    def test_19_oversize_out_stalls_safely(self) -> None:
        h = ready()
        h.out(bytes(range(33)))
        self.assertEqual(h.c.var("halt_out"), 1)
        self.assertEqual(h.c.low, 0)
        h.clear_halt(2)
        transmit(h, b"ok")

    def test_20_tx_missing_ack_each_bit(self) -> None:
        for bit in range(8):
            h = ready()
            p = Receiver(fail_bit=bit)
            h.c.peer = p
            h.out(b"\xa5")

            def wire_stalled(h: USBHost = h) -> bool:
                return h.c.var("wire_state") == 4

            h.c.until(wire_stalled, limit=400000)
            self.assertEqual(h.c.low, 0)
            self.assertEqual(h.c.var("cable_status") & 3, 2)
            recover(h)
            transmit(h, b"\x5a")

    def test_21_tx_ack_stuck(self) -> None:
        h = ready()
        h.c.peer = Receiver(stuck_ack=True)
        h.out(b"\xa5")
        h.c.until(lambda: h.c.var("wire_state") == 4, limit=400000)
        self.assertEqual(h.c.low, 0)
        self.assertEqual(h.c.var("cable_status") & 3, 3)

    def test_22_rx_stuck_each_bit(self) -> None:
        for bit in range(8):
            h = ready()
            h.c.peer = Sender(b"\xa5", stuck_bit=bit)

            def wire_stalled(h: USBHost = h) -> bool:
                return h.c.var("wire_state") == 4

            h.c.until(wire_stalled, limit=500000)
            self.assertEqual(h.c.low, 0)
            recover(h)
            receive(h, b"\x5a")

    def test_23_rx_disconnect_mid_byte(self) -> None:
        for bit in range(1, 8):
            h = ready()
            h.c.peer = Sender(b"\xa5", disconnect_bit=bit)

            def wire_stalled(h: USBHost = h) -> bool:
                return h.c.var("wire_state") == 4

            h.c.until(wire_stalled, limit=500000)
            self.assertEqual(h.c.low, 0)
            self.assertEqual(h.c.var("cable_status") & 0x30, 0x20)

    def test_24_both_lines_low(self) -> None:
        h = ready()
        h.c.peer_low = 24
        h.c.until(lambda: h.c.var("wire_state") == 4)
        self.assertEqual(h.c.low, 0)
        self.assertEqual(h.c.var("halt_in"), 0)
        self.assertEqual(h.c.var("cable_status"), 0)
        recover(h)
        receive(h, b"reconnected")

    def test_25_bus_reset_aborts_tx_and_reenumerates(self) -> None:
        h = ready()
        h.out(b"abc")
        h.c.until(lambda: h.c.low != 0)
        h.reset()
        self.assertEqual(h.c.low, 0)
        self.assertEqual(h.c.var("configured"), 0)
        self.assertEqual(h.enumerate()[1], DEV)
        transmit(h, b"ok")

    def test_26_bus_reset_aborts_rx(self) -> None:
        h = ready()
        h.c.peer = Sender(b"abc", stuck_bit=0)
        h.c.until(lambda: h.c.low != 0)
        h.c.peer = None
        h.c.peer_low = 0
        h.reset()
        self.assertEqual(h.c.low, 0)
        h.enumerate()
        receive(h, b"ok")

    def test_27_suspend_idle_wake_preserves_configuration(self) -> None:
        h = ready()
        h.suspend()
        self.assertTrue(h.c.read(0x87) & 2)
        self.assertEqual(h.c.low, 0)
        self.assertEqual(h.c.read(0x97) & 0x18, 0)
        self.assertTrue(h.c.read(0xB0, True) & 1)
        h.resume()
        self.assertFalse(h.c.read(0x87) & 2)
        self.assertEqual(h.c.read(0x97) & 0x18, 0x18)
        self.assertEqual(h.control_read(0x80, 8, length=1), b"\1")
        transmit(h, b"ok")

    def test_28_suspend_partial_aborts_without_stuck_drive(self) -> None:
        h = ready()
        h.out(b"abc")
        h.c.until(lambda: h.c.low != 0)
        h.suspend()
        self.assertEqual(h.c.low, 0)
        h.resume()
        self.assertEqual(h.c.var("halt_out"), 0)
        recover(h)
        transmit(h, b"ok")

    def test_29_control_endpoint_responsive_during_link_timeout(self) -> None:
        h = ready()
        h.out(b"x")
        h.c.until(lambda: h.c.low != 0)
        for _ in range(10):
            self.assertEqual(h.control_read(0x80, 6, 0x100, length=18), DEV)
        self.assertFalse(h.c.var("halt_out"))
        self.assertTrue(h.c.var("out_len"))

    def test_30_partial_rx_cannot_be_interrupted_by_tx(self) -> None:
        h = ready()
        p = Sender(b"\xa5", disconnect_bit=3)
        h.c.peer = p
        h.c.until(lambda: p.index == 3 and h.c.var("wire_state") == 0)
        h.out(b"\x5a")
        h.c.run(1000)
        self.assertEqual(h.c.var("tx_bit"), 0)
        self.assertEqual(h.c.low, 0)

    def test_31_fault_status_clear_vendor_control(self) -> None:
        h = ready()
        h.c.peer = Receiver(fail_bit=0)
        h.out(b"x")
        h.c.until(lambda: h.c.var("wire_state") == 4, limit=400000)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3] & 3, 2)
        h.control_write(0x41, 0x81, 0x8100)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4)[3], 0x80)

    def test_32_negative_controls(self) -> None:
        rom = (ROOT / "build/TILink_CH552G.bin").read_bytes()
        mutations = []
        bad = bytearray(rom)
        p = rom.index(DEV)
        bad[p + 8] ^= 1
        mutations.append(("VID changed", bad, "descriptor"))
        bad = bytearray(rom)
        p = rom.index(bytes([0x75, 0xEB, 0x08]))
        bad[p + 2] = 0
        mutations.append(("EP2 disabled", bad, "ep2"))
        bad = bytearray(rom)
        p = rom.index(bytes([0x75, 0xE2, 0x29]))
        bad[p + 2] = 9
        mutations.append(("USB pullup disabled", bad, "boot"))
        for name, b, kind in mutations:
            caught = False
            try:
                h = USBHost(CH552(b))
                if kind == "descriptor":
                    assert h.enumerate()[1] == DEV
                if kind == "ep2":
                    h.enumerate()
                    assert h.out(b"\xa5") == "ACK"
            except (OSError, AssertionError):
                caught = True
            self.assertTrue(caught, name)
        METRICS["negative_controls"] = len(mutations)

    def test_33_reconfiguration_restores_vendor_defaults(self) -> None:
        h = ready()
        h.control_write(0x41, 0x82, 0x0710)
        h.control_write(0x41, 0x81, 0x0120)
        h.control_write(0, 9, 1)
        self.assertEqual(h.control_read(0xC1, 0x83, length=4), bytes([32, 180, 0, 0]))
        transmit(h, b"configuration reset")

    def test_34_reset_during_suspend_restores_sense_pullups(self) -> None:
        h = ready()
        h.suspend()
        self.assertEqual(h.c.read(0x97) & 0x18, 0)
        h.reset()
        self.assertEqual(h.c.read(0x97) & 0x18, 0x18)
        self.assertEqual(h.c.var("suspended"), 0)
        self.assertEqual(h.c.low, 0)
        h.enumerate()
        transmit(h, b"awake")
        receive(h, b"awake")


if __name__ == "__main__":
    start = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(FirmwareTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    METRICS.update(
        {
            "tests": result.testsRun,
            "failures": len(result.failures),
            "errors": len(result.errors),
            "elapsed_seconds": round(time.monotonic() - start, 3),
            "status": "PASS" if result.wasSuccessful() else "FAIL",
            "model": "actual SDCC BIN / 8051 ISA / CH552 SFR-DMA-IRQ / USB host transactions",
            "time_axis": "adjustable instruction-time quantum; not a calibrated CH552 timing model",
        }
    )
    report = {
        **METRICS,
        "executed_opcodes": sorted(METRICS["executed_opcodes"]),
        "executed_addresses": len(METRICS["executed_addresses"]),
    }
    (ROOT / "build/simulation_summary.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    sys.exit(not result.wasSuccessful())
