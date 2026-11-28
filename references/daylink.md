# DayLink：先同步专属技能，再按当前能力使用

DayLink 官方来源：`https://github.com/TodayJin/DAY-LINK`。
本参考于 2026-11-28 核对远端默认分支提交 `02d96823310e6aeb8457831f7303ad0cce37fe86`，
其中 `skills/daylink-debugger/SKILL.md` 标注稳定上位机 v2.2.1。
这些是核对时的快照，**不能当成未来最新版常量**；实际使用先同步。

## 1. 获取/更新仓库专属技能

用户确认使用 DayLink 后，在项目的临时工具目录或已有独立缓存中运行：

```powershell
python "$SKILL/scripts/sync_skill.py" daylink --repo "<独立缓存目录>/daylink" --apply --json
```

首次拉取 `TodayJin/DAY-LINK`，稀疏检出专属技能、Markdown 参考和 RTT 示例；
以后按默认分支快进更新。缓存不提交到应用项目，优先放项目已有 `work/`/临时工具区，
需要时在项目本地 Git 排除中登记。私有仓库需要本机已有的 GitHub 读取权限；认证失败不能冒充已更新。
不要把用户正在开发且有未提交改动的 DayLink 仓库当作自动覆盖目标。

成功后**读取返回的 `skill` 文件（`skills/daylink-debugger/SKILL.md`）**，有问题再读
同目录 `KNOWN-ISSUES.md`，并按专属技能的相对路径读取相关参考。它们是实际任务的用法依据；
本文件只负责接入和任务选择。需要稀疏目录外的资料时可 `git show HEAD:<仓库相对路径>` 读取，
不要凭缺失工作区文件断言上游没有此功能。不要把上游整份文档复制改写成另一套会过时的专属技能。

有已安装的同名技能时，确认它的来源和提交；本次可直接读取上述最新缓存版。
更新技能不等于更新 `daylink.exe`、Studio 或探针固件。先查实际执行文件路径、
`daylink version --json` / `daylink --version`、`--help`、探针 `info`，核对源代码/发布包版本。
本机旧 CLI 缺命令时按专属技能的发布说明更新匹配的主机软件，或使用它已支持的替代方式并说明限制；
不自动重刷探针自身，也不能仅靠相同产品版本号断言镜像相同。

## 2. 按任务使用能力，不只当作普通 DAPLink

下面命令来自上述提交，**新版本仍以刚读取的专属技能和本机帮助为准**：

| 任务 | DayLink 入口/用途 |
|---|---|
| 预检与身份 | `daylink --json doctor --require elf`；`list --json` 取 USB 序列号；`--usb info` 或 `--wifi <IP> info` |
| 开发日志 | `daylink --usb rtt 3 --log target-rtt.log`；目标先集成官方 RTT 源码，持续文本日志可用 `rtt 0` |
| 运行结果断言 | `daylink --usb --elf build/app.elf --json wait rtt --match BOOT_OK --timeout 5`，设置有限超时并判断退出码/结果 |
| 双向交互 | `rtt-write ping` 发下行；目标轮询读取并回复，验证实际收到的回显；生产配置关闭测试入口 |
| UART/回归 | 按专属技能配置 UART 采样、`watch`、`check` 和报告；实际引脚与目标固件支持须核实 |
| 崩溃现场 | `daylink --usb --elf build/app.elf --json snapshot`，在复位/重烧前采集，使用匹配固件的 ELF |
| 源码调试 | 需要断点/栈时用 `gdb ... --attach` 检查现有现场；默认 GDB 可能复位停核，先读该版本语义 |
| 降低连接开销 | 需要多步操作时按专属技能使用 `batch`/`serve`，遵守当前会话身份、并发和写操作规则 |

USB/WiFi、多探针的选择参数由专属技能决定；SWD `--speed` 的 Hz 与 OpenOCD kHz 区分。
同一探针只安排一个 RTT 消费者，用同一会话保存日志供其他分析读取。
不要同时开 GUI、CLI、GDB/OpenOCD 抢探针，或让多个进程分别消费同一份 RTT 上行数据。
WiFi 超时且写入结果未知时，先检查/读回，再按当前恢复规则重建会话，不盲目重放。

## 3. 与 stm32-dev 的关系

`stm32-dev.py` 现有后端枚举仍为 `jlink/stlink/daplink`。
需要纯 CMSIS-DAP 兼容路径时，按 DayLink 专属技能使用匹配的 OpenOCD/cfg；确认枚举与序列号后
可使用已有 DAPLink 后端，但这不代表已实现 DayLink 专属 CLI 的自动路由。
DayLink 的 RTT、snapshot、wait/check 等优先直接调用 DayLink CLI，不能编造
`stm32-dev.py --probe daylink` 或把它映射成 J-Link。

只读内存、寄存器、GDB 和故障快照的停核语义各不相同：按实际命令说明报告，不能因为支持
RTT 就把所有读命令称为无侵入，也不能把 DayLink 的非停核读能力套到 stm32-dev 的 GDB `read`。
