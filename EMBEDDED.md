# 器件级嵌入式知识手册（32 位 MCU，STM32 优先）

> 主文件按需跳读：`SKILL.md`（流程/方法论/命令）、`OBSERVE.md`（观测手段）、`PRACTICES.md`（正向工程实践）、`PITFALLS.md`（踩坑）。
> 本手册补的是**器件级知识**：寄存器与 CMSIS 纪律、中断与 NVIC、RTOS、低功耗、内存与代码体积、通信协议、可靠性与故障处理。
> 写法原则：**给判据、给数量级、给寄存器名**；STM32 各系列有差异时以对应型号的 RM/数据手册为准（文中标注了系列差异）。与工具/命令相关的内容不在本文件重复。

## 0. 上车先定三件事

1. **时钟树**：HSE/HSI/PLL/分频 → 决定所有外设的时序参数（波特率、SPI 时钟、CAN 位时序、Flash 等待周期）。
2. **供电与电平**：3.3V/5V、模拟/数字、上下拉、灌拉电流上限 → 决定能不能直连、要不要电平转换。
3. **调试与观测通道**：SWD 引脚是否被占用、串口/RTT/黑匣子在哪 → 决定出了事能不能查。

这三条没确认，后面所有参数都是猜的。

## 1. 寄存器与 CMSIS 编程纪律

### 1.1 基本规则

- 用 CMSIS 设备头里的 `_Pos/_Msk` 宏或 HAL/LL 宏，不写裸魔数；同一工程里 HAL 与 LL 不要混着用。
- **读改写（RMW）不是原子操作**：`reg |= x` 在中断里被同类操作打断会丢位。对策：GPIO 用 `BSRR/BRR`，部分外设用 SET/CLR 寄存器，否则用短临界区。
- 状态位的清除方式要按手册：STM32 常见 `rc_w1`（读后写 1 清）、`rc_w0`、`rs`（读后自清）。**别把"写 0 清零"当通用规则**。
- 只读/只写寄存器不要乱碰；有副作用的读（读 `USART->DR` 清 RXNE、读 `SR` 后必须读 `DR` 清 ORE）顺序必须正确。
- 初始化顺序固定：**开时钟 → 配引脚 AF → 复位外设 → 配参数 → 使能**。外设时钟没开时写寄存器会被忽略。
- **不要整写寄存器**：`GPIOA->CFGR = 0` 会顺手清掉 PA13/PA14 的 SWD 复用（坑 #114/#115）；整写 `MODER/PUPDR` 会波及调试脚、晶振脚。只改目标位，或 read-modify-write。

### 1.2 volatile / 屏障 / 缓存

- `volatile`：硬件寄存器、ISR 与主循环共享的变量、DMA 缓冲区。它只保证"每次真读/不被优化掉"，**不保证原子性、不保证顺序**。
- 编译器屏障 `__COMPILER_BARRIER()` / `__asm volatile("" ::: "memory")`：防止编译器把访问搬到不该的位置（如"使能外设"之后再写数据）。
- 内存屏障：`__DSB()`（等写完成）、`__DMB()`（保序）、`__ISB()`（清流水线）。改时钟、改 `SCB->VTOR`、改 MPU、使能/复位外设、切低功耗前，按手册加。
- 中断与主循环共享的多字节结构：用 `__disable_irq()/__enable_irq()` 或 BASEPRI 临界区；或"单生产者单消费者 + 序号"的无锁环。
- **M7（H7）的 D-Cache**：DMA 与外设看到的是内存，CPU 看到的是 cache。DMA 写内存后、CPU 读之前 invalidate；CPU 写后、DMA 读之前 clean（`SCB_CleanDCache_by_Addr` / `SCB_InvalidateDCache_by_Addr`，注意 32 字节对齐与长度）。更稳的是把 DMA 缓冲区用 MPU 配成 non-cacheable。
- **DTCM 不能被 DMA 访问**（H7）：DMA 缓冲/描述符放 AXI SRAM（`0x2400_0000`），不要放 DTCM（`0x2000_0000`）。技能里以太网描述符、LVGL 缓冲都踩过这条。

### 1.3 位域与结构体

- 外设寄存器用 CMSIS 的 `__IO uint32_t` 结构体；自己定义寄存器块时加 `volatile` 与对齐，偏移按手册，不能靠编译器打包。
- 通信报文用 `__attribute__((packed))` 并配 `_Static_assert(sizeof(x)==N, ...)`；**packed 结构体成员取地址可能非对齐**，Cortex-M0/M0+ 上非对齐访问会 HardFault。
- 协议报文不用位域（字节序/编译器实现不可移植），用显式移位与掩码。
- STM32 是小端；CAN/网络协议常是大端，收发时显式转换（`__REV`/`__REV16` 或移位）。

### 1.4 常见错误对照

| 现象 | 常见根因 |
|---|---|
| 写寄存器没反应 | 外设/GPIO 时钟没开；外设还在复位；写到了只读位 |
| 读数恒 0 / 恒 1 | 地址错（系列偏移不同）；读的是影子/输入寄存器，不是输出（坑 #112/#113） |
| 一改配置就失联 | 整写寄存器波及 SWD；改 PLL 没等锁定就切时钟 |
| 偶发丢位 | RMW 被中断打断；共享变量没进临界区 |
| 切换后跑飞 | 忘了 `__DSB()/__ISB()`；向量表偏移没设 |

## 2. 中断、异常与 NVIC

### 2.1 优先级模型

- 优先级实现位数由 `__NVIC_PRIO_BITS` 决定（多数 STM32 是 4 位 = 16 级，部分 3 位）。**数值越小优先级越高**。
- `NVIC_SetPriority(IRQn, prio)` 传"逻辑优先级"，CMSIS 会按实现位数左移；**不要直接写 `NVIC->IP[]` 原始值**。
- 优先级分组用 `NVIC_SetPriorityGrouping()`：全抢占用 `NVIC_PRIORITYGROUP_4`（4 位抢占、0 位子优先级）。
- **FreeRTOS 规则**：调用 `...FromISR()` 的 ISR 优先级数值必须 **≥ `configMAX_SYSCALL_INTERRUPT_PRIORITY`**（逻辑上不高于它）。例：`configPRIO_BITS=4`、`configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY=5` → 优先级 5~15 可调 API，0~4 禁止。违反时 `configASSERT` 命中或静默破坏调度器。
- `configASSERT` 在中断里触发，先查优先级违规，不要当"偶发死机"。

### 2.2 ISR 写法

- 短：清标志 → 取数据 → 置标志/入队/通知任务 → 退出。ISR 里不要 `HAL_Delay`、不要阻塞队列、不要 `printf`（除非用 RTT 的 lock-free 模式且确认可重入）。
- 清标志顺序按手册：`EXTI->PR` 写 1 清；漏清 → 退出即重入，表现为"卡死在中断里"。
- 共享变量：`volatile` + 临界区；不要用"32 位写原子"去保护结构体。
- 中断里调 `HAL_xxx_IRQHandler()` 会进 HAL 回调；`HAL_GetTick()` 依赖 SysTick，SysTick 被长时间屏蔽时 HAL 超时会失准。
- bootloader/APP 要设 `SCB->VTOR = APP_BASE`，改完 `__DSB(); __ISB();`。
- 落到 `Default_Handler` 的死循环：查启动文件向量名、`NVIC->ISER` 使能位、外设中断使能位。

### 2.3 与低功耗/调试的关系

- `__WFI()` 醒来继续执行；`__WFE()` 是事件等待，受 `SEVONPEND` 影响。
- 调试 halt 时 SysTick/IWDG 停不停，取决于 DBGMCU 配置（§7.1）。
- 低功耗下只有带唤醒能力的线（EXTI/RTC/LPTIM/LPUART 等）能唤醒，见 §4。

## 3. RTOS（FreeRTOS）用法清单

> 本技能默认裸机。一旦上 RTOS，下面是最容易出事的点。RTOS 不是"多线程魔法"，是"优先级 + 阻塞 + 共享资源"的纪律。

### 3.1 任务与优先级

- **栈大小单位是字（word，4 字节），不是字节**：`xTaskCreate(..., 256, ...)` = 1 KB。想要 1 KB 就传 256；按字节思维传 1024 会实际占 4 KB，多任务时 heap 很快不够（表现为 `xTaskCreate` 返回 `pdFAIL`、任务没跑）。单位写错 → 栈溢出。
- 优先级规划：控制环（如 1 kHz）最高 → 通信/协议 → 应用逻辑 → UI/日志 → idle。`tskIDLE_PRIORITY+n`。
- 周期任务用 `vTaskDelayUntil(&last, period)`（绝对节拍、不漂移），不要链式 `vTaskDelay`（会累积漂移）。
- 栈水位：`uxTaskGetStackHighWaterMark(NULL)` 返回**剩余字**；留 ≥25% 余量。开 `configCHECK_FOR_STACK_OVERFLOW=2` + `vApplicationStackOverflowHook`。
- **大缓冲一律 `static`/全局**：2 KB 栈里放 1~2 KB 数组直接溢出，现象是任务不执行、stage 恒 0（坑 #125）。
- `xTaskCreate` 返回 `pdFAIL` 要处理（堆不够）——忽略就是"任务没跑"。

### 3.2 同步原语选择

| 需求 | 用 | 注意 |
|---|---|---|
| ISR → 任务传一个事件 | 任务通知 `xTaskNotifyFromISR` | 最轻，可替代二值信号量 |
| ISR → 任务传数据 | 队列 `xQueueSendFromISR` | 队列满要显式处理（丢/覆盖/计数） |
| 任务间传数据 | 队列 | 带超时 |
| 互斥访问外设/总线 | 互斥量 `xSemaphoreCreateMutex` | 有优先级继承；ISR 里不能用 |
| 任务同步/等条件 | 二值信号量、事件组 | 事件组可等多条件 |
| 极短临界区 | `taskENTER_CRITICAL()` | 关中断，里面别调 API |
| 计数/资源池 | 计数信号量 | 初始计数要算对 |

- `FromISR` 版本必须配 `portYIELD_FROM_ISR(xHigherPriorityTaskWoken)`，否则唤醒晚一个 tick。
- 互斥量有优先级继承，**信号量没有**；高优先级等低优先级释放锁时，只有互斥量能缓解反转。
- 不要在中断里调非 `FromISR` 的 API（会断言/卡死）。

### 3.3 内存与配置

- `configTOTAL_HEAP_SIZE` 按"所有任务栈 + 队列 + 定时器 + 动态对象"估，留 30% 余量；用 `xPortGetFreeHeapSize()` / `xPortGetMinimumEverFreeHeapSize()` 实测（20 KB 只是量级示例，不是标准值）。
- heap_1（只分配不释放，最稳）适合产品；heap_4（可合并）适合动态创建/删除；heap_5 自己给内存区。**产品优先静态创建**（`xTaskCreateStatic`/`xQueueCreateStatic`）。
- `configMINIMAL_STACK_SIZE` 是 idle 任务栈（字）；idle hook 里做事要加大。
- `configTICK_RATE_HZ` 常见 1000（1 ms）。**FreeRTOS 与 HAL 抢 SysTick**：调度器启动后 `HAL_Delay` 会死等/失准。做法：Cube 里把 Timebase Source 改成 TIM，或全程用 `vTaskDelay`。

### 3.4 常见症状

| 症状 | 先查 |
|---|---|
| 任务完全不跑 | 调度器没启动、`xTaskCreate` 失败、栈溢出（看 hook/水位） |
| 偶发卡死/HardFault | 栈溢出、ISR 里调了非 FromISR API、优先级违规（configASSERT） |
| 周期抖动/漂移 | 用了 `vTaskDelay` 而非 `vTaskDelayUntil`；高优先级任务长期占 CPU |
| `HAL_Delay` 卡住 | SysTick 被 FreeRTOS 接管，HAL 时基没改 |
| 队列/信号量偶发失败 | 创建失败没检查；超时太短；中断里用了非 FromISR |
| 低功耗进不去 | tick 中断持续唤醒；需要 tickless idle + 合适唤醒源 |

## 4. 低功耗（Sleep / Stop / Standby）

### 4.1 模式与代价

| 模式 | 内核 | 时钟 | RAM | 唤醒 | 典型用途 |
|---|---|---|---|---|---|
| Run | 跑 | 全开 | 保留 | — | 正常工作 |
| Sleep | 停 | 外设继续 | 保留 | 任意中断 | 等事件（ms 级） |
| Stop | 停 | 大部分停（HSI/HSE/PLL 停） | 保留 | EXTI/RTC/LPTIM/LPUART 等 | 秒级待机 |
| Standby | 断电 | 全停 | 丢失（备份域保留） | WKUP 引脚 / RTC | 长时间待机 |

- 模式名与数量按系列：F4 = Sleep/Stop/Standby；L4 = Sleep/LP Sleep/Stop0-2/Standby/Shutdown；H7 = Sleep/Stop/Standby（还有 SMPS/LDO 选择）。**以对应型号 RM 的 PWR 章节为准**。

### 4.2 进入与恢复

- 进入：清唤醒标志 → 配唤醒源 → 关不需要的外设时钟 → 设 `SCB->SCR.SLEEPDEEP`（Stop/Standby）→ `__WFI()`。HAL 对应 `HAL_PWR_EnterSLEEPMode()` / `HAL_PWREx_EnterSTOPxMode()`（L4）/ `HAL_PWREx_EnterSTOPMode()`（H7）等。
- 恢复：Stop 唤醒后系统时钟默认回到 HSI，**必须重新配时钟树**（`SystemClock_Config()`）再恢复外设；UART 波特率、SPI/CAN 时序都依赖它。**恢复顺序（少一步就会偶发乱码）：重配时钟树 → 重新 `HAL_UART_Init`/`HAL_SPI_Init`/`HAL_FDCAN_Init`（BRR/分频按新时钟重算）→ 重开中断/DMA → 清 pending**；只改时钟不重新 init，外设还按旧 BRR 工作。
- 唤醒源要显式使能：EXTI 线（含 RTC alarm/wakeup、LPTIM、LPUART、USB wakeup）；`PWR->CR` 清 `CWUF`；RTC 要先解锁备份域写保护（`PWR->CR.DBP`）。
- WKUP 引脚极性用 `HAL_PWREx_EnableWakeUpPin()`（系列不同）配置。

### 4.3 省电细节

- 不用的 GPIO 设 **Analog**（最低漏电）或输出固定电平；**浮空输入最费电**（输入缓冲器来回翻转）。改引脚时别整写 `MODER` 波及 SWD/晶振脚（坑 #114/#115）。
- 关外设时钟：`__HAL_RCC_xxx_CLK_DISABLE()`；不用的外设连时钟都不给。
- 调试器连着时功耗测不准（SWD 保持调试域供电/时钟）；测 µA 级要断开调试器、独立供电、串电流表。
- 电流预算：`I_avg = Σ(I_state × t_state) / T`。例：Stop2 2 µA 待机 99%，1% 时间 10 mA 工作 → 2 µA + 100 µA ≈ 102 µA。电池寿命 `h = 容量mAh / I_avg(mA)`。
- 电池电量阈值按电芯类型定：单节锂电可参考 3.7V/3.4V/3.2V 分档，**别照抄到别的化学体系**。
- VBAT/备份域：RTC 与备份寄存器走 VBAT；主电掉后仍计时（接电池时）。
- **RTOS + 低功耗**：1 kHz tick 会持续唤醒，进不了深睡；用 tickless idle（`configUSE_TICKLESS_IDLE`）并在进入前停掉 SysTick，唤醒后由 RTC/LPTIM 补 tick。

### 4.4 常见坑

| 现象 | 根因 / 对策 |
|---|---|
| 进 Stop 后电流仍 mA 级 | 未用引脚浮空；外设时钟没关；调试器连着 |
| 唤醒后串口乱码/外设不工作 | 时钟回到 HSI，没重配时钟树；外设要重新初始化 |
| 进不去低功耗 | SysTick/任意中断一直唤醒；`__WFI` 前有 pending 中断 |
| RTC 不走/唤醒不准 | LSE 未起振（负载电容/起振时间）；LSI 精度差（±5%），别拿 LSI 做长期计时 |
| 看门狗在低功耗里复位 | IWDG 由 LSI 驱动，Stop 下继续计数；定期唤醒喂狗，或进低功耗前按策略处理 |
| 唤醒延迟大 | 时钟恢复时间（HSE/PLL 重启）；数据手册有 wakeup time 表 |

## 5. 内存、Flash 与代码体积

### 5.1 段与布局

- `.text/.rodata/.data/.bss`；`.noinit` 要自己在链接脚本里保留（黑匣子、上电阶段标记用）。
- `.data` 初值存 Flash、启动时拷到 RAM；`.bss` 清零；栈顶符号 `_estack`。
- H7 的 RAM 分区（DTCM/ITCM/AXI/D2/D3）访问速度与外设可达性不同：**DTCM 最快但不能被 DMA 访问**；ITCM 只能放代码。
- F4 的 CCM RAM 只能 CPU 访问，不能 DMA。
- 链接脚本的 `_Min_Stack_Size` / `_Min_Heap_Size` 要留够；用 `arm-none-eabi-size` 和 map 看余量，RAM 用到 80% 就要警惕。

### 5.2 栈与堆

- 栈溢出是高优先级排查项：栈涂色（启动时把栈区填 `0xDEADBEEF`，运行后扫未用区）、FreeRTOS 水位、MPU 栈保护。
- 大数组/大结构体**不要放栈**：改 `static`/全局（坑 #125）。
- 避免动态分配：malloc 的碎片与失败在嵌入式里不可控；必须用时用固定大小内存池，并处理 NULL。
- `printf` 很占栈与 Flash：重定向到串口/RTT 时用轻量实现，且注意中断里不可重入。

### 5.3 代码体积

- 编译：`-Os`、`-ffunction-sections -fdata-sections`、`-Wl,--gc-sections`；C++ 加 `-fno-exceptions -fno-rtti`；能不用 `printf`/软浮点就不用。
- `-flto` 能再削一截，但和 `--gc-sections`/调试信息配合要验证（map 里确认符号没被误删）。
- 常量表加 `const` 进 Flash；合并重复字符串；避免把大表放 RAM。
- 看 map 的三户：库函数（printf/浮点/libc）、字库/图片、初始化表。`arm-none-eabi-nm --size-sort -S build/xxx.elf | tail -30` 一眼看谁大。
- `-Wl,--print-memory-usage` 或 `size -A` 进 CI，超预算让构建失败。

### 5.4 Flash 与参数存储

- 擦除粒度是扇区/页（**不是字节**）；写之前必须擦。擦除期间取指可能停顿（H7 双 bank 可边擦边跑）。
- H7 的 Flash 写入是 **32 字节 flashword**（坑 #45）；F4/G4 是 32 位/双字。HAL 的 `HAL_FLASH_Program` 类型要对。
- 参数存储：双备份 + CRC + 版本号 + "尾部追加不参与 CRC"（PRACTICES §3）；写失败/掉电要能回退旧值。
- CRC 不能把 crc 字段自己算进去；写完必须回读 memcmp（PRACTICES §3 有完整清单）。
- 擦大扇区可能超过 IWDG 超时：边擦边喂狗或分块写。
- EEPROM 模拟用两个扇区轮换（AN3969/AN2594 思路），别在同一页反复擦写。

### 5.5 性能

- M7 开 I-Cache/D-Cache 能显著提速，但会引入 DMA 一致性问题（§1.2）。
- 热代码放 ITCM、热数据放 DTCM（H7）前先量：用 DWT 打点，不凭感觉。
- 中断延迟：关中断时间要短；`taskENTER_CRITICAL` 里别做长事。
- 提频要看 Flash 等待周期与电压档位，顺序错了会锁死调试口（SKILL「边改边测试 §3」有完整流程）。
- 浮点：M4F/M7 有硬件 FPU（H7 还带双精度），M0/M0+ 只有软浮点。RTOS 任务里用浮点要确认 port 保存浮点上下文（CM4F/CM7 port 的 `portTASK_USES_FLOATING_POINT()` 一类配置），否则任务切换时 FPU 寄存器会丢。

## 6. 通信协议（UART / I2C / SPI / CAN）

### 6.1 选型

| 总线 | 线 | 速率（量级） | 距离 | 多主 | 典型用途 |
|---|---|---|---|---|---|
| UART | TX/RX(+GND) | 9.6 k~12 M | 短（RS485 可延长） | 否 | 日志、Modbus、上位机 |
| I2C | SCL/SDA | 100 k/400 k/1 M | 板内几十 cm | 是 | 传感器、EEPROM、触摸 |
| SPI | SCK/MOSI/MISO/CS | 数 M~数十 M | 板内 | 否（多从靠 CS） | 屏、Flash、ADC |
| CAN | CANH/CANL | 125 k~1 M（经典）/更高（FD） | 数十~数百 m | 是 | 电机、车载、多节点 |

### 6.2 UART

- 波特率误差：8N1 下总误差控制在 **<2%~3%**（接收端过采样，累计到停止位不越界）；HSE 晶振比 HSI 稳，HSI 内部 RC 有 ±1% 起、宽温更差。
- 中断收：`RXNE` 读 `DR` 清；`ORE` 溢出会连锁，先读 `SR` 再读 `DR` 清，并**单独计数上报**（ORE 计数是判"软件来不及收"的关键证据）。
- DMA 收：新版 HAL 用 `HAL_UARTEx_ReceiveToIdle_DMA()`（空闲中断切帧）；老 HAL 用 `HAL_UART_Receive_DMA` + `HAL_UARTEx_RxEventCallback`。
- 半双工 RS485：DE 由 MCU 控制，**发完最后一位才放开**（等 `TC` 而不是 `TXE`，或按波特率算延时），否则吃掉尾字节（坑 #60）。
- 帧协议：帧头 + 长度 + 载荷 + CRC + 序号；不定长协议按长度字段收满再解析，别只靠静默间隔（PRACTICES §2 有 USB-485 实测）。

### 6.3 I2C

- 开漏 + 上拉：100 kHz 用 4.7 kΩ、400 kHz 用 2.2 kΩ 量级（按总线电容与上升时间算，标准/快速模式总线电容约 ≤400 pF）。
- 时序参数：老外设用 `CCR/TRISE`（F4），新外设用 `TIMINGR`；用 Cube 算，别手算错。
- 从机可能**时钟拉伸**（拉低 SCL）；HAL 超时后 handle 可能停在 `BUSY/LOCKED`（坑 #110）：**一次失败就 DeInit + 重新 Init**，并做 9 个 SCL 脉冲的总线恢复。
- 读寄存器套路：写寄存器地址（不发 STOP）→ 重复起始 → 读；`HAL_I2C_Mem_Read` 封装了它。
- 7 位地址（左移 1 位 + R/W）；地址扫描用 `HAL_I2C_IsDeviceReady`。
- 常见现象：全 ACK 但读数不变 → 读后没清/没推进（坑 #82/#83）；总线被拉死 → 先量 SCL/SDA 电平再恢复。

### 6.4 SPI

- 四个模式（CPOL/CPHA）必须与从机手册一致；模式错通常表现为"全 0/全 FF 或整体移位"。
- NSS：软件 CS（GPIO）最灵活；硬件 NSS 多从场景容易出错。CS 建立/保持时间看从机手册。
- 只写不读的屏用 1LINE 半双工，省一根 MISO 脚（SKILL「边改边测试 §0」）。
- DMA：TX/RX 同时开；H7 注意 §1.2 的 cache/DTCM；DMA 完成走中断回调，不要逐行轮询等待（references/lvgl-on-mcu.md 有 160 ms/屏的实测）。
- 时钟上限由从机与走线决定，不是 MCU 的极限；长线先降速再查。

### 6.5 CAN / FDCAN

- 位时序：`tq = 1 / (f_APB1 / BRP)`；位时间 = SYNC(1) + BS1 + BS2；采样点常用 **87.5%**；SJW 取 1~4 tq。
- 同一总线所有节点的波特率与采样点必须一致；终端电阻 **120 Ω 两端**（短线是否加见 PRACTICES §8）。
- 错误计数：TEC/REC；error-passive（TEC>127）、Bus-Off（TEC>255）。**对端不在时不会 Bus-Off**（只到 error-passive），要自己用 EP 位判（PRACTICES §5）。
- FDCAN（H7/G4 等）：消息 RAM 元素数量必须显式配置，否则 FIFO 长度 0（坑 #97）；过滤器与经典 CAN 不同。
- 回环自测：先做内部回环证明外设本身能收发，再查收发器与线（references/bus-loopback-bringup.md）。

### 6.6 协议层通用

- 每条命令要有超时、重试上限、失败计数；"发出即出队"会静默丢命令（坑 #81）。
- 校验用 CRC 而不是简单累加和；CRC 参数（多项式/初值/反射/异或）与对端必须一致，先跑标准测试向量。
- 状态机：每条命令的合法状态写死；非法状态返回明确错误码，不静默忽略。
- 观测：字节数/帧数/CRC 错/ORE/超时各自独立计数，能远程读回（PRACTICES §5）。

### 6.7 双 MCU（主控 + 无线/协处理器）

主控（STM32/AT32）管调试与业务，另有一颗 ESP32 之类做无线桥时，ESP 侧的构建/烧录**不在本技能命令覆盖内**，但可以把流程固定成脚本（DayLink 项目实测）：

- **ESP-IDF 构建**：先设 `IDF_TOOLS_PATH` 再调 `export.bat`。HOME 被别的软件改到别的盘（本机 Cadence 把 HOME 设到 `D:\CadenceSPB_Data`）时，不设它会去找不存在的 venv，报"找不到 Python 环境"。
- **经主控 UART 给 ESP 刷镜像（stubstream）**：主控先刷一版"透传/烧录"固件 → 主机跑 esptool 走主控的串口 → 主控再刷回业务固件。整条链 1~2 分钟，适合自动化与自测，但**不要放进"改一行就烧"的内循环**。
- **合并镜像**用 `esptool merge_bin`（或项目脚本）；分区表与偏移定下后别再漂。
- **观测要分开**：主控看 SWD（本技能）；ESP 看 UART 日志或它的 ROM 下载口。一台调试器同时看两颗核的前提是它们共享同一 JTAG 链（本场景不是）。

## 7. 可靠性与故障处理

### 7.1 看门狗

- IWDG：LSI 驱动（约 32 kHz，±5%），预分频 /4~/256，12 位重装值；最长约 **32.8 s**（32 kHz / 256 / 4095）。LSI 不准，超时按最坏情况留余量。
- WWDG：APB 时钟驱动，窗口式（喂早了复位），适合"必须在窗口内喂"的场景。
- 喂狗位置放**主循环或独立低优先级任务**；不要只放在定时器中断里（中断活着不代表主循环活着）。
- 调试冻结：`__HAL_DBGMCU_FREEZE_IWDG()` / `DBGMCU_APB1_FZ`，否则断点一停就复位（坑 #59）。
- 长初始化/擦 Flash 要显式 `kick()`，或按策略临时处理，并留兜底。

### 7.2 复位与启动

- 复位原因：`__HAL_RCC_GET_FLAG(RCC_FLAG_xxxRST)`（POR/PIN/IWDG/WWDG/SFT/LPWR/OBL），启动时记录后 `__HAL_RCC_CLEAR_RESET_FLAGS()`。
- 启动阶段标记：`.noinit` 里写 `g_boot_stage`，死机/复位后能读出停在哪一步（SKILL「边改边测试 §3」）。
- 备份域：RTC/备份寄存器在复位后保留，是"跨复位记录"的好位置（VBAT 供电时掉电也保留）。

### 7.3 异常

- HardFault/MemManage/BusFault/UsageFault 必须记录现场（栈帧 + CFSR/HFSR/MMFAR/BFAR），不能只有 `while(1)`（坑 #32；`init-fault` 生成模板）。
- CFSR 位解码：`IACCVIOL`/`DACCVIOL`/`MUNSTKERR`/`MSTKERR`/`UNSTKERR`/`IMPRECISERR`/`PRECISERR`/`IBUSERR`/`UNDEFINSTR`/`INVSTATE`/`INVPC`/`NOCP`/`UNALIGNED`/`DIVBYZERO`。
- `MMFAR/BFAR` 非 0 = 非法地址；`IMPRECISERR` 常与写缓冲/DMA 有关（BFAR 不可靠）。
- 复位前先取证据（SKILL 铁律 §12）；fault 处理里少做事，能写 RTT/黑匣子就写，写不了就静默复位并留计数。

### 7.4 其他可靠性

- 电源：BOR 级别、PVD 欠压中断、掉电保存（写 flash 前留足电容时间）。
- 上电时序：先安全默认态（使能脚拉低、输出高阻），再初始化（PITFALLS #55/#68/#69）。
- 断言：`configASSERT` 与自定义 `APP_ASSERT` 在 release 里也要留"记录 + 安全停"的路径，不能编译掉就完事。
- 版本/参数：固件版本、参数 CRC、标定数据版本都要能读出来；升级/回滚要有明确路径。
- 自检：上电自检外设/传感器/总线，把结果放进状态寄存器/探针帧（PRACTICES §4）。

## 8. 上车核对清单（新芯片 / 新外设 / 新板）

1. 时钟源与目标频率（HSE/HSI/PLL、Flash 等待周期、电压档位）。
2. 引脚 AF 与网表逐脚核对（`scripts/netlist_pins.py`），特别是调试脚/晶振脚/BOOT 脚。
3. 供电域与电平（3V3/5V、模拟/数字、上下拉、最大灌/拉电流）。
4. 外设时钟使能与复位状态；DMA 通道/请求映射与可达内存区。
5. 中断优先级规划（尤其 FreeRTOS 的 `configMAX_SYSCALL_INTERRUPT_PRIORITY`）。
6. 低功耗影响（唤醒源、时钟恢复、调试器）。
7. 看门狗与复位原因记录。
8. 观测通道（串口/RTT/黑匣子/计数）在**产品路径**上初始化（坑 #105）。
9. 验收判据：可断言的数值/波形/帧，不是"看起来正常"。
10. 失败路径：超时、重试、错误码、日志；先设计失败，再设计成功。

### 8.1 交付前代码级检查（实现完怎么验）

- `-Wall -Wextra` 不新增警告；有条件就 `-Werror` 或跑一遍 `cppcheck`，别把警告当噪音。
- 所有寄存器位域对照手册逐位核对（坑 #112）；**回读值不能当"输出正确"的证据**（坑 #113）。
- 栈：`uxTaskGetStackHighWaterMark` / 栈涂色，留 ≥25% 余量；大缓冲不在栈上（坑 #125）。
- ISR 延迟：用 DWT 打点量最长关中断/ISR 时间，和时序预算对比；确认最坏负载下不丢节拍。
- 时序：用逻辑分析仪/示波器验 I2C 时钟、SPI 模式、RS485 DE、CAN 位时序；软件读回不能替代。
- 资源账单：Flash/RAM 用 `size`/map 核对，功耗按各状态占空比估算，两者写进交付说明。

---

> 来源与取舍：本手册融合自公开的 MIT 许可嵌入式技能参考（RTOS / 裸机 / 功耗 / 通信 / 内存五份）与一套 MCP 调试工具的调试方法，并按 STM32 手册与本技能的实战结论校正（例如 IWDG 预分频按手册取值、RTC 长期计时用 LSE 而不是未校准 LSI）。与工具/命令相关的判据以 `SKILL.md`、`PROBES.md`、`PITFALLS.md` 为准；系列差异以对应型号 RM/数据手册为准。
