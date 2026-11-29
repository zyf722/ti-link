# TILink

[![Firmware CI](https://img.shields.io/github/actions/workflow/status/zyf722/ti-link/firmware.yml?branch=main&label=CI&logo=githubactions&logoColor=white)](https://github.com/zyf722/ti-link/actions/workflows/firmware.yml)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg?logo=gnu&logoColor=white)](LICENSE)
[![CH552G](https://img.shields.io/badge/MCU-CH552G-blue)](https://www.wch-ic.com/products/productsCenter/mcuInterface?categoryId=1&tName=USB%20dedicated%20MCU)
[![EasyEDA Pro](https://img.shields.io/badge/EDA-EasyEDA%20Pro-1765f6)](https://easyeda.com/page/download)
![Codex vibe coding](https://img.shields.io/badge/vibe_coded_with-Codex-412991?logo=data:image/svg%2bxml;base64,PHN2ZyB3aWR0aD0iMzg2IiBoZWlnaHQ9IjM4NiIgdmlld0JveD0iMTY1IDE2NSAzODYgMzg2IiBmaWxsPSJub25lIiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPgo8cGF0aCBkPSJNNTA4Ljc0OSAzMTcuMzk5QzUxNi43NzcgMjg3LjMxNCA1MDguOTkxIDI1My44ODQgNDg1LjM4OSAyMzAuMjgyQzQ2MS43ODggMjA2LjY4MSA0MjguMzYgMTk4Ljg5NSAzOTguMjczIDIwNi45MjNDMzc2LjIzMSAxODQuOTI4IDM0My4zOSAxNzQuOTU2IDMxMS4xNDggMTgzLjU5NkMyNzguOTA2IDE5Mi4yMzQgMjU1LjQ1IDIxNy4yOTIgMjQ3LjM2IDI0Ny4zNjFDMjE3LjI5MSAyNTUuNDUxIDE5Mi4yMzMgMjc4LjkxIDE4My41OTUgMzExLjE0OUMxNzQuOTU3IDM0My4zOTEgMTg0LjkyNyAzNzYuMjMyIDIwNi45MjQgMzk4LjI3NEMxOTguODk2IDQyOC4zNTkgMjA2LjY4MyA0NjEuNzg5IDIzMC4yODQgNDg1LjM5MUMyNTMuODg1IDUwOC45OTIgMjg3LjMxMyA1MTYuNzc5IDMxNy40MDEgNTA4Ljc1QzMzOS40NDIgNTMwLjc0NSAzNzIuMjg2IDU0MC43MTcgNDA0LjUyNSA1MzIuMDc5QzQzNi43NjcgNTIzLjQ0MSA0NjAuMjIzIDQ5OC4zODQgNDY4LjMxMyA0NjguMzE1QzQ5OC4zODMgNDYwLjIyNCA1MjMuNDQgNDM2Ljc2NiA1MzIuMDc4IDQwNC41MjZDNTQwLjcxNiAzNzIuMjg1IDUzMC43NDcgMzM5LjQ0MyA1MDguNzQ5IDMxNy40MDJWMzE3LjM5OVpNNDcwLjg5OSAyNDQuNzc2QzQ4Ni44OTIgMjYwLjc3IDQ5My40ODggMjgyLjYwMSA0OTAuNjg3IDMwMy40MTJMNDE1LjU3NyAyNjAuMDQ2QzQxMi40MTEgMjU4LjIxOCA0MDguNTA5IDI1OC4yMTggNDA1LjM0NSAyNjAuMDQ2TDMxNy40MDEgMzEwLjgyVjI3Ny41MjZDMzE3LjQwMSAyNzUuMTkxIDMxOC42NTIgMjczLjAwNSAzMjAuNjc2IDI3MS44MzdMMzg3LjY0NCAyMzMuMTc0QzQxNC4xNzggMjE4LjM1MyA0NDguMzQ2IDIyMi4yMjMgNDcwLjkwMSAyNDQuNzc2SDQ3MC44OTlaTTM1Ny44MzcgMzExLjE0NEwzOTguMjc1IDMzNC40OTFWMzgxLjE4NUwzNTcuODM3IDQwNC41MzJMMzE3LjM5OCAzODEuMTg1VjMzNC40OTFMMzU3LjgzNyAzMTEuMTQ0Wk0yNjQuNzc2IDI2OS42OTNDMjY1LjIwNyAyMzkuMzA1IDI4NS42NDQgMjExLjY0OSAzMTYuNDUzIDIwMy4zOTNDMzM4LjMgMTk3LjU0IDM2MC41MDUgMjAyLjc0NCAzNzcuMTI3IDIxNS41NzNMMzAyLjAxNCAyNTguOTM3QzI5OC44NDggMjYwLjc2NCAyOTYuODk4IDI2NC4xNDQgMjk2Ljg5OCAyNjcuNzk4VjM2OS4zNDZMMjY4LjA2NSAzNTIuNjk5QzI2Ni4wNDMgMzUxLjUzMSAyNjQuNzc2IDM0OS4zNTMgMjY0Ljc3NiAzNDcuMDE3VjI2OS42OTFWMjY5LjY5M1pNMjAzLjM5MSAzMTYuNDU0QzIwOS4yNDQgMjk0LjYwOCAyMjQuODU0IDI3Ny45NzggMjQ0LjI3NiAyNjkuOTk5VjM1Ni43M0MyNDQuMjc2IDM2MC4zODQgMjQ2LjIyNiAzNjMuNzYzIDI0OS4zOTIgMzY1LjU5MUwzMzcuMzM3IDQxNi4zNjVMMzA4LjUwMyA0MzMuMDEzQzMwNi40ODEgNDM0LjE4MSAzMDMuOTYxIDQzNC4xODggMzAxLjkzOSA0MzMuMDJMMjM0Ljk3MSAzOTQuMzU3QzIwOC44NjggMzc4Ljc4OSAxOTUuMTM4IDM0Ny4yNjEgMjAzLjM5MSAzMTYuNDU0Wk0yNDQuNzc1IDQ3MC45QzIyOC43ODEgNDU0LjkwNiAyMjIuMTg2IDQzMy4wNzUgMjI0Ljk4NiA0MTIuMjY0TDMwMC4wOTYgNDU1LjYzQzMwMy4yNjMgNDU3LjQ1NyAzMDcuMTY0IDQ1Ny40NTcgMzEwLjMyOCA0NTUuNjNMMzk4LjI3MyA0MDQuODU2VjQzOC4xNDlDMzk4LjI3MyA0NDAuNDg1IDM5Ny4wMjIgNDQyLjY3MSAzOTQuOTk3IDQ0My44MzlMMzI4LjAyOSA0ODIuNTAyQzMwMS40OTUgNDk3LjMyMiAyNjcuMzI3IDQ5My40NTIgMjQ0Ljc3MiA0NzAuOUgyNDQuNzc1Wk00NTAuODk3IDQ0NS45ODJDNDUwLjQ2NiA0NzYuMzcxIDQzMC4wMjkgNTA0LjAyNyAzOTkuMjIgNTEyLjI4M0MzNzcuMzczIDUxOC4xMzYgMzU1LjE2OCA1MTIuOTMyIDMzOC41NDcgNTAwLjEwMkw0MTMuNjU5IDQ1Ni43MzhDNDE2LjgyNiA0NTQuOTExIDQxOC43NzUgNDUxLjUzMiA0MTguNzc1IDQ0Ny44NzdWMzQ2LjMyOUw0NDcuNjA5IDM2Mi45NzdDNDQ5LjYzMSAzNjQuMTQ1IDQ1MC44OTcgMzY2LjMyMyA0NTAuODk3IDM2OC42NTlWNDQ1Ljk4NVY0NDUuOTgyWk01MTIuMjgyIDM5OS4yMjFDNTA2LjQyOSA0MjEuMDY4IDQ5MC44MTkgNDM3LjY5NyA0NzEuMzk3IDQ0NS42NzZWMzU4Ljk0NkM0NzEuMzk3IDM1NS4yOTIgNDY5LjQ0OCAzNTEuOTEyIDQ2Ni4yODEgMzUwLjA4NUwzNzguMzM2IDI5OS4zMTFMNDA3LjE3IDI4Mi42NjNDNDA5LjE5MiAyODEuNDk1IDQxMS43MTIgMjgxLjQ4NyA0MTMuNzM0IDI4Mi42NTVMNDgwLjcwMiAzMjEuMzE4QzUwNi44MDUgMzM2Ljg4NyA1MjAuNTM2IDM2OC40MTUgNTEyLjI4MiAzOTkuMjIxWiIgZmlsbD0id2hpdGUiLz4KPC9zdmc+Cg==)

**English** | [简体中文](README.zh-CN.md)

TILink is an unofficial, open-source USB link adapter compatible with the TI SilverLink (TI-GRAPH LINK USB). It connects calculators with a legacy 2.5 mm link port to a computer.

![TILink](assets/preview.jpg)

## Features

- [WCH CH552G](https://www.wch-ic.com/products/productsCenter/mcuInterface?categoryId=1&tName=USB%20dedicated%20MCU) microcontroller with USB-powered firmware and a single status LED.
- Low-cost hardware, with about US$1–2 in [components](hardware/manufacturing/bom.xlsx) per board and no external EEPROM, crystal, or USB-to-UART bridge.
- Mini-USB and 2.5 mm TRS female connectors, using USB VID:PID `0451:E001`.
- Native SilverLink USB protocol, compatible with [TI Connect](https://education.ti.com/en/products/computer-software/ti-connect-sw), [TiLP](https://github.com/debrouxl/tilp_and_gfm) and [WebTILP](https://web.tilp.info/).
- Open-source C firmware with instruction-level simulation and regression tests.
- Editable [EasyEDA Pro](https://easyeda.com/page/download) project, fabrication files, and a 3D-printable enclosure.

**Status LED**

| LED | Nominal timing | Status |
|---|---|---|
| Slow blinking | 200 ms on, 1,800 ms off | Waiting for a calculator or recovering the link |
| Steady on | — | Link ready, no recent data transfer |
| Fast blinking | 125 ms on, 125 ms off | Data transfer in either direction |
| Off | — | USB not yet configured or suspended |

Transfer activity is indicated for approximately 500 ms after the last successfully transferred link byte.

**Tested with WebTILP**

| Calculator | Identification | Screen capture | File transfer | Clock sync |
|---|:-:|:-:|:-:|:-:|
| TI-92 Plus | ✓ | ✓ | ✓ | ✓ |
| TI-89 Titanium | ✓ | ✓ | ✓ | ✓ |
| TI-84 Plus | ✓ | ✓ | ✓ | — |
| TI-83 Plus Silver Edition | ✓ | ✓ | ✓ | — |

A complete OS upgrade on the TI-92 Plus was also successfully performed using TI Connect.

## Hardware

Install [Git LFS](https://git-lfs.com/) before cloning the repository, or run `git lfs pull` in an existing checkout to retrieve the images and enclosure models.

- **PCB:** 44 × 25 × 1.6 mm.
- **Design:** [EasyEDA Pro project](hardware/easyeda/TILink/).
- **Schematic:** [PDF](hardware/schematic.pdf).
- **Manufacturing:** [Gerber](hardware/manufacturing/gerber.zip), [BOM](hardware/manufacturing/bom.xlsx), [placement](hardware/manufacturing/placement.xlsx).
- **Enclosure:** [STEP and STL files](hardware/enclosure/).

### Schematic

[![Schematic](assets/schematic.png)](hardware/schematic.pdf)

### PCB layout

<table>
  <tr>
    <th width="50%">Top</th>
    <th width="50%">Bottom</th>
  </tr>
  <tr>
    <td><img src="assets/pcb-top.png" alt="PCB top layers" width="100%"></td>
    <td><img src="assets/pcb-bottom.png" alt="PCB bottom layers" width="100%"></td>
  </tr>
</table>

### Assembly

<img src="assets/exploded.jpg" alt="Exploded assembly" width="420">

Print both shells at 100% scale. Fit two M3 square nuts into the lower shell, place the PCB inside, and secure the upper shell with two M3×18 screws.

## Firmware and use

### Flashing or updating the firmware

1. Download [the firmware image](firmware/dist/TILink_CH552G.hex) and install [WCHISPTool](https://www.wch-ic.com/downloads/WCHISPTool_Setup_exe.html).
2. Disconnect both cables from TILink. Hold the BOOT button, plug the Mini-USB data cable into the adapter and computer, then release BOOT after about two seconds. The CH552 enters USB ISP mode (`4348:55E0`).
3. Open WCHISPTool. Select the CH55x family, CH552, and USB download mode. Select P3.6 as the download configuration pin and enable the RST pin. Leave optional flash clearing and code protection disabled.
4. Search for the device and load `TILink_CH552G.hex` as the application program. Click Download and check that programming and verification succeed.
5. Unplug the USB cable, then reconnect it with BOOT released. TILink starts its application firmware and enumerates as `TI-GRAPH LINK USB` (`0451:E001`).

### Normal use

1. Connect TILink to the computer with a Mini-USB data cable, leaving BOOT released.
2. Connect the calculator using a straight-through 2.5 mm TRS male-to-male cable, then turn on the calculator.
3. Open TI Connect, TiLP or [WebTILP](https://web.tilp.info/) and select the SilverLink USB adapter. The LED stays on when the link is ready and blinks during data transfer.

### USB drivers on Windows

- **TI Connect:** Install the original TI SilverLink USB driver included with TI Connect.
- **TiLP:** Follow the USB driver setup for your TiLP installation.
- **WebTILP:** Use a WebUSB-capable browser such as Chrome or Edge. If required, open [Zadig](https://zadig.akeo.ie/), enable Options → List All Devices, select `TI-GRAPH LINK USB` (`0451:E001`), and install WinUSB. Reconnect TILink and grant USB access in the browser.

When switching from WinUSB to TI Connect, restore the [TI SilverLink USB driver](https://education.ti.com/en/customer-support/knowledge-base/ti-83-84-plus-family/troubleshooting-messages-unexpected-results/27430) in Device Manager. Change drivers only for the adapter in normal mode.

## Build and development

The firmware is compiled using [SDCC 4.2.0](https://sdcc.sourceforge.net/) (#13081). Install SDCC, Make, Python 3.11 or 3.12, and Poetry 2.

```sh
poetry install
poetry run make -C firmware build
cmp firmware/build/TILink_CH552G.hex firmware/dist/TILink_CH552G.hex
poetry run make -C firmware test-existing
```

The [build script](firmware/tools/build.py) and tests generate binaries, maps and summaries in `firmware/build/`. [`firmware/dist/`](firmware/dist/) contains the ready-to-flash firmware. The [test suite](firmware/tests/) executes the compiled 8051 machine code in the modeled CH552 and USB/TI link environment.

Code checks:

```sh
poetry run poe lint-check
poetry run poe format-check
poetry run poe type-check
poetry run poe cpp-format-check
poetry run poe cpp-tidy
```

## License & Disclaimer

[GPL-3.0](LICENSE)

TILink is not affiliated with, sponsored by, or endorsed by Texas Instruments Incorporated. All trademarks are the property of their respective owners.

This project was developed primarily through vibe coding and has undergone manual end-to-end testing on physical hardware. However, the hardware and firmware may not have received a comprehensive human review and may still contain compatibility, stability, or other issues. By using any content or build artifact from this project, you acknowledge and accept the associated risks.

The included SDCC startup code retains its original [license and linking exception](firmware/third_party/sdcc_runtime/).

## Acknowledgements

- [ti_graph_link](https://github.com/queueRAM/ti_graph_link): TI calculator link protocol and hardware reference
- [ESP32-Ti-Link](https://github.com/tesa-klebeband/ESP32-Ti-Link): TI link protocol implementation
