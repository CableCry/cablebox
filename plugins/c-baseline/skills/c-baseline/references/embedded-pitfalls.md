# Embedded pitfalls (STM32, FreeRTOS, CAN)

Sources: ST AN4839 (L1 cache on STM32F7/H7), the ST community article on MPU cache strategies, Microchip TB3195, FreeRTOS docs (mutexes, stack overflow checking, customization), CubeMX community threads, the DBC encoding guides from dbcutility and MathWorks, the Power of 10, MISRA C, and BARR-C.

## 1. CubeMX-generated code

What goes wrong: an agent edits `main.c`, `stm32xxxx_it.c` or `freertos.c` outside the markers. The edit works until someone clicks Generate, and then it is silently gone.

Do this:
- Write only between `/* USER CODE BEGIN <name> */` and `/* USER CODE END <name> */`. You cannot invent new sections: CubeMX only keeps the names it generated.
- Keep generated files thin. Call into your own modules from those blocks:

```c
/* USER CODE BEGIN 2 */
app_init();
/* USER CODE END 2 */

/* USER CODE BEGIN WHILE */
while (1)
{
  app_poll();
  /* USER CODE END WHILE */
  /* USER CODE BEGIN 3 */
}
/* USER CODE END 3 */
```

- Change clocks, pins, DMA and NVIC priorities in the `.ioc`, then regenerate. Diff after regenerating and make sure nothing of yours moved.
- HAL callbacks (`HAL_CAN_RxFifo0MsgPendingCallback`, `HAL_UART_RxCpltCallback`) are weak functions. Override them in your own `.c` file, not in the generated one.

## 2. ISRs and `volatile`

- Make every variable written in an ISR and read elsewhere (or the reverse) `volatile`. Without it the main loop can spin forever on a cached copy.
- `volatile` does not make an operation atomic. A 64-bit counter, a struct, or `flags |= X` touched by both sides needs a critical section:

```c
taskENTER_CRITICAL();
snapshot = g_wheel_ticks;
g_wheel_ticks = 0U;
taskEXIT_CRITICAL();
```

  Inside an ISR, use `UBaseType_t s = taskENTER_CRITICAL_FROM_ISR(); ... taskEXIT_CRITICAL_FROM_ISR(s);`. On bare metal without an RTOS, save PRIMASK, `__disable_irq()`, then restore. Never call `__enable_irq()` unconditionally, because it breaks nesting.
- An ISR clears its flag, grabs the data, posts it with `xQueueSendFromISR`, `xStreamBufferSendFromISR` or `vTaskNotifyGiveFromISR`, and calls `portYIELD_FROM_ISR(woken)`. Decoding, filtering and logging happen in a task.
- Never call any of these from an ISR: `HAL_Delay` (it hangs if SysTick can't preempt), `printf`, blocking HAL calls (`HAL_UART_Transmit`), mutexes, `malloc`, or any non-`FromISR` FreeRTOS call.
- NVIC priorities: on Cortex-M a lower number means more urgent. An ISR that calls FreeRTOS must have a priority number ≥ `configLIBRARY_MAX_SYSCALL_INTERRUPT_PRIORITY`. Leave `configASSERT` enabled in debug builds: it catches this.

## 3. FreeRTOS

- **Priority inversion**: protect shared peripherals (SPI bus, I2C, log UART) with a mutex (`xSemaphoreCreateMutexStatic`), not a binary semaphore. Only mutexes inherit priority. Inheritance limits inversion but doesn't remove it, so hold mutexes briefly and never across a blocking HAL call with a long timeout.
- **Stack sizing**: `xTaskCreate(..., usStackDepth, ...)` counts words (4 bytes on Cortex-M). CMSIS-RTOS2 `osThreadAttr_t.stack_size` counts bytes. To size a stack: build with `-fstack-usage`, add the deepest call chain of the task, add margin for ISRs and FPU context, then confirm on target with `uxTaskGetStackHighWaterMark` after exercising every path. Keep 25 % or more headroom.
- Set `configCHECK_FOR_STACK_OVERFLOW 2` and implement `vApplicationStackOverflowHook` (log, then safe state) in development builds. Method 2 checks the last 16 bytes of the stack pattern on each switch. It catches most overflows, but not all.
- Use static allocation: `configSUPPORT_STATIC_ALLOCATION 1`, `xTaskCreateStatic` and `xQueueCreateStatic`. If the project uses heap_4 for the CubeMX-generated objects, create everything before `osKernelStart()` and check `xPortGetMinimumEverFreeHeapSize()`.
- Don't block forever on a queue that a fault can starve. Prefer a timeout of a few periods, and treat the timeout as a fault (stale sensor data → safe value).
- `vTaskDelay` drifts, so use `vTaskDelayUntil` (or `xTaskDelayUntil`) for periodic control and CAN transmit loops.

## 4. HAL timeouts and error handling

- Pass a bounded timeout to blocking HAL calls: bytes × bit time × 10 bits + margin, in ms. `HAL_MAX_DELAY` means a disconnected sensor hangs the task until the watchdog bites.
- Check every `HAL_StatusTypeDef`. `HAL_BUSY` means another context owns the peripheral (a design bug), `HAL_TIMEOUT` means a bus or hardware fault, and `HAL_ERROR` means read the `ErrorCode`.
- Prefer interrupt or DMA HAL APIs plus a completion notification over polling in tasks.
- `Error_Handler()` must drive outputs to their safe state before it spins or resets. Do not leave the generated `__disable_irq(); while (1) {}` in a shipped build.

## 5. DMA and cache coherency (Cortex-M7: F7, H7)

The D-cache uses 32-byte lines. The DMA reads and writes RAM, and the CPU reads and writes the cache.
- **TX** (CPU writes, DMA reads): call `SCB_CleanDCache_by_Addr(buf, len)` before you start the DMA.
- **RX** (DMA writes, CPU reads): call `SCB_InvalidateDCache_by_Addr(buf, len)` in the completion callback, before reading.
- Buffers must be `__attribute__((aligned(32)))` and sized in multiples of 32. Otherwise an invalidate also throws away the neighbouring variables in the same line.
- Alternative: place DMA buffers in a non-cacheable MPU region (or a write-through one for TX-only) with a linker section. That is simpler and safer for small buffers.
- On H7, check that the buffer is in RAM the DMA can reach. DTCM is not reachable by DMA1 and DMA2.
- On F4 and other M4 parts there is no D-cache, so none of this applies. Check the core before adding cache maintenance.

## 6. Integer promotion and bit manipulation

```c
uint8_t b = 0x80U;
uint32_t bad  = b << 24;
uint32_t good = (uint32_t)b << 24;
uint8_t inv   = (uint8_t)~b;
```

`b << 24` promotes `b` to `int`, and 0x80 << 24 overflows a 32-bit signed int, which is UB. `~b` is an `int` (0xFFFFFF7F), so cast it back. Compare `uint16_t` values only after you know they won't be promoted to a signed type in a subtraction: `(uint16_t)(now - then)` is the correct wrap-safe tick difference.

## 7. CAN frames and endianness

- Never overlay a struct on `RxData[8]`. Layout, padding, bitfield order and endianness are all implementation-defined.
- Decode exactly what the DBC says: start bit, length, byte order (`@1` is Intel and little-endian, `@0` is Motorola and big-endian), sign (`+` or `-`), then physical = raw × factor + offset.
- Helper shapes to keep:

```c
static inline uint16_t get_u16_le(const uint8_t *p) { return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8)); }
static inline uint16_t get_u16_be(const uint8_t *p) { return (uint16_t)(((uint16_t)p[0] << 8) | (uint16_t)p[1]); }
static inline int16_t sign_extend16(uint16_t raw, unsigned bits) { uint16_t m = (uint16_t)(1U << (bits - 1U)); return (int16_t)((raw ^ m) - m); }
```

- Check the DLC before reading bytes, and range-check decoded values.
- Treat a missing message as a fault. Keep a per-message timestamp and declare it stale after N periods.
- Prefer generating the codec from the DBC (for example cantools' C code generator) and unit-test it against frames captured from the car.
- Configure bxCAN or FDCAN filters explicitly. With no filter configured, the peripheral may receive nothing.

## 8. Watchdogs

- Start the IWDG early in `main` (it can't be stopped once started) with a timeout longer than the slowest legitimate loop.
- Feed it from a single supervisor task that checks a liveness bit from every critical task. Feed only when all bits are set, then clear them.
- Never feed it from SysTick, a timer ISR or a HAL callback. Those keep running while the tasks are deadlocked.
- On reset, read `RCC->CSR` (or `__HAL_RCC_GET_FLAG(RCC_FLAG_IWDGRST)`), log the cause, and clear the flags.

## 9. Dynamic memory and recursion

- No `malloc` or `free` after the scheduler starts (Power of 10 rule 3, MISRA 21.3). Use static buffers, fixed-block pools, and FreeRTOS static creation.
- No recursion in firmware (MISRA 17.2), because stack depth must be bounded. `clang-tidy misc-no-recursion` checks this.
- Bound every loop: `for (uint32_t i = 0U; i < MAX_RETRIES && !done; i++)`. Use a timeout based on `HAL_GetTick()` for hardware waits.

## 10. Hard fault triage checklist

1. Read the CFSR/HFSR/MMFAR/BFAR registers and the stacked PC from the fault handler.
2. If the stacked PC is inside the stack-overflow pattern or has a weird SP: check the stack size (section 3).
3. Imprecise bus fault: suspect a bad DMA address or a write through a dangling pointer.
4. Unaligned usage fault on M0: suspect a packed struct or a cast of a byte buffer.
5. Fault right after enabling an interrupt: the handler is missing (it hits `Default_Handler`), or the priority conflicts with FreeRTOS.
