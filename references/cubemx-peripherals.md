# STM32 基础外设：用 CubeMX 配置，以 ST 标准代码为基线

适用于 STM32 各系列的新项目及已有项目的基础外设配置：RCC/时钟、GPIO、TIM、USART/UART、
SPI、I2C、ADC/DAC、DMA/DMAMUX、NVIC、CAN/FDCAN、USB 等。按精确器件和封装配置，
不把一颗芯片的寄存器地址、AF、DMA 通道、PLL 参数或 HAL 接口直接推广到另一系列。
AT32 等非 ST 芯片用厂商对应的配置工具与官方库，不用 CubeMX 假冒生成。

## 1. 先建可追溯的配置基线

1. 确认完整订货号、封装、原理图/网表、晶振频率及晶体/旁路方式、供电、目标频率和外设引脚。
   缺关键参数时先确认，不能让“常见开发板默认值”变成本板事实。
2. 查找已有 `.ioc` 并先备份/检查差异；已有项目沿用它的 CubeMX/Cube MCU 包版本和 HAL/LL 选择。
   新项目用 STM32CubeMX 建立 `.ioc`，按需求配 Pinout、Clock Configuration、各外设、DMA 和 NVIC。
3. **实际让 CubeMX 加载、校验并生成代码**。有 `stm32cubemx` 技能时可调用其生成工具；没有也可使用
   CubeMX GUI/命令模式。不能只修改几行 `.ioc` 文本就声称已通过 CubeMX 验证。
4. 阅读本次生成的 `SystemClock_Config`、`MX_*_Init`、`HAL_*_MspInit`、中断入口及 HAL 配置头；
   再对照**匹配系列与包版本**的 `Projects/.../Examples`、`Examples_LL`、HAL/LL 源码和参考手册。
   例程的板级引脚/晶振需按本板修改，记录参考路径与版本。
5. 保存 `.ioc`、生成日志与必要生成源码。定制代码放在 `USER CODE BEGIN/END` 或独立模块，
   再生成后检查差异并编译。跨版本迁移单独处理，不与外设调试混在一起。

CubeMX 管基础初始化，应用仍可沿用已有 Makefile/CMake；若需接入生成代码，核对源文件清单、
include、芯片宏、HAL 模块、启动文件与链接脚本，避免重复编译 `main`、中断入口或 `system_*`。
`stm32-dev.py new` 只提供构建骨架，**不等同 CubeMX 外设初始化，也不代替 .ioc**。
默认先有 CubeMX 基线；只有需要构建骨架时再使用 `new`，且必须在独立空目录生成，禁止覆盖已有工程。

## 2. 各类外设配置与验收

| 外设 | CubeMX 和生成代码重点核对 | 第一轮验收证据 |
|---|---|---|
| 时钟/RCC/PWR | 振荡器模式、PLL 输入/输出约束、供电电压档位、Flash 等待周期、AHB/APB 分频、外设内核时钟源、HAL/RTOS 时基 | 启动阶段标记；报告 SYSCLK/HCLK/PCLK 与目标外设内核时钟；用外部计时或可测输出交叉验证时基 |
| GPIO | 引脚/AF、输出初值、上下拉、输出类型和速度、SWD/BOOT/晶振复用冲突 | 关键控制脚安全态；必要时量电平/方波 |
| TIM/PWM/捕获/编码器 | TIM 实例、实际定时器时钟、PSC/ARR、计数/对齐方式、通道、极性、死区/刹车、NVIC/DMA；按模式调用对应 Start API | 实测频率/占空比/计数变化和回调次数；中心对齐等模式按实际计数规律计算 |
| USART/UART | 内核时钟、波特率、字长/校验/停止位、TX/RX AF、FIFO、IRQ/DMA、接收重启与错误回调 | 带序号收发/回环；字节计数、错误码和丢帧统计 |
| SPI | 内核时钟、分频后 SCK、CPOL/CPHA、位宽/位序、1/2 线、NSS/软件 CS、IRQ/DMA、缓冲与 Cache | 设备 ID/确定性数据或可独立观测输出；完成回调、错误码、超时和字节数 |
| I2C | 时钟源、Timing、引脚开漏/上拉、地址格式、滤波、IRQ/DMA | 手册允许的 ID/寄存器读写；ACK/NACK、超时和恢复计数 |
| ADC/DAC | 参考与量程、通道/Rank、采样时间、触发源、校准、DMA、缓存布局 | 已知输入/输出两点验证，记录原始码及换算值 |
| DMA/DMAMUX/NVIC | 请求映射、宽度、增量、方向、循环/普通、IRQ 优先级、目标内存可达性和 Cache 策略 | 数据实际更新、半满/完成/错误计数；不能以 DMA 配置成功代替传输成功 |
| CAN/FDCAN/USB 等 | 对应系列的时钟、引脚、消息 RAM/端点/过滤/中断和官方中间件要求 | 按匹配官方例程做最小链路测试，再增加业务；回环通过与物理总线通过分别报告 |

简单的向上边沿对齐 PWM 常用 `f_update = f_tim / ((PSC+1)*(ARR+1))`，但不能把
`f_tim=PCLK` 或 `2*PCLK` 当成全系定律；APB 分频、TIMPRE、内核选择和计数模式按该器件手册核对。

每次先验证一个外设。`HAL_*_Init` 成功只说明初始化调用成功，不保证已 Start、时钟/接线正确或
物理输出符合目标。失败必须报告模块、步骤、返回状态和可安全读取的错误信息，见
[development-diagnostics.md](development-diagnostics.md)。

## 3. CubeMX 缺失或不支持时

先定位/安装匹配工具和 Cube 包，或把配置缺口明确列出。可以先做应用逻辑和构建准备；
急需临时基线时用对应系列官方例程并说明原因、来源和未验证项，不能把手写初始化称为 CubeMX 生成。
新型号/工具版本以 ST 当前支持范围为准，不凭旧列表断言不支持。

## 官方来源（维护核对：2026-11-28）

- STM32CubeMX 产品页与用户手册 UM1718：`https://www.st.com/en/development-tools/stm32cubemx.html`
- ST 官方 Cube MCU 包；以 H7 为入口示例：`https://github.com/STMicroelectronics/STM32CubeH7`
  （其他系列使用对应官方包；H7 参数和限制不直接适用于其他系列。）
