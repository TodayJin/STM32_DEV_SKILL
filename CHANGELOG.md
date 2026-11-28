# Changelog — stm32-dev 技能

## 3.37.1 (2026-11-28) — 首次更新保护与故障现场说明复核

- 自动快进不覆盖被 Git 忽略的本地文件；抓取使用本次独立 ref，避免其他 fetch 改写 `FETCH_HEAD` 影响目标提交。
  更新前后复核分支/提交，状态发生并发变化时不报告“已确认最新”。
- DayLink 首次克隆与稀疏检出在独立暂存目录完成后才移入缓存，下载中断不会留下无法直接重试的半成品入口。
- 澄清 HardFault 先复用已有会话保留现场，默认 `read/info` 会恢复运行，不能读取后无条件复位；
  故障地址按 BFARVALID/MMARVALID 解读，区分 handler 当前 PC/LR 与异常帧 PC/LR。
- 新增 ignored 文件冲突、并发 fetch/分支切换及初次下载失败重试的回归测试。

## 3.37.0 (2026-11-28) — CubeMX 基线、首次技能更新、开发诊断与 DayLink 接入

- STM32 时钟、TIM、UART/USART、SPI、I2C、DMA/NVIC 等基础配置先用 CubeMX 建立/校验 `.ioc` 并实际生成，
  对照匹配系列/版本 ST HAL/LL 标准代码；`new` 明确为可选构建骨架，保留现有工程和再生成用户区。
- 新项目第一次调用技能时检查官方仓库默认分支，干净且可快进才自动更新，更新后重新读技能。
  新增标准库辅助脚本 `scripts/sync_skill.py`；本地改动/分叉、非 Git 安装、网络/认证失败明确报告，
  不强制覆盖，不把更新混进现场取证或每次调试命令。
- 从第一版代码输出启动阶段、初始化结果、运行状态与错误位置/错误码，早期通道未就绪时留 RAM 证据；
  有界非阻塞输出，开发开启，发布可关闭详细日志且保留业务错误处理。修正 RTT 缓冲满时行为的过度保证。
- 新项目确认探针型号与 DayLink USB/WiFi 方式；DayLink 同步读取 `TodayJin/DAY-LINK` 的最新专属技能，
  按实际版本使用原生 RTT、双向交互、snapshot、wait/check 等；区分 DayLink 与通用 DAPLink，
  不伪造未实现的 `--probe daylink`，不把 J-Link 当作 RTT 唯一选择。
- 新增四份按需参考并接入 SKILL/README/SETUP/PROBES/OBSERVE；本次同步版本元数据至 3.37.0。

## 3.36.0 (2026-11-17) — `new` 找不到 Cube 包的两处误报 + H723 内存默认值

- **`_cube_roots()` 补 `%USERPROFILE%` 与 `C:/Users/*/STM32Cube/Repository` 通配**：本机实测
  `HOME` 和 `USERPROFILE` 都被改到 `D:\CadenceSPB_Data`，而 CubeMX 实际装在
  `C:\Users\EDY\STM32Cube\Repository`，旧实现只查 `~/STM32Cube/Repository`，`new` 直接报
  "没找到本地 STM32Cube 固件包"（环境没问题，是查找路径漏了）。错误信息现在打印"已查目录"。
- **H72x/H73x 自动内存默认值**：Cube 包没有这两系列的官方 gcc linker 脚本，旧实现要求手动
  `--flash/--ram`。现在按订货号第 11 位（E=512K / G=1024K / I=2048K）取 Flash、RAM 默认
  **128K（DTCM，0x20000000 起）**，并在提示里注明"仅供参考，请对照手册"；错误提示也补了
  H723VGT6 / H743VIT6 两个例子。

## 3.35.0 (2026-11-12) — 实测反馈（DayLink 项目）：read 报错可读性 + halt 语义写清 + flash --timing + 双 MCU/常驻服务经验

- **`read` 不再"读不到也算成功"**：一个值都没读到时识别 `No symbol`（release/strip 构建）并给出三条路
  （换带 `-g` 的 ELF / 先用 `nm` 核对 / 按地址读），返回码 1；`read --help` 与 SKILL §④ 明确
  **read 会 halt 目标**（GDB attach 语义），实时链路会话中途改用 `serial`/`rtt`/`blackbox`。
- **`flash --timing`**：打印烧录/校验/总耗时（J-Link 能分出 verify；ST-Link/DAPLink 的 program+verify
  在同一次调用里，只报总时间）。
- `PRACTICES.md` §11 已知缺口补"非 halt 读未实现"；`EMBEDDED.md` §6.7 补双 MCU（主控+ESP 桥）的
  IDF_TOOLS_PATH / stubstream / merge_bin 经验；`PROBES.md` §7 补 Windows Job 对象会连坐杀常驻子进程
  （需 WMI 启动）与"用完 stop"。

## 3.34.0 (2026-11-12) — 融合器件级嵌入式知识（EMBEDDED.md）+ 调试思路（证据优先）

- 新增 `EMBEDDED.md`：器件级知识手册，8 节 —— 寄存器与 CMSIS 纪律（volatile/屏障/cache/DTCM/flashword）、
  中断与 NVIC（优先级模型、FreeRTOS `configMAX_SYSCALL_INTERRUPT_PRIORITY`、ISR 写法）、FreeRTOS 用法清单
  （栈单位是字、水位、同步原语选择、heap/静态创建、HAL 时基冲突）、低功耗（Sleep/Stop/Standby、唤醒后重配时钟、
  GPIO 漏电、电流/电池寿命估算）、内存与代码体积（段布局、栈涂色、`-Os`/gc-sections/map、Flash 扇区与参数存储）、
  通信协议（UART/I2C/SPI/CAN 的配置要点与错误恢复）、可靠性（IWDG/WWDG、复位原因、HardFault 现场、断言/自检）、
  上车核对清单。内容源自公开 MIT 许可的嵌入式技能参考 + 一套 MCP 调试工具的调试方法，并按 STM32 手册与本技能
  实战结论校正（明确不照抄 LSI 计时、整写 GPIO 寄存器等错误做法）。
- `SKILL.md` 调试铁律 9 条 → 14 条：新增 §10 证据分级（四档来源、不臆造地址、工具读不到≠硬件没有）、
  §11 只读优先 + 变更前四要素 + 不拿命令文本当成功、§12 崩溃先取证后复位的固定顺序、§13 版本/后端能力差异、
  §14 观测与结论边界；并新增「调试思路速查」现象→第一步对照表。
- 目录/附录表/结构树加入 `EMBEDDED.md` 与调试思路入口；`② 编译` 指向内存与体积章节。
- 计数对齐：PITFALLS 实际 **125** 条（此前 SKILL 写 124、README/脚本写 89、索引表写 119），
  补上 #120–#125 的索引行（ESP32 烧录 / FreeRTOS 栈）。

## 3.33.0 (2026-11-08) — ESP32-C6 UART/ROM/stub 下载经验

- #120 USART RX 必须 MUX + 中断环。
- #121 ESP32-C6 下载模式 IO9=0/GPIO8=1。
- #122 FLASH_BEGIN 前必须 SPI_ATTACH。
- #123 ROM 连续写约 1.25MB 后失效，必须 stub。
- #124 stub MEM_BEGIN/DATA/END 与 OHAI 顺序。
- #125 app task 2KB 栈，大缓冲放全局。

## 3.32.0 (2026-11-07) — SWD 调试口自锁 / DAP 时钟 / USB VBUS 冲突经验

- **#114**：J-Link 脚本整写 `GPIOA_CFGR=0` 会同时清掉 PA13/PA14 的 SWD 复用位，调试口当场失联；必须 read-modify-write，恢复走 BOOT0。
- **#115**：诊断/测试固件把 PA13/PA14 配成普通 GPIO 也会锁 SWD；测试代码只能操作目标脚。
- **#116**：示波器上的 10 Hz “SWCLK” 可能来自线级诊断的输入上/下拉，不是 SWD 时钟；测波形前去掉诊断。
- **#117**：DAPLink `fast_clock=1` 时 `DELAY_SLOW_CYCLES`/clock_delay 不生效，必须 `fast_clock=0` + 关中断。
- **#118**：USB 总线供电设备 PB13 做 LED 时，显式 `USB_VBUS_IGNORE`，不要再配 VBUS。
- **#119**：STM32H7 的 DPIDR `0x6BA02477` 是正常值，不要误判成 AT32。


## 3.31.0 (2026-11-02) —— new 支持 AT32F402/405（Artery 固件库）

- `new --device AT32F405CCT7` 走 Artery 分支：自动查找 AT32F402_405 固件库（`--at32-lib` / 环境变量 `AT32_FW_PATH` / 常见路径），把 CMSIS 头、设备头（`at32f402_405.h/def.h/conf.h`）、启动文件、system 源、`drivers/inc`、`drivers/src` 复制进工程的 `external/`。
- Makefile 增加 `external/drivers/src/*.c` 编译（对象进 `build/ext_drivers/`），AT32 用精确型号宏（如 `-DAT32F405CCT7`）；AT32F405 默认 256K Flash / 96K RAM（从官方 ldscripts 抄）。
- 修 `$(SUBDIRS)` 的父目录依赖：首次并行 make 时 `build/app` 可能先于 `build` 创建导致 `mkdir` 失败。
- 实测：AT32F405CCT7 生成 + `make` + `make clean && make` 通过（text≈1KB）；STM32G431CBT6 生成 + `make` 回归通过。

## 3.30.0 (2026-11-02) —— new 改为分层工程骨架：src/external/config/tools/build + UTF-8

- `new` 生成的工程改为固定分层：`src/`（main.c + app/、bsp/、drivers/、middleware/）、`external/`（CMSIS 头、启动文件、system 源**复制进工程**，不再依赖本机 Cube 路径）、`config/linker.ld`、`tools/`、`build/`。
- Makefile 自动收集 `src/*.c` + `src/*/*.c`，编译/链接参数全部用 `external/`、`config/` 相对路径，工程可整体拷走。
- 新增 `app/`、`bsp/` 最小占位骨架（含 g_tick/g_magic 探针），`drivers/`、`middleware/` 留空目录；README 说明分层。
- 生成文件统一 **UTF-8** 写出（之前是 Windows 默认 GBK，跨平台/编辑器会乱码）。

## 3.29.0 (2026-10-23) —— 外设驱动必须先查手册（位定义/满量程）+ verify 误报三处修复

- **#112** 外设写命令必须逐位对照数据手册：MCP4728 数据字节错位一个半字节，把 `AVREF/PD1/PD0/GAIN` 写进数据位（写 4095 时芯片进掉电模式）。**读回正确 ≠ 输出正确**（读回的是 input register）。
- **#113** 满量程/增益必须由原理图反馈网络反算：PDH-1 的 ADJ 按 `Vout=41.75−17.86×Vdac` 设计，DAC 满量程只需 2.048 V（GAIN=0）；改成 ×2 后高码值目标为负、低压段失控。
- SKILL.md 新增 **0.1 写外设驱动前必须先查手册（硬规则）**，preflight 人工清单加两条。
- 修复 `_elf_load_info`：把 `FileSiz=0` 的 NOLOAD 段（AXI SRAM @0x24000000）也算进镜像范围，导致 verify 去读 448 MB、报"长度不一致"。
- 修复 verify 的两条假报警：① 目标运行中 J-Link 可能 `Could not read memory` → 读回前 `h`（halt）、读完 `g`；② objcopy 空隙填充 0x00 vs Flash 擦除态 0xFF 不再算差异。
- 修复 `new/setup` 生成的 `tools/stm32-dev-run.cmd`：注释必须是纯 ASCII，中文注释在 GBK 代码页的 cmd.exe 下会被拆行/误执行（实测 `'...' is not recognized`）。

## 3.28.2 (2026-10-23) —— LVGL 拖动/遮罩/刷新实测经验（references 更新，补登）

- `references/lvgl-on-mcu.md`：遮罩命中不看透明度 → 拖动期间 `remove_flag(CLICKABLE)` + `PRESS_LOCK`；点击抑制用时间窗不用粘滞布尔；每 100 ms 的状态不变量只允许"往关的方向"自愈；遮罩透明度不要逐帧写（`set_style_*` 每次 refresh+invalidate 整屏）→ 固定值或 2~3 档；帧率别用 flush 次数（分带会重复计数）。
- `references/small-peripheral-recipes.md`：补充小外设配方。

## 3.27.0 (2026-10-23) —— 三份独立审计后补充：LVGL 命中/按压语义、HAL I2C 死锁、GT911 状态字

- **#109** 透明浮层照样吃点击；拖动中显示浮层会触发 PRESS_LOST → 用 PRESS_LOCK + 拖动期间取消 CLICKABLE；点击抑制用时间窗不要用粘滞标志。
- **#110** HAL I2C 数据阶段超时留 BUSY_RX+LOCKED，之后永久 HAL_BUSY；一次失败就 DeInit/Init，读前做 BUSY+线态门禁，恢复移出输入回调。
- **#111** GT911：bit7=0 是"无新数据"不是松手；锁死判据用"bit7=1 且点数=0"连续多帧；配置校验和 0x80FF 必须正确。

## 3.26.4 (2026-10-22) —— 触摸输入三层次排障 / wait_release 陷阱 / 调试开关自清

- **#106** "点几下就不灵"的分层判据：驱动（0x814E 清不掉 → 强制松手+复位）、I2C（HAL 卡在 I2C_IsErrorOccurred → 5ms 超时 + 9 脉冲总线恢复）、输入层（连续按下 >4s → `lv_indev_reset`）。
- **#107** `lv_indev_wait_release()` 在 CLICKED 里调用会永久锁死输入（不报错、界面还在刷）。
- **#108** 调试用合成输入开关必须默认 0 且能自清，否则会被误判成硬件故障。

## 3.26.3 (2026-10-22) —— 初始化藏在测试路径里（关板测 = 关硬件）

- **#105** `i2c_bus_init()` 原先只在 boardtest 里调用，关掉 `BOARDTEST_ON_BOOT` 后触摸与 INA238 全部静默失效（`I2C4->CR1 == 0`）。规则：初始化必须放在产品路径，测试代码只能用硬件不能建硬件；判定先读外设 CR1/CR2 是否为 0。

## 3.26.2 (2026-10-22) —— LVGL v9 上 SPI 屏：五条吃帧率的坑 + TE 悬空必撕裂

- **#103** 零拷贝渲染（`LV_COLOR_FORMAT_RGB565_SWAPPED`，别在 flush_cb 里就地改 LVGL 缓冲）、单次 DMA 长度必须覆盖整块（自己加的 32KB 上限会把 60 行缓冲截断成错位）、逐行 DMA 等待会让主循环阻塞 160ms、文字溢出容器导致每帧重排（单个 label 吃掉 52 次 flush/秒）、开机把全部界面建完再跑阻塞板测会导致动画冻结。
- **#104** 面板 TE 悬空时动画撕裂无法根除：要写明硬件代价，想根治必须把 TE 接进 MCU 做垂直同步。

## 3.17.7 (2026-10-21) —— 两条方法层的坑：外设 bring-up 顺序、RTT「看着断了」的判定

- **#93 外设 bring-up 的验证顺序**：扫总线 → 读固定 ID → 读数据并和物理量对照 → 最后才写，且先写最安全的值。ID 不通就不要写；数据不对先查量纲/配置，而不是先怀疑硬件。
- **#94 RTT 输出看着断了先看心跳帧**：心跳还在推进 = 没卡死，是抓包窗口/缓冲区问题（加长 `--seconds`、复位后立刻抓、加大 `BUFFER_SIZE_UP`）；心跳也停才是真卡死（#28/#32）。配合 `.noinit` 阶段号定位停在哪一段。

## 3.17.6 (2026-10-21) —— `new` 的 RUN 改成可覆盖模板（去掉机器绑定）

- 3.17.5 把解释器与技能路径直接拼进 `RUN`，换机器/换解释器就得改 Makefile。现在拆成三行可覆盖变量：
  ```
  PYTHON   ?= python
  STM32DEV ?= <技能脚本路径>
  RUN      := "$(PYTHON)" "$(STM32DEV)"
  ```
  `make flash PYTHON=py STM32DEV=...` 即可覆盖；模板本身不再绑定某一台机器、某一个解释器或技能安装位置。
- 实测：`new` 生成后 `make -n flash` 输出 `"python" ".../stm32-dev.py" flash --elf build/<t>.elf`；用命令行覆盖 `STM32DEV` 后同样生效。
- 说明：3.17.5 里混进 CHANGELOG 的项目名与器件型号已删除，条目只保留通用结论。

## 3.17.5 (2026-10-21) —— Windows 上 `make flash` 跑不通 + 两条「静默失效」坑

**修：脚手架生成的 `make flash` 在 Windows 上不可用（通用修复）**
- 现场：`make flash` 报 `'tools' 不是内部或外部命令`。根因：Makefile 把 `tools/stm32-dev-run.cmd` 当命令直跑 —— make 在 Windows 上多走 `cmd.exe`（不认命令里的正斜杠），换成 git-bash 的 `sh` 又不认 `.cmd`；两个 shell 无法共用一种包装器写法。
- 现在模板里改成可覆盖的三行，换机器/换解释器/技能搬家都不用改模板：
  ```
  PYTHON   ?= python
  STM32DEV ?= <技能脚本绝对路径>
  RUN      := "$(PYTHON)" "$(STM32DEV)"
  ```
  覆盖方式：`make flash PYTHON=py STM32DEV=/path/to/stm32-dev.py`。

**PITFALLS 新增 3 条（90~92，均为通用项）**
- **#90** `make flash` 报「'tools' 不是内部或外部命令」→ 别在包装器上折腾，改成直调脚本（模板已改）。
- **#91** `SEGGER_RTT_printf` **不支持 `%f`**：浮点列整列消失、其后的 `%s` 变成 `(NULL)`、整行参数表错位且不报错。做法：先把浮点量化成整数再打，表头写清单位。
- **#92** HAL 结构体成员随 Cube 包版本变（如某版本的 `I2C_InitTypeDef` 没有 `AnalogFilter/DigitalFilter`）→ 先打开当前包的 `stm32h7xx_hal_i2c.h` 看真实成员再写初始化，别照抄别的系列或网上例程。

## 3.17.4 (2026-10-11) —— `--check-seq` 不再把两条同名序列混成一条（自报帧实战）

**修：同名序号列被混成一条 → 假丢帧**
- 现场：同一块板子同时有 485 自报帧（`[IA] HB seq=13 …`）与 RTT 探针帧（`RTT seq=410 …`），两份都带 `seq=`。
  原来按字段名汇总成一条序列，于是报「稳态最大跳变 704, 超步长 3 次 -> 有丢帧」——而两条各自都严丝合缝。
- 现在按「`=` 前面那一小段前缀」分组（`[IA] HB` / `RTT` / `[IA] CHK` …），组内独立判丢帧；
  同一字段名有多组时额外打一行「同名序列还有: CHK seq (16 个), HB seq (16 个) —— 已分开统计, 没混在一起」。
- 真实日志复验：`('seq', 344, 1, 0, 69, 1, '同名序列还有: CHK seq (16 个), HB seq (16 个) …')` —— 主序列零丢帧，另两条列出来。
- 自检新增 2 条（混合样本必须判无丢帧、必须提示同名序列）：**PASS=93 FAIL=0**。

**OBSERVE.md 新增「1.1 自报帧的推荐格式」**
- 四件套（标记/序号/时间戳/结论码）+ 字段语义（`seq` 只在真发出去后 +1；`code`+`first` 把"先查哪儿"写进帧里；`drop` ≠ 跳号）。
- 三条安全规则：让路（总线安静 ≥300ms）/ 闭嘴（收到任何合法业务帧就本次上电永久停止）/ 节奏（先一轮全检，再心跳 + 周期全检）。
- 两个省事做法：别用 printf 拼固定格式行（省 ~1.5KB flash + 避免格式串运行期才炸）；**同一行镜像进 RTT** ⇒ 不接串口适配器也能验自报通道。
- 镜像只当开发期旁路：RTT 环缓冲 1KB，实测读侧停顿过 5 秒，那段的镜像行被覆盖丢弃。

## 3.17.3 (2026-10-11) —— ST-Link 真机全链路跑通（V2 实机）+ 按世代显示

**真机验证（ST-Link/V2 独立型 S/N 37FF71064E5734368D591143 FW V2J46S7 + STM32G431CBT6，interface-adapter 工程）**
- `probe detect` / `probe info stlink` / `doctor` 都按世代显示：认出 V2，并给出「按这代最优: SWD 1800 kHz(OpenOCD) / 4000 kHz(官方 CLI)」。
- `flash` 自动通道（官方 CLI）→ `Download verified successfully` + `MCU Reset`；`flash --via openocd` → `Programming Finished` / `Verified OK` / `Resetting Target`。两条路都真烧进去了。
- `verify` 两条读回都通：CLI `-u 0x08000000 0xAA1C` → VERIFY OK；OpenOCD `dump_image` → `dumped 43548 bytes in 0.403806s (105.316 KiB/s)` → VERIFY OK（读回文件是 `%TEMP%\stm32-dev-verify-read.bin`）。
- `reset` 两条都通（CLI `-rst`；OpenOCD `init → reset run → shutdown`）。
- `rtt --seconds 8 --check-seq` 走 OpenOCD `rtt server` 抓到 RTT 行（seq/tick 递增，判定无丢帧）；`rtt-send "x" --expect pong --repeat 20` = **20/20 命中**，单次往返 **108~110 ms**（J-Link 上同一动作 3~10 ms —— OpenOCD 是轮询读 RAM，慢 1~2 个数量级，这条现在有真机数字）。
- `new` 生成空工程 → `make` 通过 → 烧进板子 → `verify` 与 `newstlink.elf` 逐字节一致 → 再把产品固件 `build/interface-adapter.elf` 烧回并校验一致。测试产物目录已删干净。

**通道自动切换（真机端到端验过）**
- 官方 CLI 用不了时（克隆件 / 被别的程序占着 / CLI 没装）自动改走 OpenOCD，并**记住**这只探针以后直接走 OpenOCD（写进工程配置 `stlink_channel`；想换回去 `flash --via cli`）。
- 验证方式：把 `STM32_PROGRAMMER_CLI` 指向一个只打印 `ST-LINK error (DEV_CONNECT_ERR)` 的假脚本 → 技能判定这探针官方 CLI 不可用 → 打印「已记住…」→ 真的用 OpenOCD 把板子烧成 → 再跑一次不带 `--via` 完全没碰假 CLI。
- 跑官方 CLI 之前先把残留的 OpenOCD 收掉（两者不能同时占同一只 ST-Link）；CLI 一旦报 `DEV_CONNECT_ERR`，`-l` 会退化成假串号（实测 `5&1C422B18&0&7`）—— 所以探测到的串号现在要做合法性校验。

**修：8 个真机暴露的问题**
1. `rtt` 读抓包文件用平台默认编码 → 中文日志尾部乱码（实测 `[can] Bus-Off 鎭㈠��`）；改成 UTF-8 + `errors="replace"`。
2. 工程配置带 BOM（记事本 / PowerShell 存过的）时 `json.load` 抛异常 → **整份配置被静默忽略**（探针被退回自动探测）；改用 `utf-8-sig` 读。
3. 回退到 OpenOCD 时写配置**整份覆盖**，把 `probe` / `stlink_freq` 冲掉；新增 `merge_config()`（只补写不覆盖），`setup --fix` 写探针那处也改用它。
4. 官方 CLI 认不出探针时 `probe_for_work()` 落到老 J-Link 路径，报误导性的「检查 J-Link 连接/供电」；现在用 OpenOCD 兜底认探针。
5. 一个探针都没认出来时给一次性提示（怎么看 `probe detect` / 怎么 `probe use` 指定）。
6. OpenOCD 探出的探针行带着日志前缀（`Info : STLINK V2J46S7 …`），已截断。
7. 世代能力表用了中文键名 → 能力表不是「覆盖这一行」而是「多出三行」；键名统一成 `swd_clock` / `vcp` / `swo`。
8. `--via` 的默认值 `auto` 被当成「用户明确指定」→ 环境变量与工程配置全被挡住；现在 `auto` = 没指定，优先级 `--via` > `STM32_DEV_STLINK_CHANNEL` > 工程配置 > auto。

**自检**：新增 14 条断言（世代识别映射 / 按世代时钟 / 能力覆盖 / CLI 失败串识别 / 通道三级优先级 / `stlink_freq` 优先级 / BOM 配置 / 配置合并不冲掉原键），技能目录 `selftest` = **91 条全 PASS**。
## 3.17.2 (2026-10-11) —— 真机全链路跑通 + preflight 故障处理器判定分级

**真机验证（J-Link PLUS + STM32G431CBT6，interface-adapter 工程）**
- 一条链全绿：`flash`（O.K. + 刷后逐字节校验一致）→ `verify`（独立再校一次 OK）→ `read`（变量在涨 = 板子在跑）→ `rtt`（79 行，`--check-seq` 无丢帧）→ `blackbox`（magic 校验通过，能解码）→ `rtt-send "x" --expect pong --repeat 20`（20/20 命中，往返 3~10 ms）。
- 这是 `rtt-send` 第一次真机验证（J-Link 那条 pylink 直连 DLL 的路）。顺带证伪了一个老误区：只要板子跑的就是手上这份 ELF，RTT 用 ELF 符号地址一把就中；地址对不上时才会走 RAM 搜索兜底。

**修：preflight 的故障处理器检查会误报**
- 现象（本工程真机踩到）：`#if DEBUG_RTT` 里的裸函数 `b hardfault_entry` 与 `#else` 的 `while(1)` 被判成「只有死循环」，`hardfault_entry()` 里的 `fault_report()` 也不认 —— 一个现场记录做得很足的工程被报成 5 条必须处理。
- 现在按四级判定，同一文件的同名多份定义（`#if/#else` 两版）取最好的一份：**自己记了 > 委派给记录函数 > 该异常没在 SHCSR 里使能（会升级成 HardFault）> 真报警**。只有「真报警」计入必须处理，其余用 `[--]` 提醒并写清原因。
- 烧录脚本那段多给一条建议：别手写 `.jlink`，直接用本技能的 `flash`（按探针自动选路 + 刷后逐字节校验）。
- 新增 3 条断言（技能目录 77 条 / 带 ELF 的工程目录 80 条）。

**3.17.1（同一批）**：文档修正 —— `rtt-send` 要发的文本是**位置参数**（`rtt-send "x" --expect pong`），SKILL.md / PROBES.md 原来写成 `--data` 是错的。
## 3.17.0 (2026-10-11) —— 调试器通用化：J-Link / ST-Link(V3) / DAPLink 插哪个用哪个

**动机**：用户要求「技能最好能通用……要发挥不同调试器最好的能力……配好之后不需要人操控全自动来」。
原技能把 SEGGER J-Link 焊死在每一层（环境变量、GDB server 选型、烧录脚本、RTT 抓包、cleanup 进程名单）。

**新增命令（23 → 27 个）**
- `probe list|detect|use|info|show`：三种调试器的能力矩阵与用法；自动探测插着哪个（J-Link `ShowEmuList` / `STM32_Programmer_CLI -l` / pyOCD + Windows PnP 兜底）；`probe use <id>` 把选择写进工程 `.stm32-dev.json`。
- `setup [--fix]`：按当前调试器一键体检（工具链 / 芯片资料 / 工程状态），缺的告诉你怎么装，能自动补的直接补。
- `serial`：串口观测（头号观测手段，**不占调试器**）—— `--list` 智能挑口（ST-Link 虚拟串口优先，蓝牙/主板扣分）、`--grep`、`--check-seq` 判丢帧、`--save`、`--json`。
- `new`：空项目脚手架 —— 给目录 + 芯片，自动从 Cube 固件包抄 CMSIS 头、官方启动文件与内存参数，生成 Makefile + 链接脚本（含 `.noinit`）+ main.c 骨架 + `.stm32-dev.json`，可直接 `make`。

**后端抽象**
- ST-Link：烧录/复位/校验走 STM32_Programmer_CLI（`-w -v -rst`，读回校验 `-u` 逐字节比对），GDB 服务走 OpenOCD。
- DAPLink：烧录/复位走 OpenOCD `program ... verify reset exit`，GDB 服务同 OpenOCD。
- J-Link：原有路径全部保留（Commander 烧录 + 刷后逐字节校验 + `monitor go`）。
- 解析优先级：`--probe` > 环境变量 `STM32_DEV_PROBE` > 工程 `.stm32-dev.json` > 自动探测。

**RTT 也通用了（真机验证后追加）**
- `rtt` 按调试器自动选通道：J-Link 仍走 `JLinkRTTLogger`；ST-Link / DAPLink 走 OpenOCD 的 `rtt setup` + `rtt start` + `rtt server start <port> <ch>`（本地 TCP，默认 9090，`--rtt-port` 可改），抓完按 PID + 新增进程双重清理（`cmd /c openocd.CMD` 会留下孤儿进程，只杀包装件等于没杀）。
- **地址自愈**：ELF 符号地址抓空 → 自动改用 RAM 搜索（`0x20000000 0x20000`）再抓一次（文件名带 `-rescan`）。真机上正是这条救的场：板子跑的是旧固件（坑#9），符号地址无效，自动重抓成功抓到 94 行/8s。
- 修中文 Windows 下的崩溃：subprocess 输出按 GBK 解码遇到非 GBK 字节会 `UnicodeDecodeError`，解码线程死后 `stdout=None` 再抛 `TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'` → 17 处 `text=True` 全补 `encoding="utf-8", errors="replace"`，4 处 `stdout/stderr` 相参加固。
- `svd` 认 SVD 的扁平寄存器名：`svd RCC.CFGR` 自动回退到 `RCC.RCC_CFGR`（ST 的 SVD 都是这种命名，以前必须写全名否则报错）。

**文档**
- 新增 `PROBES.md`（能力总览 / 最强用法 / 注意事项 / 换探针时每条命令走哪条路 / 报错速查）与 `SETUP.md`（按调试器看要装什么、装法与验证、环境变量、装完自检）。
- SKILL.md：去掉「不用 openocd」的单探针前提；新增「第 0 步：选调试器与建工程」；③ 烧录章改成按调试器自动选路；④ 增「串口观测」一节；环境变量表、命令表、附录表同步。
- **工具链自动配置（`setup --fix` / `setup --install`）**：`--fix` 自动把探测到的探针写进工程配置、缺 `pyserial` / `pyocd` 时用 `pip` 装上；`--install`（隐含 `--fix`）对缺的编译器 / openocd 直接跑系统包管理器。安装命令全部换成**实测存在**的包 ID：`xpack-dev-tools.openocd-xpack`、`Arm.GnuArmEmbeddedToolchain`、`Ninja-build.Ninja`；**CubeCLT 在 winget 里没有包**（实测搜不到），SETUP.md 已改成「去 ST 官网下安装器」。
- **`setup` 新增「主动建议」段**：按当前调试器列出还没用上的能力和现成命令（ST-Link → 选项字节 / 救砖 / `-hf` / 虚拟串口；J-Link → RTT 双向 + 下行回灌；DAPLink → pyOCD / SWO 端点），另外永远给三条探针无关的（串口自报帧 / 黑匣子 / DWT）。配套在 SKILL.md 第 0 步立了行为规矩：**新工程开工前先问一句「就用这台吗」**，只有用户明确说没有某条件（如板子没引出 SWO）才降级。
- 顺手修掉 SKILL.md 里 4 处写成字面量 `@@F@@` 的代码围栏（第 0 步与串口观测两处），以及 `@@F@@` 残留导致的代码块不闭合。
- **`read` / `write` 支持裸地址**（新增 `--size 1/2/4/8`）：以前读内存要自己写 gdb 解引用表达式，现在 `read 0xE000ED00` 直接读。真机验证：CPUID=`0x410FC271`、DWT_CTRL=`0x40000001`、`--size 1` 读到 `0x41 'A'`。这一条把「没有 SVD 的东西」（DWT / ITM / SCB / TPIU）和 Cortex-M 内核寄存器变成可读可写，也是 SWO 那条路的先决条件。写裸地址只做了命令构造层面的断言（怕动板子没真写）。
- **修掉一个换探针才会暴露的 bug**：`continue` 原来写死发 `monitor go`，OpenOCD（ST-Link/DAPLink）没有这条命令 —— 现在按探针发 `go` 或 `resume`（新函数 `_resume_cmd()`）。
- **`rtt-send`（RTT 下行/回灌）也通用了**：原来只有 J-Link（还要 pylink-square），现在 ST-Link / DAPLink 走 OpenOCD 的 `rtt server` —— 它是**双向**的（源码 `src/server/rtt_server.c`：目标上行→socket，socket 写→`rtt_write_channel` 进目标下行缓冲）。离线验证：真起一个 openocd RTT server，连上、发送、收场无残留；`--expect` 没回包时正确返回 1。
- **`init-rtt` 不再依赖 J-Link 安装目录**：安装包里没有 RTT 源码时自动从 SEGGER 官方仓库（BSD）取 6 个文件（`RTT/SEGGER_RTT.c/.h/_printf.c/_ASM_ARMv7M.S` + `RTT/SEGGER_RTT_ConfDefaults.h` + `Config/SEGGER_RTT_Conf.h`，路径按仓库实际布局），`--offline` 可关掉联网；汇编加速件也一起给，省得踩 `RTT_USE_ASM`。
- **`--hex` 现在能吃 `70,0A`**（help 里一直这么写，但原来把逗号直接丢给 `bytes.fromhex` 会报错）。
- **OpenOCD 抓包失败时不再只会说一句「没挂上端口」**：日志被强杀成空时会补一行「手动跑一遍看现场: <完整命令行>」；OpenOCD 的 `rtt` 命令**必须先加载 target 配置**才存在（这条也写进 PROBES.md 了，是之前误判「0.12 没有 rtt setup」的原因）。
- `probe detect` 的输出顺序修顺：先出「找到/没找到」汇总，把探测过程的啰嗦提示统一收到末尾的「--- 探测过程 ---」里（原来会插在结果前面）。
- **新增 `--dry-run`（`flash` / `reset`）**：只打印「将要执行的命令 + 这次给你选了哪条路」，板子一点都不碰。四条会动板子的路（J-Link 的 Commander 脚本、ST-Link 的 `-w … -rst`、OpenOCD 的 `program` 与 `reset run`）全部在执行前拦一次；拦的位置在写临时脚本之前，所以 dry-run 连临时文件都不留。第一次面对接了电机/电缸的板子先看这个。

**验证**：`probe list` / `probe info stlink` / `probe detect`（无探针时给可执行的排查提示）/ `new` + `make`（临时目录里编出 elf/hex/bin）/ `serial --list` 与 `serial --port COM99`（错误路径）/ `flash` `verify` `reset` 的 argv 与失败提示逐条核对；`setup` / `setup --fix` 真机跑通（含第 5 段「主动建议」与 pip 自动补装）；`--dry-run` 用「把 `subprocess.run` 换成抛异常的桩」证明四条后端全部只打印、**零外部命令被执行**；脚本 `ast.parse` 通过；`selftest` 断言全 PASS（技能目录里 74 条；工程目录里有 ELF/SVD 时会多跑 3 条 = 77 条）。

**真机复验（2026-10-04，J-Link PLUS S/N 602711133 + 项目板 STM32G431CBT6）**：`probe detect` 自动认出 J-Link；`doctor` 解析出 `_SEGGER_RTT=0x20000C48` / `g_bb=0x20000CF0`；`read` / `info` / `break` / `svd RCC.CFGR` / `blackbox` 全部跑通；`rtt --check-seq` 抓到 94 行/8s 并判定无丢帧；`verify` 报出板上固件与 `build/interface-adapter.elf` 有 40557 字节不同（坑#9 现场：板子跑的是旧固件，读变量会读到错位数据）。`selftest` 全 PASS。

## 3.16.0 (2026-10-06) —— `preflight`：把这个技能本身变成"开工第一步的检查清单"

**动机**：用户要求「开始用的时候先对照技能检查好现有的工程」。这份技能攒了 89 条坑，但用的时候
是"遇到怪现象再搜"——被动。而其中**地基类**的坑（烧录脚本、故障记录、看门狗冻结、观测通道）
是**零成本就能查**的，不查就会在后面伪装成业务 bug，白调半天。

- **新增命令 `preflight`（`scripts/stm32-dev.py`，+302 行）**，分两半：
  - **① 机械项自动判**（有 `[!!]` 即退出码 1，可进 CI）：
    - **烧录/复位脚本**：`r` 与 `g` 之间、`g` 与 `exit` 之间必须有 `Sleep`（#80 / #22）。
      连 `Makefile` 里塞在一句 `printf "…\nr\ng\nexit\n"` 中的也能拆开检查
      （做法：先按**字面** `\n` 换真换行，再逐行找独立的 `r` / `g` 行）。
    - **故障处理器**：`HardFault/MemManage/BusFault/UsageFault` 不能只有 `while(1)`，
      要 printf / RTT / 黑匣子（#32）。**故意不查 `NMI_Handler` 与 `Error_Handler`** ——
      CubeMX 生成的样板也是 `while(1)`，属噪声（第一版误报了真工程，已修）。
    - **看门狗**：用了 `HAL_IWDG_Init` 等就必须有 `__HAL_DBGMCU_FREEZE_IWDG/WWDG`（#59）。
    - **观测通道**：`.noinit` / `g_bb` / RTT / 收发计数器 / 只读 `DBG_*` 寄存器，缺哪些列哪些（OBSERVE.md）。
  - **② 机械扫不出来的列成人工清单**（`[ ]` 逐条）：请求队列是应答驱动还是发出即出队（#81）、
    读回值有没有做合理性检查（#82/#83）、寄存器单位查过手册没有（#84）、SRAM/EPROM 双寄存器与写锁（#85）、
    门卫条件互锁与派生状态缓存（#86/#87）、切模式的参数/模式书写顺序（#88）、模拟量零点标定入口（#89）、
    中断共享变量的 volatile/临界区（#57/#58）、偶发现象的黑匣子是否就绪（#32）。
- **修掉新命令自己的两个 bug（都是技能里已有的坑）**：
  - 输出里的 `⇒` 在 **GBK 控制台**直接抛 `UnicodeEncodeError: 'gbk' codec ...` —— 正是**坑 #8**。
    修法：`main()` 开头对 `sys.stdout/stderr` 调 `reconfigure(errors="replace")`（全局生效，覆盖所有命令），
    并把脚本里 13 处 `⇒ / ≠ / ★` 换成 ASCII。
  - `NMI_Handler` 误报（见上）。
- **自检**：`cmd_selftest` 加 7b/7c 段共 9 条断言（正反例脚本、Makefile 字面 `\n` 形态、死循环故障处理器、
  有黑匣子的放过），`selftest` → **PASS**。端到端：本项目 `preflight --root D:\Today\tridactylism-clamp` → **exit 0**；
  临时反例工程（缺 `Sleep` + `while(1)` 的 `HardFault_Handler`）→ **exit 1** 并准确指出行号与修法。
- **`SKILL.md`（391 → 428 行）**：frontmatter 加 preflight 说明、`22 → 23 个命令`、版本 3.15.0 → **3.16.0**；
  目录表新增首行「⛳ 开工前对照检查」；「完整流程」加 `⓿ preflight` 并给出流程图；
  **新增章节「## ⛳ ⓿ 开工前对照检查（接手已有工程的第一步）」**（机械项表 + 人工清单 + 「只读，先修地基别先修症状」）；
  「🧰 技能自检 & 脚手架」加 `preflight` 条目；结构树与文末命令清单同步。
- **`PRACTICES.md` §7「工程流程」**新增「**接手已有工程：先对照技能扫一遍，再动手**」——
  第一步不是读代码而是 `preflight`、为什么地基项会伪装成业务 bug、顺序是先修地基、
  扫完要问「这个工程是从哪个项目照搬来的」（本项目的教训：整套固件从单指夹爪项目拷来，轴数/速度单位/
  扭矩寄存器/工作模式全不适配）。
- **`README.md`**：`22 → 23 个命令`、命令清单加 `preflight` 并附说明、版本段新增 3.16.0 条目。
- **坑数仍为 89**（本版没加新坑，加的是"怎么在开工时就把已有的坑查出来"）。

## 3.15.0 (2026-10-05) —— "把假象当根因"的三类静默故障 + 技能自带的烧录 bug 修复

- **新增 10 条坑（#80–#89）**：全部来自 2026-09-29→10-05 三指夹爪控制板
  （STM32G431 + 飞特 FT_S 舵机 + 因时通用版电缸 + 双 RS-485）的板级调试。
  三条主线都是**证据齐全却把假象当成了根因**：
  - **#80（★ 最高价值）J-Link 脚本 `r` + `g` 之后立刻 `exit` 会把核留在复位态** ——
    现象是"烧完板子像死了、串口一个字不回"，实测 `r g exit` = **0/24** 应答、
    加 `Sleep` = 24/24，而且**四种写法 JLink 都不报错**。
    **这一条正是 #22 里那条"烧录后读不到"的真根因**，也是"烧完必须再 reset 一次"的真实机理。
  - **#81 请求队列"发出即出队"** → 从站漏答一次（超时）那条写就**静默丢失**，
    而影子寄存器显示"写成功了"。改成应答驱动后诊断计数器 `RETRY=4 / DROP=0`（重发救回 4 条）。
  - **#83 块读丢掉"实际字节数"** → 读到的是**未初始化栈**；更狠的是状态机据此"立刻成功"，
    **0.8 秒跑完标定并把垃圾固化进了 flash**。⇒ "立刻成功"比"一直失败"更危险。
  - 其余：#82（高位是方向位/符号位，判据是"手册给的最大反馈值 < 位宽上限"；
    实测电流回绕成 16423mA）、#84（寄存器单位要查手册，`0x2E` 是 50 步/秒每 LSB，
    `4→196`/`40→1560`/`80→2130` 饱和）、#85（SRAM vs EPROM 同功能寄存器 + 写锁 `0x37`）、
    #86（**门卫条件互锁**：要标定得先在用、要在用得先标定 → 新板永远开不了头）、
    #87（派生状态别缓存，只在 `Init()` 数一次 → 症状跑到很远的地方）、
    #88（切模式前先把目标锁到当前位置，参数先写、模式最后写）、
    #89（力传感器零点必须现场标定并持久化，空载 −437g 不是"传感器就这样"）。
- **★ 修掉技能自带的同一个烧录 bug**：`scripts/stm32-dev.py` 的 `cmd_flash`（原
  `loadfile ...\nr\ng\nexit\n`）与 `cmd_reset`（原 `["r","g","q"]`）**与 #80 完全同型** ——
  即用本技能烧录/复位后，板子可能就停在复位态。两处都已补 `Sleep 1200`（`g` 前后各一）。
- **同步更新**：
  - `PITFALLS.md` #22 补"真根因指向 #80"+ 判别法，并纠正"连接会 halt CPU"的说法
    （实测 J-Link `connect` 不会 halt 运行中的 CPU，判据是再发 `g` 会报 `CPU is not halted`）；
  - `PITFALLS.md` #8 扩成「PowerShell 自身的五个陷阱」（`Select-Object -First N` **掐断上游管道**、
    `>` 重定向出 UTF-16LE、GBK 控制台打印特殊字符报错、`make` 经 pwsh 末尾假 `exit code: 1`、
    中文提交信息要 `git commit -F`）；
  - `PITFALLS.md` #31 补 DWT 自愈（`DEMCR.TRCENA` 被清后连一次 J-Link 会话即恢复）；
  - `PRACTICES.md` §7 把"烧完再 reset 一次"这条**人工 workaround 换成根因与正规修法**；
    §1 补"切模式参数先写、模式最后写"；§2 补"应答驱动出队 + 读值合理性检查"；
    §3 补力传感器零点标定与门卫互锁；§11 已知缺口补 4 条（真机夹持未验 / 多轴未验 /
    力控无闭环数据 / 透传回显残留）；
  - `OBSERVE.md` §2 补 RTT 的两条实用事实（**1024B 环形缓冲 → 晚挂也能拿到开机日志**；
    Logger 独占 J-Link，与 `make flash` 互斥）；
  - `SKILL.md` 十条速查的 #6 改成"`r` 与 `g` 之间不能省 `Sleep`"。
- SKILL.md 版本 3.14.0 → 3.15.0，坑数 79 → 89。

## 3.14.0 (2026-09-28) —— 多轴舵机夹爪：上电/标定/判定三类静默故障 + 工程实践手册

- **新增 25 条坑（#55–#79）**：全部来自 2026-09-25→09-28 三指夹爪控制板
  （STM32G431 + 飞特 FT_S 总线舵机 ×9 + 因时电缸 + 双 RS-485）的板级调试与上位机联调，
  已与 `PITFALLS.md` #1–#10 去重（`docs/STM32-JLink调试踩坑记录.md` 的那 10 条是 1:1 重复，0 新增）。
  主线是三类**不会报错的静默故障**：
  - **上电类**：#55（复位后位置基准是 0，直接使能会冲向全闭 → 读位置 / 写目标 / 给速度 / 最后使能）、
    #57（初始化长阻塞撞看门狗）、#58（工作模式不落盘 = 静默失控）、#59（调试器一停就丢狗）、
    #66（Bus-Off 恢复限速窗口不能丢请求）。
  - **协议/总线类**：#56（失能不回帧：读回 0 ≠ 断线）、#60（半双工 DE 时序与"写完立刻读"丢包）、
    #61（广播写无回包 ≠ 没写进去）、#62（Modbus 写白名单 + 异常码 `0x02` 双义）、
    #63（读应答/写 ACK 被当反馈帧）、#64（驱动器对任意寄存器号都应答）、
    #65（位域要看 `_Pos/_Msk`）、#78（RS-485 端接与偏置是两件事）。
  - **标定/判定类**：#67（端点要在自由位置量）、#68（标定失败绝不写 flash）、#69（阈值要量不要拍）、
    #70（**排除区绝不能是编译期常量** ★）、#71（多轴合成别用"任一"）。
  另含现场可观测性与上位机类：#72/#73/#74（两种红要分开、灯板针序按网表核、亮度感知归一化）、
  #75/#76（收到字节 ≠ 解出帧、别用 `cnt++` 当毫秒）、#77（注入式验证的边界）、
  #79（遥操作卡顿根因在上位机）。
- **`PITFALLS.md` 头部新增「按主题索引」**（10 个主题）：79 条不再只按编号顺序躺平，
  遇到怪现象可以按主题先收敛范围。
- **新增附录 `PRACTICES.md`（工程实践手册）**：PITFALLS 记"怎么被坑"，PRACTICES 记"怎么做对"。
  11 章：上电与初始化时序 / 从站与总线协议实现清单 / 控制·标定·夹持判定 / 状态灯与现场可观测性 /
  台架测试分层 / 上位机与 SDK / 工程流程 / 硬件板级 / 多轴差异清单 / 可以直接抄的东西 / 已知缺口。
- **`SKILL.md` 新增铁律 7「上电、标定、判定：先把『安全默认态』定下来，再谈功能」**，
  并把 `PRACTICES.md` 接进目录表、附录表与目录树。
- SKILL.md 版本 3.13.1 → 3.14.0，坑数 54 → 79。

## 3.13.1 (2026-09-13) —— 坑 #44 补两条台架串口陷阱

- **坑 #44 补「USB 适配器冷启动首突发会丢数据」**：USB-485/CH343 适配器在**空闲后的第一次多帧突发**
  实测只收到 10/24 字节（丢首个回包的头部 + 最后一个回包，首字节 89ms），紧接 5 次都是 24/24 全对、
  固件侧 `ORE=0`。所以任何「连发 N 帧并数回包」的用例**第一发必假失败** → 先热身一次丢弃 + 最多重试 2 次取最好；
  并给出了「先看固件侧收字节/有效帧/ORE 计数器，区分设备没回还是主机没读到」的排查顺序。
- **同条补「pyserial 的 `read(n)` 会阻塞到收满 n 字节或超时」**：`Serial(timeout=0.5)` 下 `read(256)`
  永远凑不满 → 每次读 500ms，套件慢百倍且 **100ms 量级的「通信超时」用例永远测不出来**（本次实测踩到）。
  自写台架脚本必须显式把 `ser.timeout` 调小。
- SKILL.md 版本 3.13.0 → 3.13.1（坑数不变，仍是 54 条）。

## 3.13.0 (2026-09-13) —— 位置累积基准 / 台架脚本假完成

- **新增坑 #54「位置是增量累积出来的：原点一变，累积基准必须立刻作废」**：
  协议位置字段有量程（16 位映射 ±PMAX）会回绕，固件用「第一帧当绝对基准 + 只加增量 + 回绕补偿」累积；
  而回绕补偿记的 `pos_prev` 在**执行置零（`0x0007`）后仍停在旧坐标** → 下一帧算出一个
  「−旧位置」的假增量灌进累积器且**不会自纠**（实测：把零点打到中位后 `pos_abs` 立刻从 0 漂到 −0.79）。
  这个 bug 会被"标定脚本后面顺手读一次位置寄存器"掩盖很久，靠**故意写错零点再跑自动标定**才逮到。
  处方：给累积器加 `ResetPosAccum()` 并**在置零路径里自动调用**（别靠人记得）。
  同条还收了台架脚本高频坑：`if state in (1,3): break` 在"顶住"时会一进循环就退出，
  **整轮没动还被记成通过**（本次耐久脚本假跑 20 轮 6.4 s）——一律改成「等位置真的停住」。
- SKILL.md 版本 3.12.0 → 3.13.0，坑数 53 → 54。

## 3.12.0 (2026-09-13) —— CAN 断线检测：Bus-Off 覆盖不到的那一半

- **新增坑 #53「对端不存在时发送方只会进 error-passive，永远不会 Bus-Off → Bus-Off 中断永不触发」**：
  按 ISO 11898-1，error-passive 的发送方再遇 ACK 错误**不再增加 TEC**，所以「拔 CANH/CANL」「对端断电」
  这类断路永远到不了 Bus-Off（需 TEC>255）—— 只靠 Bus-Off 回调判断"CAN 断了"会漏掉最常见的那种断法。
  给了现象指纹（TX FIFO 满 / `TXBRP` 挂请求 / `TXBTO` 不涨 / `ErrorCode=FIFO_FULL` /
  `PSR` 的 `LEC=3`+`EP=1`+`BO=0`+`TEC=128` 且两次读数不变）与处方（另判 `PSR.EP` 持续 >500 ms，
  总线恢复后 128 ms 内 EP 自清不会误判）。
- 同条附**元教训**：读寄存器判断状态前先查 CMSIS 头里的 `_Pos/_Msk` 宏 —— 本次把 `CCCR=0x1000`
  误读成 "INIT=1（进了初始化态）"，实际 bit12 是 `PXHD`、INIT 是 bit0，差点据此写出完全错误的结论。
  （SVD 里未必有该外设，直接读地址 + 查头文件更可靠。）
- SKILL.md 版本 3.11.0 → 3.12.0，坑数 52 → 53。

## 3.11.0 (2026-09-13) —— 位置坐标 / 到位判定 / 速度给定，三条实测坑

全部来自同一次夹爪标定回归（`0x0200` 状态机卡在「运动中」的排查）：

- **新增坑 #51「带减速器的电机：反馈帧位置与寄存器位置可能不是一个坐标，绝不能互相覆盖」**：
  反馈帧 POS = 电机侧 `p_m`，问询寄存器 `xout` = 负载侧，两者差的就是**传动柔性**（实测全开位 0.031 rad）。
  用 `xout` 无条件覆盖累积位置 `pos_abs`，会让它在带电读一次之后**永久偏一个柔量**（累加器只加增量、不会自纠），
  刚好超过到位阈值 → 状态永远卡在「运动中」。给了「只允许在失能时用 xout 初始化」的处方，以及
  「走一段已知角度、比对累加增量与 xout 增量」的坐标判别法（并提醒别被 `Gr=7` 骗成"差 7 倍"）。
- **新增坑 #52「复位后速度给定是 0：只下位置不下速度，电机会命令生效但一步不走」**：
  混合模式下 `v_des=0` = 命令零速，位置环再大误差也不动；现象是「回读全对、位置一步不动、状态报运动中」，
  极易误判成状态机卡死或机构卡住。给了补 `0x0107=2` 后立刻走完全程的实测对照与排查顺序。
- **坑 #48 补充了更稳的到位判据**：从「绝对误差阈值」改成「**位置真的停住了**（按固定窗口比较位置变化量）」，
  并说明为什么误差阈值会被坐标残差/负载柔性卡死；同时强调「刚下目标」的豁免**必须有时间上限**。
- SKILL.md 版本 3.10.0 → 3.11.0，坑数 50 → 52（附录表/描述/目录树同步）。

## 3.10.0 (2026-09-13) —— 「提问式排障」写进方法论

- **SKILL.md 铁律新增第 6 条「把只有用户的眼睛能定的事实交给人」**：机构方向、到没到机械端点、
  有没有卡住、装没装、线插没插 —— 这类事实**板上任何寄存器都测不出来**，不能靠日志/推理/口头回忆去定。
  给了可照抄的五条：①先让板子摆出「看得见 + 数字对得上」的安全动作（20~30% 力、0.10~0.15 rad、
  分小步 + 每步停 1.5 s、全程测力矩、动完保持使能顶住别失能）；②一次只问一件；③选项 2~4 个且每个写清
  「选它 → 下一步做什么」；④必须给「看不清」的出口和兜底；⑤答案连数字一起落盘。
  并写明反向纪律：**能用探针/寄存器测出来的不要拿去问用户**。
- **PITFALLS.md 新增第 50 条**（49 → 50 条）：夹爪标定实测案例 —— 同一件事用户在不同场合说过
  「−1.54 那端是张开」和「−1.11 是闭合位」，两者只差 0.43 rad 而行程 1.65 rad，不可能同时成立；
  采信错的那句 → 写出「默认端点方向反了」的错误结论并改了代码。最后让用户盯着钳口看轴正走
  0.1155 rad 才定下「正=张开」，真因其实是**量程**（默认端点跨 4.0 rad 而真实 1.65 rad），与方向无关。
  另附：「到没到头」必须目视，力矩平台只是「顶到实体」的判据、不等于机构真到极限。
- SKILL.md 版本号 3.9.1 → 3.10.0，附录表里的坑数同步为 50。

## 3.9.1 (2026-09-11)

- **flash 的刷后校验不再可能"静默跳过"**：以前 `_do_verify` 遇到缺 objcopy/readelf、ELF 解析不了、
  读回 Flash 失败时返回 `(None, "跳过校验...")`，而 `cmd_flash` 只在 `ok is False` 时退 1 ——
  于是"没校验"被当成成功。现在：**没验过 = 失败**（上述任一情况、以及根本没有 ELF 可比，一律退出码 1），
  想不校验必须显式 `--no-verify`（会打印"已按 --no-verify 跳过"并返回 0）。
- 自查顺带清掉：重复定义的 `find_jlink_cmd` / `cmd_svd`（死代码，后者还盖住了前面的实现）、
  永远返回 None 的占位函数 `read_register_from_svd`；`scripts/__pycache__` 已删。
- selftest 扩到 21 项（退出码契约 / --serial 参数构造 / 断言解析 / 不猜型号 / SVD 真解析）。
- 文档一致性：PITFALLS 里 46~49 条原来被插在最前面（顺序变成 46..49,1..45），已移到末尾；
  坑#29 的「cleanup 会把所有 J-Link 进程一起清」已过时，改成新行为（默认只清自己的 server，
  --all --force 才全局）；坑#21 补了与 #49 的交叉引用；SKILL.md 补多探针必须带 --serial 的提醒。

## 3.9.0 (2026-09-11) —— 一次代码审查后的「收紧契约 + 硬件安全」

**修正: 以前失败会被报成成功**（多数错误分支打印 ERROR 后 return，被 main 里的 or 0 吞成退出码 0，JSON 也是 ok:true）。

- **退出码契约**：命令返回 None=成功(0)、int=该退出码、其它=1；main 统一转换。
  verify 不一致、flash 失败或刷后校验不一致、找不到 ELF/hex/objcopy、rtt 无数据、
  --check-seq 检出丢帧、build-verify 断言未满足 —— 现在都返回非零。
  build-verify --check 改成**真断言**（在板上求值 C 表达式，为真提前成功退出，跑满轮次仍为假则失败）。
- **--serial 修好**（以前 args[args.index("USB")+1] 必然 IndexError），且全局串号透传到每次调用；
  串号/设备写进 pid 文件，避免多探针环境下「只凭端口开着就复用」连到另一块板；新增端口占用者识别。
- **不再猜芯片型号**：识别失败一律报错要求 --device（以前静默用 STM32H743VI，烧错型号有风险）。
- **cleanup 默认变安全**：只清本工具启动并记录在案的 server；其它 J-Link 进程只报告不动手。
  全局清场需显式 cleanup --all --force（不带 --force 直接拒绝，退出码 1）。
- **HardFault 模板不再可能卡死**：DWT->CYCCNT 未使能时（或 M0/M0+ 无 DWT）改用空转兜底 + guard 计数，
  保证 NVIC_SystemReset() 一定执行得到；并注明「启动次数 != 连续崩溃次数」。
- **文档对齐**：SKILL.md 版本 3.6.1→3.8.0、命令数 21→22、示例路径改为技能根路径、
  删掉不存在的 --type hex 与旧命令名 stm32-jlink-debug；frontmatter 的 author/version/date 移入 metadata；
  入口描述收敛为「已有 Make/CMake 工程 + J-Link 的板上诊断与验证」。

回归（真板子 STM32H743VI 实测）：selftest/doctor 0；缺 ELF、缺 hex、cleanup --all 缺 --force、无型号的 read 均 1；
flash 0 且刷后校验一致；verify 一致=0、换错 ELF=1（22718 字节不同）；--serial 602711039 读写正常；
cleanup 默认只报告不动手。

## 3.8.0 (2026-09-11)
- **PITFALLS 扩到 49 条**：#49 按长度判帧时「长度未知不能解析半帧」——
  Modbus 从机读正常/写全废的经典根因（FC10 帧长依赖第 7 字节，主循环轮询逐字节收帧时必然半帧解析）。
  附带记录定位手段：只读诊断寄存器（RX 字节/帧数/CRC 错误/ORE）+ **CRC 出错瞬间原始字节快照**，
  可在无逻辑分析仪时远程区分「帧没到 / 帧被拒 / 帧合法但应答没回」。

## 3.7.0 (2026-09-11)
- **PITFALLS 扩到 48 条**，来自一次「协议转换固件对接上层」的实战：
  - #46 协议适配的方向/零点/量纲必须对着**上层源码**对齐（方向反了自测发现不了）
  - #47 给 flash 配置结构体加字段要向后兼容（新字段别进旧 CRC，否则标定静默丢失）
  - #48 「到位」判定不能只看瞬时速度（机构顶住时状态机永不结束 → 上层 blocking 超时）

## 3.6.0 (2026-09-10)
- **PITFALLS 扩到 40 条**，全部来自一次真实的「控制指令看起来完全无效」排查：
  - #36 `SEGGER_RTT_printf` 不支持 `%f`/宽度修饰符（浮点打成空、字节数组串位）
  - #37 喂看门狗的注入帧若写控制量寄存器 → 测试结论全错
  - #38 观测脚本「只看不喂狗」 → 看门狗把被控对象失能，读数全是假象
  - #39 定点命令字段量程 vs 被控量绝对值（跑飞类问题的通用根因）
  - #40 make 不跟踪 Makefile 的 `-D` 改动，必须 `make clean`
- #41 控制增益不能照抄型号：先用对称力矩脉冲实测惯量，再按 `kp=J·ω², kd=2ζ√(kp·J)` 计算（D 项饱和会变成极限环 → 发热）
- **OBSERVE.md 新增「交叉校验纪律」**：外部器件自己的读数优先、每个结论要有证伪通道、注入式测试要隔离变量

## 3.5.0 (2026-09-09)
- **新增 `--json`**：所有命令支持结构化输出（`{cmd, ok, data, text}`），关键命令填充 `data`
- **新增 `rtt-send`**：RTT 下行通道工具化（可选依赖 pylink-square），支持 `--expect` 正则回包判定与 `--repeat` 压测
- **拆分文档**：`SKILL.md` 瘦身到 322 行，观测手段 → `OBSERVE.md`，35 条坑 → `PITFALLS.md`，SKILL.md 内联十条速查
- 新增本 CHANGELOG

## 3.4.0 (2026-09-09)
- **新增 `verify`**：读回板子 Flash 与 ELF 逐字节比对（消灭坑#9「板子跑旧固件」）
- **`flash` 默认刷后自动校验**（`--no-verify` 可关）
- **新增 `reset`**：复位+运行
- **新增 `selftest`**：无硬件自检技能自身机制（8 项）
- **新增 `init-rtt`**：从 J-Link 安装目录复制 RTT 源码（缺失时指向官方仓库）
- **实现 SVD 寄存器解码**（替换原占位桩）：`svd --elf x.elf GPIOA.MODER`
- **`rtt` 自动停掉冲突的常驻 GDB server**
- 修复 `--check-seq` 两处误报：改用中位数当正常步长（`tick` 每行 +100 不再算丢帧）、排除开头追赶区

## 3.3.0 (2026-09-09)
- **`read/write/info/break` 读完自动 `monitor go`**（`detach` ≠ 恢复运行，坑#16）；`--keep-halted` 保留旧行为
- **`rtt` 自动从 ELF 符号解析 `_SEGGER_RTT` 地址**（不再手填、不再等 10s 自动搜索）
- **`rtt` 抓包前自动恢复 CPU**；行数 ≤2 时提示「疑似 halt」
- **`rtt --check-seq`**：自动判丢帧
- **`blackbox`**：读 `.noinit` 黑匣子并解码
- **`init-fault`**：生成故障转储+黑匣子模板代码（含裸函数取异常帧）
- `doctor` 增强：ELF 符号解析 + 残留进程检查
- 修复 `continue` 阻塞 90s（改用 `monitor go`）、`step` 被自动恢复冲掉

## 3.2.x (2026-09-08)
- 3.2.0：新增坑#34（故障处理三个实测坑）；⑤ 黑匣子方法展开；修正异常帧取法为 naked 函数
- 3.1.1：故障现场转储细节（CFSR 位表、栈帧布局、addr2line 三步法、实测样例）
- 3.1.0：新增「观测手段分层」章节 + 坑#27~#33（RTT 集成/阻塞模式/独占/DCache/DWT 陷阱/故障转储/RTT 抓包排查）
- 3.2.2~3.2.5：新增 `cleanup` 命令与残留进程告警；修正「GUI server 是否独占」的因果

## 3.0.0 (2025-06-15)
- 初始版本：J-Link + arm-none-eabi-gdb 全流程（doctor/read/write/break/info/flash/build-verify/start/stop）+ 26 条坑
## 3.19.0 (2026-10-21)
- PITFALLS #97: H7 FDCAN 必须配置消息 RAM 元素数量(RxFifo0ElmtsNbr/TxFifoQueueElmtsNbr...)，否则 FIFO 为 0、一帧都发不出；附内部回环先验法。
- PITFALLS #98: RS-485 半双工自测——先清 PE/FE/NE/ORE(H7 是 NECF) 再用寄存器级接收；DE 要一次性拉高走流式收发，逐帧切 DE 必挂；附 GPIO 采样 RX 判"信号是否到 MCU"。

## 3.19.1 (2026-10-21)
- PITFALLS #99: 串口全哑先查 TX/RX 是否画反(如 PE0=UART8_RX / PE1=UART8_TX)，用 USART CR2.SWAP 在固件里救回，附"初始化后读 CR2 bit15 验证"的检查点。

## 3.19.2 (2026-10-21)
- PITFALLS #100: H7 以太网链路正常但收发全哑的三连坑 —— nINTSEL strap 未拉低导致无 50MHz REF_CLK（用 TIM 外部计数判定，别用 GPIO 采样）、DMA 缓冲必须放 AXI SRAM、Cube 例程 MSP 用的是 Nucleo 引脚。

## 3.20.0 (2026-10-21)
- PITFALLS #101: H7 ETH 自管 RX 描述符的 tail pointer 语义、禁止混用 HAL_ETH_ReadData、禁止周期写 DMACRCR、lwIP 轮询不能挂在慢节拍上。
- PITFALLS #102: J-Link `Failed to initialize DAP` 的三类原因 + 用 PC 值区分 bootloader/应用。

## 3.21.0 (2026-10-21)
- 新增硬规则「先找现成方案再自己写」：GUI 用 LVGL、网络用 lwIP、协议用现成栈；附对照表。
