---
name: cpp-baseline
description: "Modern C++ (C++20/23) rules for writing, reviewing, speeding up and debugging C++: ownership and lifetime, error handling, data layout, concurrency, CMake, warning flags, sanitizers, tests and benchmarks. Use it before changing a .cpp or .hpp file, a C++ header or a CMakeLists.txt, and when chasing a crash or a slow path."
---

# C++ baseline

Write C++ that a senior engine programmer would merge: value semantics, clear ownership, no UB, measured performance. Follow the project's existing conventions first, including its standard version, exception policy, naming, and containers. Where the project is silent, these rules apply.

Read the references when the task calls for them:
- `references/toolchain.md`: when creating or changing CMake, presets, compiler flags, sanitizers, or `.clang-tidy`, or when a build or warning setup is missing.
- `references/performance.md`: before any optimization, any hot-loop or per-frame code, ECS, voxel, renderer or emulator core work, and before claiming that something is faster.
- `references/ub-checklist.md`: when debugging a crash, heisenbug, release-only bug or sanitizer report, and when reviewing casts, pointer arithmetic, integer math, or views.

## Standard version

- Default to C++20, or C++23 if the toolchain supports it. Why: the C++26 DIS failed its ISO ballot in October 2026 over Contracts, so C++26 isn't a published standard yet.
- Use C++26 features (`std::simd`, `std::inplace_vector`, reflection, contracts) only if the project already uses them, and gate them with `__cpp_lib_*` / `__cpp_*` feature-test macros. Why: compiler support is partial and the spec may still change.

## Ownership and lifetime

- Never write naked `new` or `delete`. Use `std::make_unique`, a container, or an RAII handle. Why: a naked `delete` in application code "is a likely bug" (Core Guidelines R.11).
- Treat a raw `T*` or `T&` as non-owning, always. Why: R.3 and I.11. Ownership that is visible in the type is what makes leak-freedom checkable.
- Prefer a plain value, then `std::unique_ptr`, then `std::shared_ptr` only when there is genuine shared ownership. Why: `shared_ptr` copies do atomic refcount traffic, and its lifetime is hard to reason about (R.21).
- Take `T&`, `const T&`, `T*`, `std::span<T>` or `std::string_view` as parameters unless the function changes ownership. Why: F.7. Smart-pointer parameters force a policy onto callers.
- Wrap every C or graphics API handle in an RAII type with deleted copy and defaulted move. This covers `VkBuffer`, `Texture2D`, `FILE*`, `SDL_Window*` and similar. Why: the cleanup order follows the scope, and early returns can't leak.
- For a resource-owning class, either declare no special members (rule of zero) or declare all five. Why: C.21. Declaring one silently suppresses the implicit move operations.
- Never store a `string_view` or `span` that outlives its owner, and never return one into a local or temporary. Why: dangling views are the most common lifetime bug in modern C++.
- Don't hold a reference, pointer or iterator into a `std::vector` across `push_back`, `insert` or `resize`. Store an index or a stable handle. Why: reallocation invalidates all of them.
- Capture by value, or by `std::weak_ptr`, in any lambda that runs later (a callback, task or job). Capture `[&]` only in lambdas that run immediately. Why: deferred `[&]` and `[this]` captures dangle.
- Avoid non-trivial globals and static constructors. Use function-local statics or explicit init. Why: static-initialization order across translation units is unspecified (LLVM bans static constructors).

## Types and errors

- Initialize every variable at its declaration, and give members default initializers. Why: ES.20. Reading an uninitialized value is UB (or "erroneous behaviour" under C++26).
- Use `enum class`, `constexpr` and `inline constexpr` instead of `#define` constants. Why: macros ignore scope and types (ES.31).
- Use named casts only: `static_cast`, and `std::bit_cast` to reinterpret bits. Why: C-style casts silently become `reinterpret_cast` or `const_cast` (ES.48/49).
- Treat `reinterpret_cast` and `const_cast` as a review flag. Use them only at API boundaries that require them, such as Vulkan `pNext` chains or C functions that aren't const-correct. Why: casting away const on a const object is UB (ES.50), and type punning violates aliasing.
- Mark single-argument constructors `explicit`. Why: C.46. Implicit conversions hide bugs and cost.
- Use signed integers for arithmetic and indices you subtract. Use `std::ssize()` or `std::cmp_less` when mixing signed and unsigned. Why: ES.102 and ES.106. Unsigned wrap turns `a - b` into a huge number.
- Use fixed-width types (`std::uint8_t`, `std::uint32_t`) for wire, file, GPU and emulated-hardware layouts, and `int`/`std::size_t` elsewhere. Why: the layout must not depend on the platform.
- Report expected failures with `std::expected<T, E>` (C++23), or a project `Result`, marked `[[nodiscard]]`. Why: a type that carries the error can't be ignored silently, and it works with `-fno-exceptions`.
- Follow the project's exception policy. If exceptions are on, throw only for truly exceptional failures and never across a C or graphics callback boundary. Why: Google and LLVM ban exceptions while the Core Guidelines endorse them, so consistency within a project matters more.
- Use `assert` or a project `ASSERT` for programmer errors, and `expected` or exceptions for environmental errors. Why: they are different audiences. Bugs should crash loudly in debug builds.
- Use `std::variant` + `std::visit`, or templates and concepts, for a closed set of types. Keep `virtual` for open extension points. Why: no heap allocation per object, no vtable indirection, and the compiler checks exhaustiveness.
- A polymorphic base gets a public virtual or a protected non-virtual destructor, and every override says `override`. Why: C.35. Deleting through a base pointer without one is UB.
- Use `std::optional<T>` for "maybe a value" and `nullptr` for "no object". Never use `NULL`, `0` as a pointer, or sentinel values like `-1`. Why: the type states the intent.

## Modern defaults: instead of X, write Y

| Instead of | Write | Why |
|---|---|---|
| `new T` / `delete p` | `std::make_unique<T>()`, container, RAII | no leaks, exception-safe |
| `malloc` / `free` | `std::vector`, `make_unique<T[]>`, `unique_ptr<T, Deleter>` for C buffers | runs constructors, scoped cleanup |
| `(float)x` | `static_cast<float>(x)` | greppable, can't silently become `reinterpret_cast` |
| `*(float*)&bits`, `union` punning | `std::bit_cast<float>(bits)` or `std::memcpy` | aliasing-safe, no UB |
| `#define MAX 64` | `inline constexpr int max_count = 64;` | scoped and typed |
| `#define SQR(x) ((x)*(x))` | `constexpr auto sqr(auto x) { return x * x; }` | evaluates once, debuggable |
| `using namespace std;` in a header | qualified names | doesn't leak into includers |
| `std::endl` | `'\n'` | no flush per line |
| `printf` / `iostream` chains | `std::format` / `std::print` (C++23) or the project logger | type-safe, fast |
| `sprintf`, `strcpy`, `strcat` | `std::format_to_n`, `std::string`, `snprintf` | bounded writes |
| `const std::string&` param | `std::string_view` | accepts literals with no allocation |
| `const std::vector<T>&` param, `(T* p, size_t n)` | `std::span<const T>` | any contiguous source, carries its size |
| `rand()` | a `<random>` engine + distribution, or the project RNG | quality, no hidden global state |
| `std::bind` | lambda or `std::bind_front` | clearer, supports move-only types |
| `NULL` | `nullptr` | correct overload resolution |
| `std::thread` + `detach()` | `std::jthread` | joins automatically, stop token |
| `m.lock(); … m.unlock();` | `std::scoped_lock lock(m);` | releases on every path |
| `volatile` for thread sync | `std::atomic<T>` | `volatile` has no ordering (CP.8) |
| raw search or transform loop | `std::ranges::find_if`, `sort`, `partition`, `transform` | named intent, proven postconditions |
| `T arr[N]` | `std::array<T, N>` | value semantics, no decay |
| `std::map` for small or hot lookups | sorted `std::vector`, `std::flat_map` (C++23), or an open-addressing hash map | cache locality |
| `std::function` in hot paths | a template parameter, `std::function_ref` (C++26, gated), or a function pointer | no type erasure or allocation |
| `atoi` / `stoi` in parsers | `std::from_chars` | no locale, no exceptions, reports errors |
| `typedef` | `using` | readable, works with templates |
| SFINAE / `enable_if` | `requires` / concepts | readable errors |

## Performance

Read `references/performance.md` before optimizing.

- Measure before and after every optimization, using a Release build with debug info. Why: Per.6. Intuition about modern CPUs is usually wrong.
- Allocate nothing per frame and per element in hot loops. Reuse buffers with `clear()`, use arenas or `std::pmr`, and `reserve` known sizes. Why: allocator calls and page faults dominate frame spikes (Per.14).
- Lay data out by access pattern. Use SoA for systems that stream over a few fields, contiguous arrays over node-based containers, and indices over pointers. Why: cache misses cost far more than arithmetic (Per.16, Per.19).
- Iterate in memory order: row-major and `x` innermost in flat voxel arrays. Why: hardware prefetchers reward linear access.
- Pass large types by `const&` or view, and range-for with `const auto&`. Move when you hand off ownership. Why: silent copies in loops are the most common agent-introduced slowdown.
- Keep the hot path free of virtual calls, `std::function`, exceptions, logging and string formatting. Why: indirect calls block inlining, and I/O stalls.
- Move work to compile time with `constexpr` lookup tables (for example emulator opcode decode tables) and `static_assert` the layouts. Why: Per.11. It's free at run time, and layout bugs fail the build.
- `static_assert` the `sizeof` and `alignof` of every struct shared with GPU, file or wire formats, and match std140/std430 rules explicitly. Why: padding mismatches corrupt data silently.
- Prefer auto-vectorizable loops: contiguous data, no aliasing, simple bounds. Check with `-fopt-info-vec` or `-Rpass=loop-vectorize` before writing intrinsics. Why: the compiler is often good enough, and intrinsics aren't portable.
- Batch graphics work. In raylib, never `Load*` per frame and do `Unload*` every resource. In Vulkan, use frames in flight, pre-allocated descriptor pools, and VMA for memory. Why: per-frame driver calls and allocation are the usual frame-time killers.
- Mark move constructors and move assignment `noexcept`. Why: otherwise `std::vector` copies instead of moving on growth.

## Concurrency

- Use `std::jthread`, `std::scoped_lock` and `std::atomic`. Never use `detach()`, manual `lock()`/`unlock()`, or `volatile` for synchronization. Why: CG CP.20, CP.26, CP.8.
- Share immutable data, or give each thread exclusive ownership. Pass messages (job queues, double buffers) instead of locking shared mutable state. Why: data races are UB, and lock contention kills scaling.
- Keep locks out of per-frame hot paths. Use per-thread scratch buffers and merge at a sync point. Why: contention and false sharing.
- Pad hot per-thread counters to `std::hardware_destructive_interference_size` (or 64 bytes). Why: false sharing destroys scaling.
- Use the default `seq_cst` atomic ordering unless a measured hot path needs `acquire`/`release`, and document that pair. Why: weak orderings are subtle and TSan coverage of them is limited.
- Run every multithreaded change under TSan at least once. Why: races don't reproduce reliably.

## Build and warnings

Read `references/toolchain.md` for presets and the full flag sets.

- Build with GCC/Clang `-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Wshadow -Wnon-virtual-dtor -Wold-style-cast -Woverloaded-virtual -Wnull-dereference -Wcast-align -Wimplicit-fallthrough`, or MSVC `/W4 /permissive- /w14265`. Use `-Werror` or `/WX` in CI. Why: these catch narrowing, shadowing, slicing and cast bugs at compile time.
- Fix warnings in your own code. Never add `-w`, `-Wno-error`, `/W0`, `#pragma ... diagnostic ignored`, `#pragma warning(disable…)` or `NOLINT`. Why: a suppressed warning is a hidden bug.
- Mark third-party includes as `SYSTEM` (CMake) or `/external:W0` (MSVC) instead of suppressing warnings. Why: it silences their code without silencing yours.
- Set warnings and options per target with `target_compile_options` and `target_compile_features(... cxx_std_20)`, not with global `CMAKE_CXX_FLAGS` edits in CMakeLists. Why: global flags leak into dependencies.
- Don't loosen `.clang-tidy`, the warning sets or the presets to get a change through. Why: the check is information, so fix the code.
- Keep headers lean. Forward-declare, include what you use, avoid `<iostream>` in headers unless the header itself must print (then accept the cost), and put heavy implementations in a `.cpp`. Why: build times and ODR risk.
- Enable library hardening in Debug and dev presets: `_GLIBCXX_ASSERTIONS`, or `_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST`. Why: you get bounds checks on `operator[]` without waiting for C++26.

## Testing, sanitizers and benchmarks

- Use the project's existing test framework. If there isn't one, add Catch2 v3 (ask first, because it's a dependency). Why: one framework per repo.
- Test pure logic (math, parsing, simulation steps, emulator opcodes) headlessly, and keep the renderer and window out of unit tests. Why: fast, deterministic CI.
- Write `static_assert` tests for `constexpr` code. Why: UB in a constant expression is a compile error, so they double as UB tests.
- Run tests under ASan+UBSan (the `asan` preset) before saying a memory, pointer or lifetime change works, and under TSan for threaded code. Why: sanitizers turn silent corruption into a stack trace.
- On MSVC use `/fsanitize=address` without `/RTC` and without incremental linking. Why: they are incompatible and the build fails or misreports.
- Benchmark with Google Benchmark or nanobench in a Release build. Use `DoNotOptimize`/`doNotOptimizeAway`, report the median and the spread, and compare before and after. Why: unguarded micro-benchmarks measure dead-code elimination.
- Profile whole frames with Tracy (`ZoneScoped`, `FrameMark`), or with perf, VTune, Superluminal or the VS profiler, before micro-optimizing. Why: fix the hottest frame cost first.
- State plainly which checks you ran (build, tests, sanitizers, clang-tidy) and which you didn't. Why: "it compiles" is not "it works".
