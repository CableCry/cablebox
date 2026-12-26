# Warnings and tools

Sources: OpenSSF Compiler Options Hardening Guide (2026-08-20), GCC manual (Warning Options, Developer Options, ARM Options, Static Analyzer Options), Clang UBSan and ASan docs, the clang-tidy check list, and the GCC 14 and 15 porting notes.

## Rules for using these sets

- Add flags to the project's build file, not to the command line, so CI and every developer use the same ones.
- Mark vendor include directories as system headers so the strict set only applies to your code. In CMake, use `target_include_directories(app SYSTEM PRIVATE Drivers/...)`. In Make, use `-isystem Drivers/CMSIS/Include`.
- On an existing codebase, enable `-Wconversion` and `-Wsign-conversion` one module at a time, starting with code that computes indexes, sizes and CAN signal values.
- Never answer a warning with `-Wno-*`, `-w` or `#pragma GCC diagnostic ignored`.

## Host (GCC or Clang): desktop programs and host-side tests

```make
CSTD      := -std=c23
WARN      := -Wall -Wextra -Wpedantic \
             -Wconversion -Wsign-conversion \
             -Wshadow -Wformat -Wformat=2 -Wformat-security \
             -Wnull-dereference -Wcast-align -Wcast-qual \
             -Wstrict-prototypes -Wmissing-prototypes -Wold-style-definition \
             -Wvla -Walloca -Wimplicit-fallthrough -Wundef \
             -Wdouble-promotion -Wwrite-strings -Wpointer-arith \
             -Werror=implicit-function-declaration \
             -Werror=incompatible-pointer-types \
             -Werror=int-conversion -Werror=return-type -Werror=vla
WARN_GCC  := -Wduplicated-cond -Wduplicated-branches -Wlogical-op \
             -Wcast-align=strict -Wtrampolines -Wbidi-chars=any
WARN_CLANG:= -Wcomma -Wunreachable-code -Wshorten-64-to-32
HARDEN    := -O2 -D_FORTIFY_SOURCE=3 -fstack-protector-strong \
             -fstack-clash-protection -fstrict-flex-arrays=3
CI        := -Werror
```

Notes:
- Pass both `-Wformat` and `-Wformat=2`: in Clang, `-Wformat=2` does not imply `-Wformat`.
- `-Wnull-dereference` only reports at `-O1` or higher, because it depends on `-fdelete-null-pointer-checks`.
- GCC 15 defaults to `gnu23`, which makes `bool`, `true`, `false`, `nullptr`, `constexpr` and `typeof` keywords. Old code that does `typedef int bool;` breaks.
- GCC 14 already makes implicit function declarations, int-conversion and incompatible pointer types errors by default. The explicit `-Werror=` flags keep older compilers honest.
- raylib: link with `-lraylib` and include its headers with `-isystem`, because its headers trip `-Wpedantic` and `-Wconversion`.

### Sanitized test build (host only)

```make
SAN := -O1 -g -fno-omit-frame-pointer \
       -fsanitize=address,undefined -fno-sanitize-recover=all
SAN_CLANG_EXTRA := -fsanitize=integer,implicit-conversion,local-bounds
```

- `-fsanitize=undefined` does not include unsigned wrap or implicit conversion, because neither is UB. Add the Clang `integer` and `implicit-conversion` groups to catch them.
- Run with `ASAN_OPTIONS=detect_leaks=1:abort_on_error=1 UBSAN_OPTIONS=print_stacktrace=1`. LeakSanitizer is on by default only on Linux.
- On Windows, MinGW GCC has no ASan. Use WSL, Linux CI or clang-cl.
- Don't combine ASan with `-D_FORTIFY_SOURCE`. Use separate build types.

## Firmware (arm-none-eabi-gcc, STM32 with CubeMX)

```make
MCU   := -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
CSTD  := -std=gnu17
OPT   := -Og -g3
OPT_RELEASE := -O2 -g
SECT  := -ffunction-sections -fdata-sections
STACK := -fstack-usage -Wstack-usage=512
WARN_ALL := -Wall -Wextra -Wshadow -Wformat=2 -Wundef \
            -Wdouble-promotion -Wnull-dereference -Wvla -Walloca \
            -Wimplicit-fallthrough -Wstrict-prototypes \
            -Werror=implicit-function-declaration -Werror=vla
WARN_OWNED := $(WARN_ALL) -Wconversion -Wsign-conversion -Wcast-align \
              -Wmissing-prototypes
LDFLAGS := $(MCU) --specs=nano.specs -T STM32F446RETX_FLASH.ld \
           -Wl,--gc-sections -Wl,-Map=build/fw.map -Wl,--print-memory-usage
```

- Copy `-mcpu`, `-mfpu` and `-mfloat-abi` from the CubeMX-generated build. Typical values: M0 and M0+ `-mcpu=cortex-m0plus` (no FPU, no unaligned access); M4F `fpv4-sp-d16`; M7 `fpv5-d16` or `fpv5-sp-d16`; M33 `-mcpu=cortex-m33`.
- Apply `WARN_OWNED` to your own sources (`App/`, `Core/Src/app_*.c`) and `WARN_ALL` to generated `Core/`. Include `Drivers/` and `Middlewares/` with `-isystem`.
- These are too noisy to put on HAL or CMSIS code: `-Wconversion`, `-Wsign-conversion`, `-Wpedantic` (CMSIS uses GNU extensions), `-Wcast-align` (register struct casts), `-Wunused-parameter` (weak callbacks), `-Wredundant-decls`.
- Read the `.su` files after a build: any `dynamic` or `dynamic,bounded` entry in firmware needs a reason. Add the worst-case call chain of each task's entry function to get its stack budget, then add the interrupt stacking frame plus FPU context (about 100 bytes or more on M4F).
- ASan does not exist on bare metal. If you need UB checks on target, use Clang's `-fsanitize=undefined -fsanitize-trap=undefined` (trap mode, no runtime) in a debug build, and catch the resulting HardFault/UsageFault in the debugger.
- Keep `-Werror` in CI for owned code even in firmware.

## clang-tidy

`.clang-tidy` at the repo root:

```yaml
Checks: >
  -*,
  bugprone-*,
  -bugprone-easily-swappable-parameters,
  cert-*-c,
  clang-analyzer-*,
  clang-analyzer-security.insecureAPI.strcpy,
  clang-analyzer-security.insecureAPI.gets,
  misc-redundant-expression,
  misc-misleading-indentation,
  misc-no-recursion,
  readability-misleading-indentation,
  readability-braces-around-statements,
  readability-implicit-bool-conversion,
  concurrency-mt-unsafe
WarningsAsErrors: '*'
HeaderFilterRegex: '^(?!.*(Drivers|Middlewares|third_party)/).*'
```

- `misc-no-recursion` is for firmware only. For desktop code in the same repo, add a sub-directory `.clang-tidy` that disables it there.
- `concurrency-mt-unsafe` is for host threaded code. Firmware with FreeRTOS should disable it.
- `bugprone-unsafe-functions` (alias `cert-msc24-c`) flags `gets` and other obsolete calls. Its `CustomFunctions` option takes regexes if you need project-specific bans.
- `cert-err33-c` flags unchecked standard library return values, and `cert-err34-c` flags `atoi`-style conversions.
- For firmware, run with the cross target: `clang-tidy -p build --extra-arg=--target=arm-none-eabi --extra-arg=-isystem<gcc-arm>/arm-none-eabi/include src/app/*.c`. Generate `compile_commands.json` with CMake (`-DCMAKE_EXPORT_COMPILE_COMMANDS=ON`) or with `bear -- make`.
- Never add `NOLINT`. Fix the finding.

## GCC static analyzer

```sh
gcc -std=c23 -O1 -fanalyzer -Wall -Wextra -c src/*.c
```

- It is interprocedural and path-sensitive and catches double free, use-after-free, null dereference, out-of-bounds access, tainted array indexes and stale `setjmp` buffers. It is slow, so run it in CI, not on every build.
- It is mature for C and weak for C++.

## cppcheck

```sh
cppcheck --std=c11 --enable=warning,style,performance,portability \
  --error-exitcode=1 -I Core/Inc -i Drivers -i Middlewares \
  --project=build/compile_commands.json
cppcheck --addon=misra --project=build/compile_commands.json
```

- The MISRA addon reports rule numbers without the licensed rule text. Use it as an advisory signal on firmware, not as a gate.
- Do not use `--inline-suppr` with suppression comments. Fix the finding.

## Coverage

- GCC: `--coverage -O0`, then `gcovr -r . --fail-under-line 80` for owned logic modules.
- Ceedling: `ceedling gcov:all`.
