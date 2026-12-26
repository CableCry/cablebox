# Toolchain reference: presets, warnings, sanitizers, clang-tidy

Use this when a project has no build setup yet, or when you add or repair presets, flags, sanitizers or clang-tidy. If the project already has these, extend them rather than replace them, and never loosen them to get a change through.

## Layout

- Warnings are per target, through a function that applies them to **your** targets only, so FetchContent and vendored dependencies aren't affected.
- Sanitizers and library hardening are per preset, through cache variables, so they cover the whole program (ASan needs the link step too).
- Presets: `gcc-debug`, `clang-debug`, `msvc-debug`, `release` (RelWithDebInfo, for profiling), `clang-asan` (ASan+UBSan), `gcc-asan`, `clang-tsan`, `msvc-asan`, and `ci` (warnings as errors).

## cmake/ProjectWarnings.cmake

```cmake
function(project_set_warnings target)
  set(gnu_common
    -Wall -Wextra -Wpedantic
    -Wconversion -Wsign-conversion -Wshadow
    -Wnon-virtual-dtor -Wold-style-cast -Woverloaded-virtual
    -Wcast-align -Wnull-dereference -Wimplicit-fallthrough
    -Wdouble-promotion -Wformat=2 -Wunused)
  set(gcc_only -Wduplicated-cond -Wduplicated-branches -Wlogical-op -Wuseless-cast)
  set(msvc
    /W4 /permissive- /w14265 /w14062 /w14242 /w14254 /w14287 /w14296
    /w14826 /w14905 /w14906 /w14928
    /Zc:__cplusplus /Zc:preprocessor /utf-8
    /external:anglebrackets /external:W0)

  if(MSVC)
    target_compile_options(${target} PRIVATE ${msvc})
    if(PROJECT_WARNINGS_AS_ERRORS)
      target_compile_options(${target} PRIVATE /WX)
    endif()
  else()
    target_compile_options(${target} PRIVATE ${gnu_common})
    if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
      target_compile_options(${target} PRIVATE ${gcc_only})
    endif()
    if(PROJECT_WARNINGS_AS_ERRORS)
      target_compile_options(${target} PRIVATE -Werror)
    endif()
  endif()
endfunction()
```

Use it in CMakeLists.txt:

```cmake
cmake_minimum_required(VERSION 3.25)
project(game LANGUAGES CXX)
option(PROJECT_WARNINGS_AS_ERRORS "Treat warnings as errors" OFF)
include(cmake/ProjectWarnings.cmake)

add_executable(game src/main.cpp)
target_compile_features(game PRIVATE cxx_std_23)
set_target_properties(game PROPERTIES CXX_EXTENSIONS OFF)
project_set_warnings(game)
target_link_libraries(game PRIVATE raylib)
```

Include third-party headers as `SYSTEM`, or let FetchContent/`find_package` targets provide them as imported targets (CMake treats imported include directories as system by default), so their warnings stay out of your build.

Notes on the flags:
- `-Wnull-dereference` (GCC) only fires when optimization enables `-fdelete-null-pointer-checks`, so it is mostly silent in `-O0` debug builds.
- In C++, `-Wconversion` doesn't cover signed/unsigned conversions, which is why `-Wsign-conversion` is listed separately. For index-heavy code, use `std::ssize`, `std::cmp_*` or `static_cast` to fix the warnings. Don't drop the flag.
- `-Wuseless-cast` is GCC-only and can fire on code that is portable on purpose. If it does, that is a conversation with the user, not a silent removal.
- MSVC `/w14265` enables the off-by-default warning for a class with virtual functions but a non-virtual destructor. `/w14062` enables the warning for an enumerator not handled in a `switch`.

## CMakePresets.json

```json
{
  "version": 6,
  "cmakeMinimumRequired": { "major": 3, "minor": 25, "patch": 0 },
  "configurePresets": [
    {
      "name": "base",
      "hidden": true,
      "generator": "Ninja",
      "binaryDir": "${sourceDir}/build/${presetName}",
      "cacheVariables": {
        "CMAKE_EXPORT_COMPILE_COMMANDS": "ON",
        "CMAKE_CXX_EXTENSIONS": "OFF"
      }
    },
    {
      "name": "gnu-hardening",
      "hidden": true,
      "cacheVariables": {
        "CMAKE_CXX_FLAGS": "-D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST"
      }
    },
    {
      "name": "gcc-debug",
      "inherits": ["base", "gnu-hardening"],
      "cacheVariables": {
        "CMAKE_C_COMPILER": "gcc",
        "CMAKE_CXX_COMPILER": "g++",
        "CMAKE_BUILD_TYPE": "Debug"
      }
    },
    {
      "name": "clang-debug",
      "inherits": ["base", "gnu-hardening"],
      "cacheVariables": {
        "CMAKE_C_COMPILER": "clang",
        "CMAKE_CXX_COMPILER": "clang++",
        "CMAKE_BUILD_TYPE": "Debug"
      }
    },
    {
      "name": "release",
      "inherits": "base",
      "cacheVariables": {
        "CMAKE_BUILD_TYPE": "RelWithDebInfo",
        "CMAKE_CXX_FLAGS": "-fno-omit-frame-pointer"
      },
      "condition": { "type": "notEquals", "lhs": "${hostSystemName}", "rhs": "Windows" }
    },
    {
      "name": "clang-asan",
      "inherits": "clang-debug",
      "cacheVariables": {
        "CMAKE_CXX_FLAGS": "-D_GLIBCXX_ASSERTIONS -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -g -O1",
        "CMAKE_EXE_LINKER_FLAGS": "-fsanitize=address,undefined",
        "CMAKE_SHARED_LINKER_FLAGS": "-fsanitize=address,undefined"
      }
    },
    {
      "name": "gcc-asan",
      "inherits": "gcc-debug",
      "cacheVariables": {
        "CMAKE_CXX_FLAGS": "-D_GLIBCXX_ASSERTIONS -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -g -O1",
        "CMAKE_EXE_LINKER_FLAGS": "-fsanitize=address,undefined",
        "CMAKE_SHARED_LINKER_FLAGS": "-fsanitize=address,undefined"
      }
    },
    {
      "name": "clang-tsan",
      "inherits": "clang-debug",
      "cacheVariables": {
        "CMAKE_CXX_FLAGS": "-fsanitize=thread -fno-omit-frame-pointer -g -O1",
        "CMAKE_EXE_LINKER_FLAGS": "-fsanitize=thread",
        "CMAKE_SHARED_LINKER_FLAGS": "-fsanitize=thread"
      }
    },
    {
      "name": "msvc-debug",
      "inherits": "base",
      "architecture": { "value": "x64", "strategy": "external" },
      "cacheVariables": {
        "CMAKE_C_COMPILER": "cl",
        "CMAKE_CXX_COMPILER": "cl",
        "CMAKE_BUILD_TYPE": "Debug"
      },
      "condition": { "type": "equals", "lhs": "${hostSystemName}", "rhs": "Windows" }
    },
    {
      "name": "msvc-asan",
      "inherits": "msvc-debug",
      "cacheVariables": {
        "CMAKE_CXX_FLAGS": "/fsanitize=address /EHsc",
        "CMAKE_CXX_FLAGS_DEBUG": "/Zi /Ob0 /Od",
        "CMAKE_EXE_LINKER_FLAGS": "/INCREMENTAL:NO",
        "CMAKE_SHARED_LINKER_FLAGS": "/INCREMENTAL:NO"
      }
    },
    {
      "name": "ci",
      "inherits": "clang-asan",
      "cacheVariables": {
        "PROJECT_WARNINGS_AS_ERRORS": "ON",
        "CMAKE_CXX_CLANG_TIDY": "clang-tidy"
      }
    }
  ],
  "buildPresets": [
    { "name": "gcc-debug", "configurePreset": "gcc-debug" },
    { "name": "clang-debug", "configurePreset": "clang-debug" },
    { "name": "msvc-debug", "configurePreset": "msvc-debug" },
    { "name": "release", "configurePreset": "release" },
    { "name": "clang-asan", "configurePreset": "clang-asan" },
    { "name": "gcc-asan", "configurePreset": "gcc-asan" },
    { "name": "clang-tsan", "configurePreset": "clang-tsan" },
    { "name": "msvc-asan", "configurePreset": "msvc-asan" },
    { "name": "ci", "configurePreset": "ci" }
  ],
  "testPresets": [
    {
      "name": "base-test",
      "hidden": true,
      "output": { "outputOnFailure": true },
      "execution": { "noTestsAction": "error" }
    },
    { "name": "clang-asan", "inherits": "base-test", "configurePreset": "clang-asan",
      "environment": { "ASAN_OPTIONS": "detect_leaks=1:strict_string_checks=1:detect_stack_use_after_return=1", "UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1" } },
    { "name": "gcc-asan", "inherits": "base-test", "configurePreset": "gcc-asan",
      "environment": { "ASAN_OPTIONS": "detect_leaks=1", "UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1" } },
    { "name": "clang-tsan", "inherits": "base-test", "configurePreset": "clang-tsan",
      "environment": { "TSAN_OPTIONS": "halt_on_error=1" } },
    { "name": "msvc-asan", "inherits": "base-test", "configurePreset": "msvc-asan" },
    { "name": "ci", "inherits": "base-test", "configurePreset": "ci" }
  ]
}
```

Run: `cmake --preset clang-asan`, then `cmake --build --preset clang-asan`, then `ctest --preset clang-asan`.

Preset notes:
- The MSVC presets need a Developer PowerShell or `vcvars64` environment, because `strategy: external` means CMake doesn't set up the toolchain.
- MSVC ASan isn't compatible with `/RTC`, edit-and-continue (`/ZI`) or incremental linking. CMake's default Debug flags include `/RTC1`, so `msvc-asan` overrides `CMAKE_CXX_FLAGS_DEBUG`. When ASan fires, run the exe from the IDE or set `ASAN_SAVE_DUMPS=crash.dmp` to get a dump.
- ASan and TSan can't be combined. LeakSanitizer is part of ASan on Linux; it isn't supported on Windows or macOS (Apple clang).
- A preset that sets `CMAKE_CXX_FLAGS` replaces the inherited value instead of appending to it. That's why each sanitizer preset repeats the hardening defines. Keep them in sync.
- Validate the file with `cmake --list-presets`, which fails on schema errors.
- `-O1` keeps sanitizer builds fast enough to run a game loop. Use `-O0` only if a report's stack trace is unclear.
- For GCC Release hardening on Linux, `-fhardened` (GCC 14+) enables `_FORTIFY_SOURCE=3`, `_GLIBCXX_ASSERTIONS`, `-ftrivial-auto-var-init=zero`, PIE, RELRO, a stack protector and stack-clash protection. Measure the cost before shipping it in a game's hot loop.
- If the project uses CMake older than 3.25, lower `version` (3 is enough for configure and build presets), and drop `condition` only if it isn't supported.

## .clang-tidy

```yaml
Checks: >
  -*,
  bugprone-*,
  cert-err34-c,
  cert-msc50-cpp,
  cert-msc51-cpp,
  clang-analyzer-*,
  concurrency-*,
  cppcoreguidelines-*,
  misc-*,
  modernize-*,
  performance-*,
  portability-*,
  readability-container-size-empty,
  readability-else-after-return,
  readability-implicit-bool-conversion,
  readability-make-member-function-const,
  readability-qualified-auto,
  readability-redundant-*,
  readability-simplify-boolean-expr,
  -bugprone-easily-swappable-parameters,
  -cppcoreguidelines-avoid-magic-numbers,
  -cppcoreguidelines-avoid-c-arrays,
  -cppcoreguidelines-pro-bounds-pointer-arithmetic,
  -cppcoreguidelines-pro-bounds-constant-array-index,
  -cppcoreguidelines-pro-bounds-avoid-unchecked-container-access,
  -cppcoreguidelines-pro-type-union-access,
  -cppcoreguidelines-pro-type-vararg,
  -cppcoreguidelines-avoid-do-while,
  -cppcoreguidelines-non-private-member-variables-in-classes,
  -misc-non-private-member-variables-in-classes,
  -misc-include-cleaner,
  -misc-no-recursion,
  -modernize-use-trailing-return-type,
  -modernize-use-nodiscard,
  -portability-avoid-pragma-once
WarningsAsErrors: >
  bugprone-use-after-move,
  bugprone-dangling-handle,
  bugprone-undefined-memory-manipulation,
  bugprone-sizeof-expression,
  cppcoreguidelines-owning-memory,
  cppcoreguidelines-no-malloc,
  cppcoreguidelines-pro-type-cstyle-cast,
  cppcoreguidelines-pro-type-const-cast,
  cppcoreguidelines-virtual-class-destructor,
  cppcoreguidelines-slicing,
  performance-for-range-copy,
  performance-unnecessary-value-param,
  performance-unnecessary-copy-initialization,
  performance-avoid-endl,
  modernize-use-nullptr,
  modernize-avoid-bind
HeaderFilterRegex: '.*/(src|include|engine|game)/.*'
FormatStyle: file
CheckOptions:
  - key: cppcoreguidelines-special-member-functions.AllowSoleDefaultDtor
    value: true
  - key: misc-const-correctness.AnalyzeValues
    value: true
  - key: performance-unnecessary-value-param.AllowedTypes
    value: 'std::shared_ptr;std::function'
  - key: readability-implicit-bool-conversion.AllowPointerConditions
    value: true
```

Why each exclusion is there:

| Excluded check | Reason |
|---|---|
| `bugprone-easily-swappable-parameters` | fires on every `(float x, float y)`; this is noise in math and graphics code |
| `cppcoreguidelines-avoid-magic-numbers` | shader constants, colors and opcode values are domain literals; many projects disable it |
| `cppcoreguidelines-avoid-c-arrays` | GPU/std140 structs and opcode tables; `modernize-avoid-c-arrays` still flags new ones in normal code |
| `cppcoreguidelines-pro-bounds-*` | pointer arithmetic and `v[i]` are the norm in hot loops; bounds come from hardening modes and ASan instead |
| `cppcoreguidelines-pro-type-union-access` | `VkClearValue`, emulator register unions |
| `cppcoreguidelines-pro-type-vararg` | raylib `TraceLog`/`TextFormat`, `snprintf` |
| `*-non-private-member-variables-in-classes` | plain data components and POD structs |
| `misc-include-cleaner` | noisy with umbrella headers like `raylib.h` and `vulkan.h`; turn it on per project if IWYU-clean |
| `modernize-use-trailing-return-type`, `modernize-use-nodiscard` | purely stylistic, high noise; mark `[[nodiscard]]` by hand on result types |

Pick these exclusions once, when you set up the project. After that, a clang-tidy finding gets fixed in the code. Don't add new exclusions to make a change pass, and don't use `NOLINT`.

Run: `run-clang-tidy -p build/clang-debug`, or use the `ci` preset, which sets `CMAKE_CXX_CLANG_TIDY`. Point clangd at the same database with `CompileFlags: CompilationDatabase: build/clang-debug` in `.clangd`.

## Test and benchmark wiring

```cmake
include(FetchContent)
FetchContent_Declare(Catch2 GIT_REPOSITORY https://github.com/catchorg/Catch2.git GIT_TAG v3.7.1)
FetchContent_MakeAvailable(Catch2)
add_executable(unit_tests tests/math_tests.cpp)
target_link_libraries(unit_tests PRIVATE engine_core Catch2::Catch2WithMain)
project_set_warnings(unit_tests)
include(Catch)
catch_discover_tests(unit_tests)
```

Ask before adding Catch2, GoogleTest, doctest, Google Benchmark or nanobench, because each is a new dependency. Pin the tag to the newest release you've checked; the tag above is only an example. Keep engine logic in a library target (`engine_core`) so tests link against it without a window or GPU.
