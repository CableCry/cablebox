# Testing C on the host

Sources: the Ceedling 1.1 README, the Unity README, the CppUTest site, and the Clang ASan and UBSan docs.

## Architecture that makes host testing possible

```
App/
  can_codec.c/.h      pure: no HAL include, testable
  pedal_map.c/.h      pure
  ports/can_port.h    your interface: can_port_send(), can_port_now_ms()
Core/Src/
  can_port_stm32.c    implements can_port.h with HAL (target only)
test/
  test_can_codec.c
  test_pedal_map.c
  support/
```

- Logic modules include only `<stdint.h>`, `<stdbool.h>`, `<stddef.h>`, `<string.h>` and your own port headers.
- Mock `can_port.h`, never `stm32f4xx_hal.h`. Vendor headers pull in CMSIS register maps that don't compile on x86.
- Time comes from the port (`now_ms`), so tests can drive timeouts deterministically.

## Option A: Ceedling (Unity + CMock)

Install (needs Ruby): `gem install ceedling`. Create a project with `ceedling new fw_tests`, or put a `project.yml` at the repo root:

```yaml
:project:
  :build_root: build/test
  :test_file_prefix: test_
  :use_mocks: TRUE

:paths:
  :test:
    - test/**
  :source:
    - App/**
  :include:
    - App/**
    - App/ports

:defines:
  :test:
    - UNIT_TEST

:cmock:
  :mock_prefix: mock_
  :plugins:
    - :ignore
    - :callback
    - :return_thru_ptr

:flags:
  :test:
    :compile:
      :*:
        - -std=c17
        - -Wall
        - -Wextra
        - -Wconversion
        - -Wshadow
        - -Werror
        - -fsanitize=address,undefined
        - -fno-sanitize-recover=all
        - -fno-omit-frame-pointer
    :link:
      :*:
        - -fsanitize=address,undefined

:plugins:
  :enabled:
    - report_tests_pretty_stdout
    - gcov
```

Run `ceedling test:all`, `ceedling test:test_can_codec` or `ceedling gcov:all`.

### Example: CAN codec under test

`App/can_codec.h`

```c
#ifndef CAN_CODEC_H
#define CAN_CODEC_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    float wheel_speed_kph;
    int16_t steering_deci_deg;
} chassis_msg_t;

[[nodiscard]] bool chassis_decode(const uint8_t *data, uint8_t dlc, chassis_msg_t *out);
#endif
```

(Drop `[[nodiscard]]` and use `__attribute__((warn_unused_result))` if the target compiler is older than C23.)

`App/can_codec.c`

```c
#include "can_codec.h"
#include <stddef.h>

enum { CHASSIS_DLC = 4U };

static uint16_t get_u16_le(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

bool chassis_decode(const uint8_t *data, uint8_t dlc, chassis_msg_t *out)
{
    if ((data == NULL) || (out == NULL) || (dlc < CHASSIS_DLC)) {
        return false;
    }
    out->wheel_speed_kph = (float)get_u16_le(&data[0]) * 0.01f;
    out->steering_deci_deg = (int16_t)get_u16_le(&data[2]);
    return true;
}
```

`test/test_can_codec.c`

```c
#include "unity.h"
#include "can_codec.h"

void setUp(void) {}
void tearDown(void) {}

void test_decode_little_endian_speed(void)
{
    const uint8_t frame[4] = {0x10U, 0x27U, 0x00U, 0x00U};
    chassis_msg_t m = {0};
    TEST_ASSERT_TRUE(chassis_decode(frame, 4U, &m));
    TEST_ASSERT_FLOAT_WITHIN(0.001f, 100.0f, m.wheel_speed_kph);
}

void test_decode_negative_steering(void)
{
    const uint8_t frame[4] = {0x00U, 0x00U, 0x9CU, 0xFFU};
    chassis_msg_t m = {0};
    TEST_ASSERT_TRUE(chassis_decode(frame, 4U, &m));
    TEST_ASSERT_EQUAL_INT16(-100, m.steering_deci_deg);
}

void test_decode_rejects_short_dlc(void)
{
    const uint8_t frame[4] = {0};
    chassis_msg_t m = {0};
    TEST_ASSERT_FALSE(chassis_decode(frame, 3U, &m));
}
```

### Mocking a port with CMock

`App/ports/can_port.h` declares `bool can_port_send(uint32_t id, const uint8_t *data, uint8_t len);`. In the test, `#include "mock_can_port.h"` and set expectations:

```c
can_port_send_ExpectAndReturn(0x123U, expected_bytes, 8U, true);
TEST_ASSERT_TRUE(telemetry_publish(&state));
```

CMock verifies the call count and arguments at tearDown.

## Option B: plain CMake + Unity (no Ruby)

```cmake
cmake_minimum_required(VERSION 3.20)
project(fw_host_tests C)
include(FetchContent)
FetchContent_Declare(unity GIT_REPOSITORY https://github.com/ThrowTheSwitch/Unity.git GIT_TAG v2.6.1)
FetchContent_MakeAvailable(unity)
enable_testing()
add_library(app_logic App/can_codec.c)
target_include_directories(app_logic PUBLIC App)
target_compile_options(app_logic PRIVATE -std=c17 -Wall -Wextra -Wconversion -Wshadow -Werror
  -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
target_link_options(app_logic PUBLIC -fsanitize=address,undefined)
add_executable(test_can_codec test/test_can_codec.c test/runner_can_codec.c)
target_link_libraries(test_can_codec PRIVATE app_logic unity)
add_test(NAME can_codec COMMAND test_can_codec)
```

Write the runner by hand (`UNITY_BEGIN(); RUN_TEST(test_decode_little_endian_speed); ... return UNITY_END();`) or generate it with Unity's `auto/generate_test_runner.rb`. Pin the Unity tag to whatever the project already uses. Adding a dependency needs the user's approval.

## Option C: CppUTest

Use it when you prefer C++ test syntax or want its built-in leak detection:

```cpp
extern "C" {
#include "can_codec.h"
}
#include "CppUTest/TestHarness.h"

TEST_GROUP(CanCodec) {};

TEST(CanCodec, RejectsShortDlc)
{
    const uint8_t frame[4] = {0};
    chassis_msg_t m{};
    CHECK_FALSE(chassis_decode(frame, 3, &m));
}
```

Mocks come from CppUMock (`mock().expectOneCall("can_port_send").withParameter("id", 0x123)`).

## Sanitizers in host tests

- Always build test binaries with `-fsanitize=address,undefined -fno-sanitize-recover=all`, so the first error fails the test.
- With Clang, add `-fsanitize=integer` (catches unsigned wrap and lossy implicit conversions that are not UB but are usually bugs in codec code).
- Env: `ASAN_OPTIONS=detect_leaks=1:abort_on_error=1 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1`.
- Windows: run under WSL or Linux CI. MinGW GCC has no ASan runtime.

## What to test first

1. CAN encode and decode: every signal at min, max, zero, negative and out-of-range values, plus a short DLC.
2. State machines (precharge, ready-to-drive, fault latching): every transition, plus illegal events.
3. Plausibility checks on redundant sensors: the disagreement thresholds and timing windows from your requirements, with an injected clock.
4. Filters and scaling: overflow at extremes, and a ckd\_\* or saturation path.
5. CPU emulators: per-instruction tests, plus riscv-tests or riscv-arch-test in CI.

## Hardware in the loop (target)

- Flash in CI or on a bench with `STM32_Programmer_CLI -c port=SWD -w build/fw.elf -v -rst` (or `st-flash`).
- Drive and observe the bus from a PC with a USB-CAN adapter and `python-can` plus `cantools` loading your DBC file. Assert message periods, decoded values, timeout reactions, and that the watchdog resets the board when a task is starved.
- Capture logs over SWO or RTT, or UART. Fail the run on any fault-handler output.
- Report HIL results separately from host tests. If no board was attached, say so.
