#!/usr/bin/env python3
"""Build the CH552 application, never write the factory ISP area >=0x3800."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
local = ROOT / "toolchain/root/usr"
sdcc = os.environ.get("TILINK_SDCC") or shutil.which("sdcc") or str(local / "bin/sdcc")
out = ROOT / "build"
out.mkdir(exist_ok=True)
env = dict(os.environ)
env["PATH"] = str(Path(sdcc).parent) + os.pathsep + env.get("PATH", "")
cmd = [
    sdcc,
    "-mmcs51",
    "--model-small",
    "--std-sdcc11",
    "--opt-code-speed",
    "--code-size",
    "0x3800",
    "--iram-size",
    "0x100",
    "--xram-loc",
    "0xc0",
    "--xram-size",
    "0x340",
    "-I" + str(ROOT / "src"),
    "-o",
    str(out / "TILink_CH552G.hex"),
    str(ROOT / "src/tilink.c"),
]
if Path(sdcc).is_relative_to(local):
    cmd[1:1] = [
        "--nostdinc",
        "-I" + str(local / "share/sdcc/include"),
        "-L" + str(local / "share/sdcc/lib/small"),
    ]
v = subprocess.check_output([sdcc, "--version"], env=env, text=True)
p = subprocess.run(
    cmd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
)
(out / "build.log").write_text(v + "\n" + " ".join(cmd) + "\n" + p.stdout)
print(v.splitlines()[0])
print(p.stdout, end="")
if p.returncode:
    sys.exit(p.returncode)
data = {}
base = 0
for line in (out / "TILink_CH552G.hex").read_text().splitlines():
    r = bytes.fromhex(line[1:])
    assert not sum(r) & 255, "HEX checksum"
    n, a, t = r[0], int.from_bytes(r[1:3], "big"), r[3]
    assert len(r) == n + 5
    if t == 0:
        for i, b in enumerate(r[4 : 4 + n]):
            at = base + a + i
            assert at < 0x3800, "ISP protected area overlap"
            assert at not in data
            data[at] = b
    elif t == 4:
        base = int.from_bytes(r[4:6], "big") << 16
    elif t == 1:
        break
    else:
        raise ValueError("Unexpected HEX type " + str(t))
rom = bytearray([255]) * (max(data) + 1)
for a, b in data.items():
    rom[a] = b
(out / "TILink_CH552G.bin").write_bytes(rom)
report = {
    "compiler": v.splitlines()[0],
    "rom_extent_bytes": len(rom),
    "programmed_bytes": len(data),
    "application_limit": 0x3800,
    "factory_isp_preserved": True,
    "sha256_bin": hashlib.sha256(rom).hexdigest(),
    "sha256_hex": hashlib.sha256((out / "TILink_CH552G.hex").read_bytes()).hexdigest(),
}
(out / "build_summary.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report))
