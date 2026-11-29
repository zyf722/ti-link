# TILink

[![Firmware CI](https://img.shields.io/github/actions/workflow/status/zyf722/ti-link/firmware.yml?branch=main&label=CI&logo=githubactions&logoColor=white)](https://github.com/zyf722/ti-link/actions/workflows/firmware.yml)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg?logo=gnu&logoColor=white)](LICENSE)
[![CH552G](https://img.shields.io/badge/MCU-CH552G-blue)](https://www.wch.cn/products/CH552.html)
[![EasyEDA Pro](https://img.shields.io/badge/EDA-EasyEDA%20Pro-1765f6)](https://lceda.cn/page/download)
![Codex vibe coding](https://img.shields.io/badge/vibe_coded_with-Codex-412991?logo=data:image/svg%2bxml;base64,PHN2ZyB3aWR0aD0iMzg2IiBoZWlnaHQ9IjM4NiIgdmlld0JveD0iMTY1IDE2NSAzODYgMzg2IiBmaWxsPSJub25lIiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPgo8cGF0aCBkPSJNNTA4Ljc0OSAzMTcuMzk5QzUxNi43NzcgMjg3LjMxNCA1MDguOTkxIDI1My44ODQgNDg1LjM4OSAyMzAuMjgyQzQ2MS43ODggMjA2LjY4MSA0MjguMzYgMTk4Ljg5NSAzOTguMjczIDIwNi45MjNDMzc2LjIzMSAxODQuOTI4IDM0My4zOSAxNzQuOTU2IDMxMS4xNDggMTgzLjU5NkMyNzguOTA2IDE5Mi4yMzQgMjU1LjQ1IDIxNy4yOTIgMjQ3LjM2IDI0Ny4zNjFDMjE3LjI5MSAyNTUuNDUxIDE5Mi4yMzMgMjc4LjkxIDE4My41OTUgMzExLjE0OUMxNzQuOTU3IDM0My4zOTEgMTg0LjkyNyAzNzYuMjMyIDIwNi45MjQgMzk4LjI3NEMxOTguODk2IDQyOC4zNTkgMjA2LjY4MyA0NjEuNzg5IDIzMC4yODQgNDg1LjM5MUMyNTMuODg1IDUwOC45OTIgMjg3LjMxMyA1MTYuNzc5IDMxNy40MDEgNTA4Ljc1QzMzOS40NDIgNTMwLjc0NSAzNzIuMjg2IDU0MC43MTcgNDA0LjUyNSA1MzIuMDc5QzQzNi43NjcgNTIzLjQ0MSA0NjAuMjIzIDQ5OC4zODQgNDY4LjMxMyA0NjguMzE1QzQ5OC4zODMgNDYwLjIyNCA1MjMuNDQgNDM2Ljc2NiA1MzIuMDc4IDQwNC41MjZDNTQwLjcxNiAzNzIuMjg1IDUzMC43NDcgMzM5LjQ0MyA1MDguNzQ5IDMxNy40MDJWMzE3LjM5OVpNNDcwLjg5OSAyNDQuNzc2QzQ4Ni44OTIgMjYwLjc3IDQ5My40ODggMjgyLjYwMSA0OTAuNjg3IDMwMy40MTJMNDE1LjU3NyAyNjAuMDQ2QzQxMi40MTEgMjU4LjIxOCA0MDguNTA5IDI1OC4yMTggNDA1LjM0NSAyNjAuMDQ2TDMxNy40MDEgMzEwLjgyVjI3Ny41MjZDMzE3LjQwMSAyNzUuMTkxIDMxOC42NTIgMjczLjAwNSAzMjAuNjc2IDI3MS44MzdMMzg3LjY0NCAyMzMuMTc0QzQxNC4xNzggMjE4LjM1MyA0NDguMzQ2IDIyMi4yMjMgNDcwLjkwMSAyNDQuNzc2SDQ3MC44OTlaTTM1Ny44MzcgMzExLjE0NEwzOTguMjc1IDMzNC40OTFWMzgxLjE4NUwzNTcuODM3IDQwNC41MzJMMzE3LjM5OCAzODEuMTg1VjMzNC40OTFMMzU3LjgzNyAzMTEuMTQ0Wk0yNjQuNzc2IDI2OS42OTNDMjY1LjIwNyAyMzkuMzA1IDI4NS42NDQgMjExLjY0OSAzMTYuNDUzIDIwMy4zOTNDMzM4LjMgMTk3LjU0IDM2MC41MDUgMjAyLjc0NCAzNzcuMTI3IDIxNS41NzNMMzAyLjAxNCAyNTguOTM3QzI5OC44NDggMjYwLjc2NCAyOTYuODk4IDI2NC4xNDQgMjk2Ljg5OCAyNjcuNzk4VjM2OS4zNDZMMjY4LjA2NSAzNTIuNjk5QzI2Ni4wNDMgMzUxLjUzMSAyNjQuNzc2IDM0OS4zNTMgMjY0Ljc3NiAzNDcuMDE3VjI2OS42OTFWMjY5LjY5M1pNMjAzLjM5MSAzMTYuNDU0QzIwOS4yNDQgMjk0LjYwOCAyMjQuODU0IDI3Ny45NzggMjQ0LjI3NiAyNjkuOTk5VjM1Ni43M0MyNDQuMjc2IDM2MC4zODQgMjQ2LjIyNiAzNjMuNzYzIDI0OS4zOTIgMzY1LjU5MUwzMzcuMzM3IDQxNi4zNjVMMzA4LjUwMyA0MzMuMDEzQzMwNi40ODEgNDM0LjE4MSAzMDMuOTYxIDQzNC4xODggMzAxLjkzOSA0MzMuMDJMMjM0Ljk3MSAzOTQuMzU3QzIwOC44NjggMzc4Ljc4OSAxOTUuMTM4IDM0Ny4yNjEgMjAzLjM5MSAzMTYuNDU0Wk0yNDQuNzc1IDQ3MC45QzIyOC43ODEgNDU0LjkwNiAyMjIuMTg2IDQzMy4wNzUgMjI0Ljk4NiA0MTIuMjY0TDMwMC4wOTYgNDU1LjYzQzMwMy4yNjMgNDU3LjQ1NyAzMDcuMTY0IDQ1Ny40NTcgMzEwLjMyOCA0NTUuNjNMMzk4LjI3MyA0MDQuODU2VjQzOC4xNDlDMzk4LjI3MyA0NDAuNDg1IDM5Ny4wMjIgNDQyLjY3MSAzOTQuOTk3IDQ0My44MzlMMzI4LjAyOSA0ODIuNTAyQzMwMS40OTUgNDk3LjMyMiAyNjcuMzI3IDQ5My40NTIgMjQ0Ljc3MiA0NzAuOUgyNDQuNzc1Wk00NTAuODk3IDQ0NS45ODJDNDUwLjQ2NiA0NzYuMzcxIDQzMC4wMjkgNTA0LjAyNyAzOTkuMjIgNTEyLjI4M0MzNzcuMzczIDUxOC4xMzYgMzU1LjE2OCA1MTIuOTMyIDMzOC41NDcgNTAwLjEwMkw0MTMuNjU5IDQ1Ni43MzhDNDE2LjgyNiA0NTQuOTExIDQxOC43NzUgNDUxLjUzMiA0MTguNzc1IDQ0Ny44NzdWMzQ2LjMyOUw0NDcuNjA5IDM2Mi45NzdDNDQ5LjYzMSAzNjQuMTQ1IDQ1MC44OTcgMzY2LjMyMyA0NTAuODk3IDM2OC42NTlWNDQ1Ljk4NVY0NDUuOTgyWk01MTIuMjgyIDM5OS4yMjFDNTA2LjQyOSA0MjEuMDY4IDQ5MC44MTkgNDM3LjY5NyA0NzEuMzk3IDQ0NS42NzZWMzU4Ljk0NkM0NzEuMzk3IDM1NS4yOTIgNDY5LjQ0OCAzNTEuOTEyIDQ2Ni4yODEgMzUwLjA4NUwzNzguMzM2IDI5OS4zMTFMNDA3LjE3IDI4Mi42NjNDNDA5LjE5MiAyODEuNDk1IDQxMS43MTIgMjgxLjQ4NyA0MTMuNzM0IDI4Mi42NTVMNDgwLjcwMiAzMjEuMzE4QzUwNi44MDUgMzM2Ljg4NyA1MjAuNTM2IDM2OC40MTUgNTEyLjI4MiAzOTkuMjIxWiIgZmlsbD0id2hpdGUiLz4KPC9zdmc+Cg==)

[English](README.md) | **简体中文**

TILink 是一款非官方开源 USB 通信转换器，兼容 TI SilverLink（TI-GRAPH LINK USB），用于将配备传统 2.5 mm Link 接口的计算器连接到电脑。

![TILink](assets/preview.jpg)

## 特性

- 使用 [WCH CH552G](https://www.wch.cn/products/CH552.html) 主控，USB 供电，配备一颗状态指示灯。
- 低成本硬件，单板[元器件](hardware/manufacturing/bom.xlsx)成本约 10 元人民币，无需外置 EEPROM、晶振及 USB 转串口芯片。
- Mini-USB 与 2.5 mm TRS 母口，USB VID/PID 为 `0451:E001`。
- 原生 SilverLink USB 协议，兼容 [TI Connect](https://education.ti.com/en/products/computer-software/ti-connect-sw)、[TiLP](https://github.com/debrouxl/tilp_and_gfm) 和 [WebTILP](https://web.tilp.info/) 等软件。
- 开源 C 语言固件，配备指令级模拟回归测试。
- 提供可编辑的[嘉立创 EDA 专业版](https://lceda.cn/page/download)工程、制造文件及可 3D 打印的外壳。

**状态指示灯**

| 指示灯 | 标称时序 | 状态 |
|---|---|---|
| 慢闪 | 亮 200 ms，灭 1800 ms | 等待计算器连接或通信恢复中 |
| 常亮 | — | 通信就绪，近期无数据传输 |
| 快闪 | 亮 125 ms，灭 125 ms | 双向数据传输 |
| 熄灭 | — | USB 尚未配置或处于挂起状态 |

最后一个通信字节成功传输后，传输指示约持续 500 ms。

**WebTILP 实机测试**

| 机型 | 设备识别 | 截图 | 文件传输 | 时钟同步 |
|---|:-:|:-:|:-:|:-:|
| TI-92 Plus | ✓ | ✓ | ✓ | ✓ |
| TI-89 Titanium | ✓ | ✓ | ✓ | ✓ |
| TI-84 Plus | ✓ | ✓ | ✓ | — |
| TI-83 Plus Silver Edition | ✓ | ✓ | ✓ | — |

此外，已使用官方 TI Connect 在 TI-92 Plus 上成功完成完整的系统升级。

## 硬件

克隆仓库前请安装 [Git LFS](https://git-lfs.com/)。已有工作副本可执行 `git lfs pull` 获取图片及外壳模型。

- **PCB：** 44 × 25 × 1.6 mm。
- **设计：** [嘉立创 EDA 专业版工程](hardware/easyeda/TILink/)。
- **原理图：** [PDF](hardware/schematic.pdf)。
- **制造：** [Gerber](hardware/manufacturing/gerber.zip)、[BOM](hardware/manufacturing/bom.xlsx)、[贴片坐标](hardware/manufacturing/placement.xlsx)。
- **外壳：** [STEP 与 STL 文件](hardware/enclosure/)。

### 原理图

[![原理图](assets/schematic.png)](hardware/schematic.pdf)

### PCB 布局

<table>
  <tr>
    <th width="50%">正面</th>
    <th width="50%">背面</th>
  </tr>
  <tr>
    <td><img src="assets/pcb-top.png" alt="PCB 正面布局" width="100%"></td>
    <td><img src="assets/pcb-bottom.png" alt="PCB 背面布局" width="100%"></td>
  </tr>
</table>

### 装配

<img src="assets/exploded.jpg" alt="装配爆炸图" width="420">

上下壳按原尺寸打印。将两颗 M3 方螺母装入下壳，放入 PCB，再用两颗 M3×18 螺钉固定上壳。

## 固件与使用

### 烧录或更新固件

1. 下载[固件](firmware/dist/TILink_CH552G.hex)，安装 [WCHISPTool](https://www.wch.cn/downloads/WCHISPTool_Setup_exe.html)。
2. 拔下 TILink 两端的线缆。按住 BOOT 按键，通过 Mini-USB 数据线将转换器连接至电脑，约两秒后松开 BOOT。CH552 进入 USB ISP 烧录模式（`4348:55E0`）。
3. 打开 WCHISPTool，选择 CH55x 系列、CH552 型号及 USB 下载方式。下载配置脚选 P3.6，勾选使能 RST。保持额外 Flash 清除和代码保护选项关闭。
4. 搜索设备，将 `TILink_CH552G.hex` 载入目标程序文件，点击下载，确认编程和校验均成功。
5. 拔下 USB 数据线，松开 BOOT 按键后重新连接。TILink 启动应用固件，识别为 `TI-GRAPH LINK USB`（`0451:E001`）。

### 正常使用

1. 使用 Mini-USB 数据线将 TILink 连接至电脑，此时保持 BOOT 按键松开。
2. 使用三芯直通 2.5 mm TRS 公对公线连接计算器，然后开启计算器。
3. 打开 TI Connect、TiLP 或 [WebTILP](https://web.tilp.info/)，选择 SilverLink USB 转换器。通信就绪时指示灯常亮，数据传输时闪烁。

### Windows USB 驱动

- **TI Connect：** 安装 TI Connect 随附的原版 SilverLink USB 驱动。
- **TiLP：** 按 TiLP 的安装说明配置 USB 驱动。
- **WebTILP：** 使用 Chrome、Edge 等支持 WebUSB 的浏览器。如需更换驱动，打开 [Zadig](https://zadig.akeo.ie/)，启用 Options → List All Devices，选择 `TI-GRAPH LINK USB`（`0451:E001`）并安装 WinUSB。重新连接 TILink，在浏览器中授予 USB 访问权限。

从 WinUSB 切换回 TI Connect 时，请在设备管理器中恢复 [TI SilverLink USB 驱动](https://education.ti.com/en/customer-support/knowledge-base/ti-83-84-plus-family/troubleshooting-messages-unexpected-results/27430)。仅对正常工作模式下的转换器更换驱动。

## 编译与开发

固件使用 [SDCC 4.2.0](https://sdcc.sourceforge.net/)（#13081）编译。请安装 SDCC、Make、Python 3.11 或 3.12 及 Poetry 2。

```sh
poetry install
poetry run make -C firmware build
cmp firmware/build/TILink_CH552G.hex firmware/dist/TILink_CH552G.hex
poetry run make -C firmware test-existing
```

[构建脚本](firmware/tools/build.py)及测试将构建产物、符号表和测试摘要存放于 `firmware/build/`。[`firmware/dist/`](firmware/dist/) 存放可直接烧录的固件。[测试套件](firmware/tests/)在模拟 CH552、USB 和 TI 双线通信的环境中执行实际编译生成的 8051 机器码。

代码检查：

```sh
poetry run poe lint-check
poetry run poe format-check
poetry run poe type-check
poetry run poe cpp-format-check
poetry run poe cpp-tidy
```

## 许可证及免责声明
[GPL-3.0](LICENSE)

TILink 与德州仪器（Texas Instruments Incorporated）无隶属、赞助或背书关系。所有商标均归各自权利人所有。

本项目主要采用 Vibe Coding 方式开发，并经过人工实物端到端测试。硬件及固件可能未经全面人工审查，仍可能存在兼容性、稳定性或其他问题。使用本项目内容或构建产物，即视为您已知悉并接受相关风险。

随附的 SDCC 启动代码遵循其原有[许可证及链接例外条款](firmware/third_party/sdcc_runtime/)。

## 致谢
- [ti_graph_link](https://github.com/queueRAM/ti_graph_link)：TI 计算器通信协议及硬件参考
- [ESP32-Ti-Link](https://github.com/tesa-klebeband/ESP32-Ti-Link)：TI 通信协议实现
