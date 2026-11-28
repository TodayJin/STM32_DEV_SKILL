# stm32-dev —— STM32 全流程开发技能

> **按探针能力开发**：DayLink / J-Link / ST-Link(V2·V3) / DAPLink(CMSIS-DAP)，确认型号后
> 配置合适的工具与观测通道，覆盖「环境自检 → 编译 → 烧录 → 调试 → 发现问题 → 改代码 →
> 重烧 → 继续验证」的完整闭环，循环直至功能正常才结束。

新项目首次使用先检查并更新本机技能，确认具体调试器；**DayLink** 从
`TodayJin/DAY-LINK` 同步读取最新专属技能，再使用其原生 RTT、故障取证与回归能力。
STM32 时钟/TIM/UART/SPI 等基础配置先用 **STM32CubeMX** 生成，参考匹配系列 ST HAL/LL 标准代码；
第一版代码即有启动/错误日志，发布可用编译开关关闭。

## 这是什么

一个技能包（skill），把 STM32 板上调试的**流程、方法论、27 个命令、125 条实战踩坑，以及一份器件级知识手册**固化下来。
所有内容都来自真实板级调试，不是从手册转抄的。

| 文件 | 内容 |
|---|---|
| `SKILL.md` | 主文件：⓿ 开工前对照检查 + 九步流程 + **调试铁律（14 条：观察/安全默认态/证据分级/崩溃取证）+ 调试思路速查** + 命令用法 |
| `PROBES.md` | **调试器手册**：三种探针的能力矩阵 / 各自最强用法 / 注意事项 / 没有它时怎么替代 |
| `SETUP.md` | **装环境手册**：按调试器看要装什么、怎么验证、本机现状、环境变量 |
| `OBSERVE.md` | 观测手段分层（串口探针帧 / RTT 上行 / RTT 下行 / DWT 打点 / 故障现场转储 / 黑匣子） |
| `EMBEDDED.md` | **器件级知识手册**：寄存器与 CMSIS 纪律 / 中断与 NVIC / FreeRTOS / 低功耗 / 内存与代码体积 / UART·I2C·SPI·CAN / 看门狗与故障处理 / 上车核对清单 |
| `PITFALLS.md` | **125 条实战坑** + 按主题索引 —— 遇到怪现象先搜这里 |
| `PRACTICES.md` | **工程实践手册**（正向）：上电与初始化时序 / 从站与总线协议 / 控制·标定·夹持判定 / 状态灯与现场可观测性 / 台架测试分层 / 上位机与 SDK / 工程流程 / 硬件板级 / 多轴差异 / 可以直接抄的东西 / 已知缺口 |
| `CHANGELOG.md` | 版本演进 |
| `scripts/stm32-dev.py` | 单文件引擎，27 个命令，**仅标准库**（只有 `rtt-send` 需可选的 `pylink-square`，串口观测需 `pyserial`），支持 `--json` |
| `scripts/sync_skill.py` | 新项目首次检查/快进更新技能，或拉取/同步 DayLink 专属技能；仅标准库 + Git |
| `references/project-start.md` | 首次更新、探针确认与新项目起步 |
| `references/cubemx-peripherals.md` | CubeMX `.ioc`/生成代码、ST 标准例程与各外设验收 |
| `references/development-diagnostics.md` | 开发诊断输出、早期错误留存与发布开关 |
| `references/daylink.md` | DayLink 专属技能同步与能力路由 |

`PITFALLS.md` 记「怎么被坑」，`PRACTICES.md` 记「怎么做对」，`EMBEDDED.md` 记「器件本身怎么用才不出事」—— 三份互补。

## 安装

把整个目录放进技能目录：

```bash
# 类 Unix
git clone <repo-url> ~/.dsh/skills/stm32-dev

# Windows
git clone <repo-url> %USERPROFILE%\.dsh\skills\stm32-dev
```

装完先跑一次 `setup`，它会告诉你缺什么（缺的东西加 `--fix` 自动用 pip 补，
系统级工具加 `--install` 才动）：

```bash
python scripts/stm32-dev.py setup
python scripts/stm32-dev.py setup --install      # 缺编译器/openocd 时自动装
```

## 快速上手

```bash
# 0) 本项目首次使用：检查/快进更新技能，更新后重新读取 SKILL.md
python scripts/sync_skill.py self --apply --json

# 1) 先确认用户使用的调试器；自动探测辅助锁定身份/序列号
python scripts/stm32-dev.py probe detect
python scripts/stm32-dev.py probe info stlink     # 三种都有一份说明书

# 2) 记住用哪个，写进工程（之后所有命令自动按它选路）
python scripts/stm32-dev.py probe use stlink

# 3) 先用 CubeMX 配置精确芯片的 .ioc 并实际生成，再对照 ST HAL/LL 例程
# 如需额外 Makefile 骨架，在独立空目录生成后整合；new 不代替 CubeMX 配置
# 第一版代码同时加入启动/初始化/错误日志；开发默认启用

# 4) 开工前体检
python scripts/stm32-dev.py doctor --elf build/xxx.elf

# 5) 第一次烧板子先只看不跑（尤其是板上接了电机/执行器）
python scripts/stm32-dev.py flash --dry-run
python scripts/stm32-dev.py flash            # 默认刷完逐字节校验，校验不过退出码 1

# 6) 观测：串口自报帧不占调试器；要 RTT 就按探针自动选通道
python scripts/stm32-dev.py serial --port COM21 --seconds 5 --check-seq
python scripts/stm32-dev.py rtt --elf build/xxx.elf --check-seq
```

## 27 个命令

```
probe    setup   new      serial   preflight doctor  read    write   break   continue
step     info    attach   start    stop      svd     flash   verify  reset   rtt
rtt-send blackbox init-rtt init-fault cleanup  selftest build-verify
```

> **`preflight`** 是**接手任何已有工程的第一步**：拿这份技能里的结论把现有工程扫一遍 ——
> 烧录脚本有没有 `r`/`g` 之间的 `Sleep`、故障处理器有没有现场记录、看门狗有没有调试冻结、
> 观测通道齐不齐，再列 9 条机械扫不出来的人工对照项。**只读**，有 `[!!]` 退出码即 1，可进 CI。

> **`--dry-run`**（`flash` / `reset`）：只打印将要执行的命令，板子一点都不碰。
> 第一次面对接了执行器的板子、或想确认技能给你选了哪条烧录路时，先跑这个。

## 适用前提

- 已有 **GNU Make / CMake** 工程（没有就用 `new` 生成一个）
- 手上有 **SEGGER J-Link** / **ST-Link(V2·V3)** / **DAPLink(CMSIS-DAP)** 其中一种 + `arm-none-eabi-gdb`
- 不负责 Keil / CubeIDE 工程生成（那属于 `stm32-development-workflow`）

## 版本

**3.37.1**（2026-11-28）—— 更新时保护 ignored 本地文件、隔离并发抓取的引用并复核分支；
DayLink 首次下载失败可重试；修正 HardFault 的现场保全、读取后运行状态和故障地址有效性说明。

**3.37.0**（2026-11-28）—— 新项目首次检查/更新技能；STM32 基础外设采用 CubeMX 与 ST 标准代码；
首版即有开发诊断、发布可关闭；确认探针并从 DayLink 仓库同步读取专属技能，按当前能力使用 RTT/取证/回归。

**3.35.0**（2026-11-12）—— 实测反馈（DayLink 项目）：`read` 读不到符号时给可操作提示并以非零退出；
文档写清 **read 会 halt**（实时链路中途改用 RTT/串口探针帧）；`flash --timing` 打印烧录/校验耗时；
PRACTICES 补"非 halt 读未实现"，EMBEDDED 补双 MCU（主控+ESP 桥）流程，PROBES 补 Windows 常驻服务进程树。

**3.34.0**（2026-11-12）—— 融合「器件级知识」与「调试思路」：
新增 `EMBEDDED.md`（寄存器与 CMSIS 纪律 / 中断与 NVIC / FreeRTOS / 低功耗 / 内存与代码体积 /
UART·I2C·SPI·CAN / 看门狗与故障处理 / 上车核对清单）；`SKILL.md` 调试铁律扩到 14 条
（新增证据分级、只读优先与变更前四要素、崩溃先取证后复位、版本与后端能力、观测边界），
并新增「调试思路速查」表；顺手对齐计数（PITFALLS 实际 125 条，README/脚本里原有 89 条的旧数）。

**3.17.4**（2026-10-11）—— `--check-seq` 按序列来源分组：自报帧与 RTT 探针帧的同名 `seq=` 不再被混成一条（假丢帧）；
OBSERVE.md 新增「自报帧的推荐格式」（序号/时间戳/结论码 + 让路·闭嘴·节奏三条安全规则 + 同一行镜像进 RTT 的验法）。
**3.17.3**（2026-10-11）—— **ST-Link 真机全链路跑通**（ST-Link/V2 实机）：认出世代并按代给时钟，
`flash` / `verify` / `reset` / `rtt` / `rtt-send` 在官方 CLI 与 OpenOCD 两条路上全部真机验过；
官方 CLI 用不了时自动改走 OpenOCD 并记住这只探针；新增 `--via auto|cli|openocd` 与 `--freq`。
**3.17.0**（2026-10-11）—— **调试器通用化**：J-Link / ST-Link(V3) / DAPLink 插哪个用哪个。
新增 `probe`（认探针 + 能力矩阵 + 注意事项）、`setup`（按探针体检，`--fix` 用 pip 补、
`--install` 装系统工具，并主动列出这个探针还能干什么）、`new`（空目录一键出可编译 Makefile 工程）、
`serial`（串口自报帧，不占调试器）；烧录/复位按探针自动选路（J-Link 走 Commander、
ST-Link 走 `STM32_Programmer_CLI -w -v -rst`、DAPLink 走 OpenOCD `program … verify reset`），
新增 `--dry-run`；RTT 也通用了（ST-Link/DAPLink 走 OpenOCD `rtt setup/start` + `rtt server`，
抓空会自动改用 RAM 搜索）；新增 `PROBES.md`、`SETUP.md`。命令数 23 → 27。

**3.16.0**（2026-10-06）—— 新增 **`preflight` 命令 + ⓿ 开工前对照检查**：把这个技能本身变成
**开工第一步的检查清单**。机械项自动判（烧录脚本 `r`/`g` 之间缺 `Sleep`、故障处理器只有 `while(1)`、
看门狗没 `__HAL_DBGMCU_FREEZE_*`、观测通道缺失），机械扫不出来的列 9 条人工项。
**只读**，有 `[!!]` 退出码即 1（可进 CI）。命令数 22 → 23，坑数仍 89。

**3.15.0**（2026-10-05）—— 新增坑 #80–#89（三条**把假象当根因**的静默故障：J-Link 脚本
`r`+`g` 后立刻 `exit` 把核留 halt → 「烧完板子像死了」；请求队列「发出即出队」→ 写指令静默丢失；
块读丢掉实际字节数 → 读未初始化栈、垃圾被固化进 flash）。坑数 79 → 89。

更早的版本见 `CHANGELOG.md`。

## 内容来源

- **坑 #1–#54**：H7 系列板级调试实战（原作者 EricSun）。
- **坑 #55–#89 + `PRACTICES.md`**：2026-09 ~ 10 一块 **STM32G431 多轴舵机控制板**的实测
  （飞特 FT_S 总线舵机 + 因时电缸 + 双 RS-485，上位机 Modbus RTU 从站），以及从单指夹爪
  转接板项目交接文档中去重后合并进来的工程经验。
- **`EMBEDDED.md`**：融合公开的 MIT 许可嵌入式技能参考（RTOS / 裸机 / 功耗 / 通信 / 内存五份）
  与一套 MCP 调试工具的调试方法，按 STM32 手册与本技能的实战结论校正（如 IWDG 预分频按手册取值、
  RTC 长期计时用 LSE 而不是未校准 LSI）。

> 正文里的数字均为**实测值**；未独立核实处已在原文标注。

## 许可

内部工程资料，作者 EricSun。
