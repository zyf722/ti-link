#!/usr/bin/env python3
"""Execute ACK-completion races at every actual abort_link instruction boundary.
No firmware variable is patched: only physical sense/SIE/DMA completion inputs.
"""

import hashlib
import json
import sys
import time
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from ch552 import Sender, USBHost  # noqa: E402
from test_firmware import receive, transmit  # noqa: E402
from test_reconnect import GuardChip, both, idle  # noqa: E402

NEW = ROOT / "build"


def fixture(folder: Path, endpoint: str, phase: int) -> USBHost:
    c = GuardChip(
        rom=(folder / "TILink_CH552G.bin").read_bytes(),
        map_path=folder / "TILink_CH552G.map",
    )
    h = USBHost(c)
    h.enumerate()
    if phase:
        transmit(h, b"x")
        receive(h, b"x")
    if endpoint == "IN":
        c.peer = Sender(b"OLD")
        c.until(lambda: c.read(0xD2) & 3 == 0)
    c.peer = None
    c.peer_low = 24
    c.raw(0xDA, 0)  # a previously started USB packet is in flight
    c.until(lambda: c.pc == c.symbols["_abort_link"], limit=6000)
    return h


def complete(h: USBHost, endpoint: str) -> None:
    c = h.c
    reg, mask, token = (0xD2, 0x40, 0x61) if endpoint == "IN" else (0xD4, 0x80, 0x42)
    if endpoint == "OUT":
        a = c.dma(2)
        c.xram[a : a + 3] = b"OLD"
        c.raw(0xDB, 3)
    c.raw(reg, c.read(reg) ^ mask)
    if endpoint == "IN":
        h.in_toggle ^= 1
    else:
        h.out_toggle ^= 1
    c.raw(0xD9, token)
    c.raw(0xD8, c.read(0xD8) | 0x42)
    c.raw(0xDA, 0x20)


def aligned(h: USBHost) -> bool:
    return ((h.c.read(0xD2) >> 6) & 1) == h.in_toggle and (
        (h.c.read(0xD4) >> 7) & 1
    ) == h.out_toggle


def finish(h: USBHost) -> None:
    h.c.run(1200)
    idle(h)
    assert h.c.var("out_len") == h.c.var("in_count") == h.c.var("in_busy") == 0
    assert h.in_() is None


start = time.monotonic()
rom = (NEW / "TILink_CH552G.bin").read_bytes()
ops = [
    ("IN NAK", bytes.fromhex("43d202"), 2),
    ("OUT NAK", bytes.fromhex("43d408"), 2),
    ("IN ACK", bytes.fromhex("53d2fc"), 1),
    ("OUT ACK", bytes.fromhex("53d4f3"), 3),
    ("invalid OUT STALL", bytes.fromhex("43d40c"), 1),
]


class InstructionRow(TypedDict):
    purpose: str
    pc: int
    machine_bytes: str
    opcode: str


instruction_rows: list[InstructionRow] = []
for name, code, count in ops:
    positions = [i for i in range(len(rom)) if rom.startswith(code, i)]
    assert len(positions) == count, (name, positions, count)
    instruction_rows += [
        {
            "purpose": name,
            "pc": p,
            "machine_bytes": code.hex(),
            "opcode": "ORL direct,#imm" if code[0] == 0x43 else "ANL direct,#imm",
        }
        for p in positions
    ]
assert b"\xe5\xd2" not in rom and b"\xe5\xd4" not in rom, (
    "endpoint value loaded into accumulator"
)

new_rows = []
for endpoint in ("IN", "OUT"):
    for phase in (0, 1):
        h = fixture(NEW, endpoint, phase)
        c = h.c
        sp = c.read(0x81)
        ret = c.iram[sp - 1] | (c.iram[sp] << 8)
        path = []
        while True:
            path.append(c.pc)
            if c.pc == ret:
                break
            c.step()
            assert len(path) < 100
        for ordinal, pc in enumerate(path):
            h = fixture(NEW, endpoint, phase)
            c = h.c
            for _ in range(ordinal):
                c.step()
            assert c.pc == pc, (ordinal, pc, c.pc)
            assert not (c.read(0xA8) & 128)
            complete(h, endpoint)
            finish(h)
            assert aligned(h), (endpoint, phase, ordinal, pc)
            both(h, bytes([0xA5, ordinal, 0, 0xFF]))
            new_rows.append(
                {
                    "endpoint": endpoint,
                    "phase": phase,
                    "instruction_boundary": ordinal,
                    "pc": pc,
                    "toggle_preserved": True,
                    "stale_buffers_cleared": True,
                    "new_bidirectional_payload": f"a5{ordinal:02x}00ff",
                }
            )

# Check all nine normal/invalid response-write instructions individually at
# their actual ROM addresses with hardware completion on either boundary.
primitive_rows = []
for row in instruction_rows:
    code = bytes.fromhex(row["machine_bytes"])
    reg = code[1]
    bit = 0x40 if reg == 0xD2 else 0x80
    for phase in (0, 1):
        for timing in ("before", "after"):
            c = GuardChip()
            c.allow_usb_halt = True
            c.raw(0xA8, 0)
            initial = 0x10 | (bit if phase else 0)
            c.raw(reg, initial)
            if timing == "before":
                c.raw(reg, c.read(reg) ^ bit)
            c.pc = row["pc"]
            c.step()
            if timing == "after":
                c.raw(reg, c.read(reg) ^ bit)
            expected = (initial | code[2]) if code[0] == 0x43 else (initial & code[2])
            expected ^= bit
            assert c.read(reg) == expected
            primitive_rows.append(
                {"pc": row["pc"], "phase": phase, "completion": timing, "pass": True}
            )
report = {
    "status": "PASS",
    "bin_sha256": hashlib.sha256(rom).hexdigest(),
    "actual_response_instructions": instruction_rows,
    "new_abort_boundaries": new_rows,
    "new_abort_boundary_cases": len(new_rows),
    "all_response_instruction_boundaries": primitive_rows,
    "response_primitive_cases": len(primitive_rows),
    "elapsed_seconds": round(time.monotonic() - start, 3),
    "scope": "Actual BIN execution and SIE ACK-completion injection at instruction boundaries; CPU instructions are atomic in this model. USB PHY/subinstruction silicon arbitration is outside this model.",
}
(ROOT / "build/toggle_atomic_summary.json").write_text(
    json.dumps(report, indent=2) + "\n"
)
print(
    json.dumps({k: v for k, v in report.items() if not isinstance(v, list)}, indent=2)
)
