# 从第一版代码建立诊断，发布时可关闭

适用于新增模块、最小工程、bring-up 和改造缺少观测通道的工程。复用已有可靠日志设施，
否则建立很小的 `diag` 接口；不要求为了日志引入大型框架。通道选择与集成见 `OBSERVE.md`。

## 1. 默认开发构建开日志

- **启动**：固件版本/构建标识、芯片/板卡、复位原因（在清标志前采集）、时钟与当前启动阶段。
- **每个模块初始化**：开始、关键配置摘要、成功或失败。失败至少含模块/外设实例、步骤、
  返回值/错误码和 `__FILE__`/`__LINE__` 或可定位的稳定事件号。异步操作同时记录启动和实际完成/错误。
- **运行**：低频心跳、状态切换、收发/完成/错误/超时/恢复计数。高频数据限频、汇总或先记 RAM 后输出。
- **异常**：`Error_Handler`、断言、HAL 错误回调和对应内核支持的故障处理路径要留下位置和现场。
  在通用 `Error_Handler()` 丢失调用位置前记录，不能所有失败最终只有同一个“Error”。

例如（格式可随工程调整）：

```text
[BOOT] build=a1b2c3 reset=POR stage=clock
[INIT] module=SPI1 step=HAL_SPI_Init status=OK sck_hz=10000000
[ERR] module=UART2 step=rx_start status=HAL_BUSY code=0x20 site=bsp_uart.c:87
[HB] seq=18 tick_ms=18000 rx=120 tx=120 timeout=1 recover=1 log_drop=0
```

日志要能回答“到了哪一步、哪个外设、哪次操作失败”，同时区分配置值和实测值。
校验失败、重试耗尽要明确给出失败结论，不能只靠“继续打印心跳”判功能正常。

## 2. 通道未就绪也能定位

时钟配置可能早于 UART；RTT 也依赖可访问 RAM、目标侧代码和主机连接。
在初始化开始前就准备可用的 RAM 阶段标记/首错记录，通道就绪后补报。
需要跨复位保留时才使用按链接脚本配置的 `.noinit` 记录，带有效标识并处理冷上电初值。
不能为了打出错误日志，继续等待一个依赖已失效时钟/IRQ 的串口或 `HAL_GetTick()` 超时。

日志路径要有容量和耗时上限：RTT 使用合适的非阻塞模式；UART 用有界队列/DMA 等已有实现，
满时计丢弃次数。ISR/控制环只记录轻量事件，格式化和输出移到可调度上下文。
HardFault 先保存最小现场，输出仅作有界的尽力尝试；不依赖可能损坏的堆、锁或外设。
RTT 缓冲满时保留/丢弃行为取决于配置，不能保证晚连接还能取到所有开机日志。

错误处示意（沿用实际项目类型/API）：

```c
HAL_StatusTypeDef status = HAL_UART_Receive_IT(&huart2, rx_buf, sizeof rx_buf);
if (status != HAL_OK) {
    DIAG_ERROR("UART2", "rx_start", status, HAL_UART_GetError(&huart2));
    /* 按业务策略返回失败或进入安全态；日志开关不改变这个分支。 */
}
```

## 3. 发布开关：不必逐条手删

使用工程已有开关，或新增 `APP_DIAG_ENABLE`/日志级别控制；开发默认开启，发布可以关闭详细日志。
示意接口：

```c
#ifndef APP_DIAG_ENABLE
#define APP_DIAG_ENABLE 1
#endif

#if APP_DIAG_ENABLE
#define DIAG_ERROR(module, step, status, code) \
    diag_error((module), (step), (status), (code), __FILE__, __LINE__)
#else
#define DIAG_ERROR(...) ((void)0)
#endif
```

`diag_error` 由实际日志后端实现。**业务调用和必要状态更新不能放进日志宏的参数中**，否则发布关闭
日志会把行为一起去掉；先执行调用、保存结果，再记录。`NDEBUG`、优化等级和诊断开关分别设置，
不能假设选了 Release 就自动去掉自定义日志。

关闭详细日志时保留业务错误检查、超时、故障安全态和恢复逻辑；是否保留最小错误码/现场记录按
产品需求决定。临时测试命令、输入注入和调试写接口也按发布配置关闭。
开发/发布两种配置都编译，并在具备硬件时复测关键路径；没有硬件就明确仅完成构建验证。
