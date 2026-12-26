---
name: c-baseline
description: "Rules for writing, reviewing and debugging C, including firmware: STM32 HAL and CubeMX, FreeRTOS, interrupts, DMA, CAN, warning flags, sanitizers and host unit tests. Use it before changing a .c file, a C header or C build flags, and when chasing a hard fault, stack overflow, memory corruption or compiler warning, even for a quick fix."
---

# C baseline

Write C as if a static analyzer, a sanitizer and a safety reviewer will read every line, because they will. Each rule below comes with the reason for it. Sources: SEI CERT C, MISRA C:2025, BARR-C:2018, NASA/JPL Power of 10, the Linux kernel's `deprecated.rst`, and the OpenSSF compiler hardening guide.

## When to read the references

- `references/warnings-and-tools.md`: before you edit compiler flags, add a target, set up clang-tidy or cppcheck, or when the build produces warnings you are tempted to silence.
- `references/embedded-pitfalls.md`: before you touch an ISR, a FreeRTOS task, DMA, CAN encode or decode, a watchdog, or any CubeMX-generated file, and whenever you debug a hard fault or a hang on target.
- `references/testing-on-host.md`: before you write or run unit tests for C logic, or when you need to prove a fix without hardware.

## First, look at the project

1. Find the build: `CMakeLists.txt`, `Makefile`, `.ioc` (CubeMX), `platformio.ini`, `compile_commands.json`. Use its flags and C standard. Do not assume them. *Why: C23 features fail on a gnu11 firmware build.*
2. Classify every file as generated, vendor or owned. Vendor code is `Drivers/`, `Middlewares/` and `third_party/`. Generated code is CubeMX `Core/` files with `USER CODE` markers. *Why: edits to vendor code get lost on upgrade, and edits outside USER CODE get lost on regeneration.*
3. Run the existing build and tests before you change anything, and record the warning count. *Why: you must prove you added no new warnings.*

## Memory and bounds

- Pass a buffer together with its length (`uint8_t *buf, size_t len`) and check the length before every write. *Why: CERT ARR30-C and STR31-C. Unchecked writes are the most common C vulnerability.*
- Never use `gets`, `strcpy`, `strcat`, `sprintf` or `vsprintf`. Use `snprintf` and check that its return value is `>= 0` and `< size`. *Why: they have no bound. The Linux kernel and Microsoft SDL ban them.*
- Don't use `strncpy` for C strings: it may leave the result unterminated. Use `snprintf(dst, n, "%s", src)` or a project copy helper that always terminates. *Why: the kernel removed strncpy for exactly this.*
- Use `sizeof` on the object, not the type: `memcpy(dst, src, sizeof *dst)`. *Why: it stays correct when the type changes.*
- Size arrays with named constants and derive counts with `sizeof arr / sizeof arr[0]`, wrapped in an `ARRAY_LEN` macro. *Why: no duplicated magic lengths drifting apart.*
- No VLAs and no `alloca`. Use fixed-size buffers with a checked maximum. *Why: unbounded stack growth, and they are banned by MISRA 18.8 and the kernel.*
- Use flexible array members (`T items[];`), never `[0]` or `[1]` trailing arrays. *Why: sizeof and the bounds checkers get them right.*
- Check `count * size` for overflow before allocating (`ckd_mul` or `__builtin_mul_overflow`). *Why: a wrapped size gives a small buffer and then a heap overflow.*
- Set a pointer to `NULL` (or `nullptr` in C23) right after `free`, and own every allocation in exactly one place. *Why: it stops double frees and use-after-free.*
- Initialize every local at its declaration. Use `= {0}`, or `= {}` in C23, for structs. *Why: CERT EXP33-C. Reading uninitialized memory is UB and differs between debug and release builds.*
- Never cast a `uint8_t *` buffer to `uint32_t *` or to a struct pointer to parse it. Assemble the value byte by byte or use `memcpy`. *Why: alignment faults on Cortex-M0, plus strict-aliasing UB. CERT EXP36-C.*
- Declare data in the smallest scope, and make it `static` at file scope when it is not exported. *Why: Power of 10 rule 6. It cuts coupling and the surface for races.*

## Integers

- Use `<stdint.h>` fixed-width types for anything that maps to hardware, wire formats or file formats, and `size_t` for sizes and indexes. *Why: `int` and `long` widths differ between host and target.*
- Mark unsigned constants with `U` (`0x80U`, `1U << 31`). *Why: `1 << 31` overflows signed int, which is UB.*
- Cast a narrow operand to the result width before you shift: `(uint32_t)b[3] << 24`. *Why: integer promotion turns a `uint8_t` into a signed `int`, so shifting 0x80 by 24 is UB.*
- Remember that `~` and arithmetic on `uint8_t` or `uint16_t` produce `int`. Mask or cast the result back (`(uint8_t)~x`). *Why: `~(uint8_t)0xFF` is -256, not 0.*
- Check signed arithmetic that could overflow with `ckd_add`, `ckd_sub` and `ckd_mul` from `<stdckdint.h>` (C23) or `__builtin_*_overflow`. *Why: CERT INT32-C. Signed overflow is UB and the optimizer exploits it.*
- Don't mix signed and unsigned values in comparisons. Convert explicitly after a range check. *Why: `-1 < 0U` is false.*
- Check the divisor before `/` and `%`, and the shift count before `<<` and `>>` (it must be less than the width). *Why: CERT INT33-C and INT34-C. Both are UB.*
- Parse text with `strtol`, `strtoul` or `strtod`, then check `errno`, the end pointer and the range. Never use `atoi`, `atol` or `atof`. *Why: CERT ERR34-C and MISRA 21.7. ato\* functions can't report errors.*
- In firmware, use `float` and `f`-suffixed literals (`0.5f`) and call `sqrtf` rather than `sqrt`. *Why: Cortex-M4F has a single-precision FPU, so `double` is emulated in software. Enable `-Wdouble-promotion`.*
- Model physical units in fixed scaled integers or `float` with the unit in the name (`speed_kph_x10`). *Why: unit and scale bugs pass type checks.*

## Concurrency and ISRs

- Make every variable shared between an ISR and a task or the main loop `volatile`, and protect read-modify-write sequences with a critical section. *Why: `volatile` stops caching, but it does not make `x++` atomic.*
- Keep ISRs short. Clear the flag, capture the data, hand it off through a queue, a stream buffer or task notification, then return. *Why: long ISRs add latency for every lower-priority interrupt.*
- Never block in an ISR. That means no `HAL_Delay`, `osDelay`, `vTaskDelay`, mutex take, `printf`, polling HAL call or `HAL_MAX_DELAY` wait. *Why: SysTick may be masked, so the ISR deadlocks.*
- Call only `...FromISR` FreeRTOS APIs from ISRs and pass `xHigherPriorityTaskWoken` to `portYIELD_FROM_ISR`. *Why: the non-ISR APIs corrupt kernel state.*
- Give ISRs that call FreeRTOS a priority numerically at or above `configMAX_SYSCALL_INTERRUPT_PRIORITY`. *Why: a higher-urgency ISR calling the kernel trips `configASSERT` or corrupts state.*
- Use a mutex, not a binary semaphore, to protect a shared resource, and hold it only briefly. *Why: only mutexes have priority inheritance, and inheritance limits inversion without curing it.*
- Lock in one global order. Never take a mutex while holding a critical section. *Why: deadlock.*
- On the host, use C11 `<stdatomic.h>` or a mutex for shared data between threads. Never rely on `volatile` for that. *Why: CERT CON43-C. `volatile` gives no ordering between threads.*

## Error handling

- Check every non-void return value, especially `HAL_StatusTypeDef`, FreeRTOS `pdPASS` and `snprintf`. *Why: Power of 10 rule 7, MISRA 17.7 and CERT ERR33-C.*
- Mark your own fallible functions `[[nodiscard]]` (C23) or `__attribute__((warn_unused_result))`. *Why: the compiler then enforces the previous rule.*
- Return a status enum and pass outputs through out-parameters. Do not encode errors in magic return values. *Why: callers can't confuse a valid value with an error.*
- Give every HAL call a bounded timeout derived from the transfer size, and handle `HAL_TIMEOUT` and `HAL_ERROR` explicitly. *Why: `HAL_MAX_DELAY` turns a stuck bus into a hung device.*
- Use `goto` only for a single forward cleanup path (`goto fail;` that releases resources in reverse order). *Why: it is accepted kernel style. Anything else hurts analysis (BARR-C 1.7, Power of 10).*
- Never use `setjmp` or `longjmp`. *Why: MISRA 21.4. They skip cleanup and confuse analyzers.*
- Give every `switch` a `default`, and end each case with `break`, `return` or `[[fallthrough]];`. *Why: implicit fall-through is a classic bug class, and `-Wimplicit-fallthrough` enforces this.*
- Use `assert` or `configASSERT` for invariants that can never be false, and runtime checks with recovery for bad input. Asserts must have no side effects. *Why: Power of 10 rule 5. Asserts may compile out.*
- Never suppress a warning, either with `#pragma ... diagnostic ignored` or with `-Wno-*` in build files. Fix the code, or put vendor headers on `-isystem`. *Why: zero-warning builds only work if every warning is real.*

## Embedded specifics

- In CubeMX-generated files, write only between `/* USER CODE BEGIN x */` and `/* USER CODE END x */`. Put real logic in your own `App/` files and call it from those blocks. *Why: regeneration deletes everything else.*
- Change pins, clocks and peripheral settings in the `.ioc` file and regenerate. Do not hand-edit `MX_*_Init`. *Why: hand edits are overwritten and drift from the `.ioc`.*
- Never edit `Drivers/` or `Middlewares/`. Wrap them instead. *Why: the next CubeMX or HAL update loses your edits.*
- Allocate everything statically or at init: `xTaskCreateStatic`, `xQueueCreateStatic`, and fixed pools. No `malloc` or `free` once the scheduler runs. *Why: Power of 10 rule 3. Fragmentation and nondeterministic timing.*
- No recursion in firmware. Bound every loop with a maximum iteration count or a timeout. *Why: Power of 10 rules 1 and 2. Stack use and timing must be provable.*
- Size task stacks from measurement: `uxTaskGetStackHighWaterMark`, `-fstack-usage`, and `configCHECK_FOR_STACK_OVERFLOW 2`. Remember that `xTaskCreate` depth is in words while CMSIS-RTOS2 uses bytes. *Why: stack overflow is the most common cause of FreeRTOS corruption.*
- On Cortex-M7 (F7 and H7) with the D-cache on, clean the cache before a DMA transmit and invalidate it after a DMA receive, with 32-byte-aligned, 32-byte-multiple buffers, or place DMA buffers in a non-cacheable MPU region. *Why: otherwise the CPU and DMA see different data (ST AN4839).*
- Encode and decode CAN signals with explicit shifts that follow the DBC's byte order (`@1` is Intel and little-endian, `@0` is Motorola and big-endian), start bit, length, signedness, scale and offset. Never `memcpy` a struct onto a frame. *Why: struct layout and endianness are compiler- and target-specific.*
- Treat the DBC as the single source of truth. Generate or table-drive the codec, and unit-test it on the host against known frames. *Why: byte order and start-bit mistakes produce plausible but wrong values.*
- Feed the independent watchdog from one supervisor task, and only after every critical task has checked in. Never feed it from an ISR or a timer callback. *Why: a timer ISR keeps feeding the dog while the tasks are dead.*
- Every fault path must lead to a defined safe state: outputs off or at their safe value, and a fault code logged. *Why: a device that moves, heats or switches power must fail safe, not hang.*
- Access registers through the CMSIS or HAL `volatile` definitions, and read-modify-write them inside a critical section when an ISR also touches them. *Why: a lost update on a shared GPIO or timer register.*

## Build and warnings baseline

- Host builds: `-std=c23` (or the project's standard), `-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Wshadow -Wformat=2 -Wnull-dereference -Wcast-align -Wstrict-prototypes -Wmissing-prototypes -Wvla -Wimplicit-fallthrough -Wdouble-promotion -Wundef -Werror=implicit-function-declaration -Werror=incompatible-pointer-types -Werror=int-conversion -Werror=vla`, plus `-Werror` in CI. *Why: OpenSSF and Power of 10 rule 10. Most UB classes have a warning.*
- Firmware builds: match CubeMX's `-mcpu`, `-mfpu` and `-mfloat-abi`, and add `-fstack-usage -Wstack-usage=<budget> -Wdouble-promotion -Walloca -Wvla`. Apply `-Wconversion` to owned sources, and treat `Drivers/` and `Middlewares/` as `-isystem`. *Why: the strict flags on vendor code produce noise, not signal.*
- Run `clang-tidy` (bugprone, cert C, clang-analyzer, `misc-no-recursion` for firmware) and GCC `-fanalyzer` on a host build in CI. *Why: they find path-sensitive bugs the compiler misses.*
- Exact flag sets and the check list are in `references/warnings-and-tools.md`.

## Testing and verification

- Split logic from hardware. Pure functions (CAN codecs, filters, state machines, instruction decoders) go in files that include no HAL headers. *Why: they then build and run on the host.*
- Test that logic on the host with Unity and Ceedling (or CppUTest), and mock HAL through your own thin port headers, not vendor headers. *Why: fast feedback, no hardware needed, and CI runs it.*
- Run host tests under `-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer`, and add `-fsanitize=integer` when building with Clang. *Why: sanitizers turn silent UB into failing tests.*
- Write a failing test that reproduces each bug before you fix it. *Why: the fix is then proven and stays fixed.*
- Test boundaries: zero length, maximum length, `INT_MIN`, signal values at the edges of their range, a full queue, and timeouts. *Why: C bugs live at the edges.*
- For a CPU emulator, run an official conformance suite (riscv-tests or riscv-arch-test) in CI. *Why: instruction semantics have many edge cases (sign extension, shifts by register, division by zero).*
- On target, verify with a hardware-in-the-loop smoke test: flash, drive and observe CAN with a USB-CAN adapter and the DBC, and check message periods, timeouts and watchdog recovery. *Why: timing, DMA and cache bugs only show up on the real chip.*
- Report what you ran: the build command and warning count, the test command and result, the sanitizer and analyzer results, and say plainly what you could not run (for example, no hardware attached). *Why: "done" means proven.*
