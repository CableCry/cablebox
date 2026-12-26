# Undefined behaviour checklist

Read this when debugging crashes, release-only bugs, heisenbugs or sanitizer reports, and when reviewing casts, integer math, pointer arithmetic, views or threaded code. UB means the compiler may assume it never happens, so "it works in Debug" proves nothing.

How to catch it: build with the `clang-asan` or `gcc-asan` preset (`-fsanitize=address,undefined`), and `clang-tsan` for threads. On MSVC use the `msvc-asan` preset, since MSVC has no UBSan. Turn on library hardening (`_GLIBCXX_ASSERTIONS`, `_LIBCPP_HARDENING_MODE`). For `constexpr` code, a `static_assert` that evaluates the function turns UB into a compile error.

## Integers and floats
- [ ] **Signed overflow** (`int a = INT_MAX; a + 1`, and `i * stride` on large worlds). Widen first (`std::int64_t`), check with `__builtin_*_overflow` or `std::add_sat` (C++26, gated), or use unsigned when wrapping is the intended semantics (emulator registers).
- [ ] **`INT_MIN / -1`**, `INT_MIN % -1` and `std::abs(INT_MIN)`.
- [ ] **Division or modulo by zero**, including integer `x / count` when `count` can be 0.
- [ ] **Shifts**: shifting by a negative amount or by ≥ the bit width (`1u << 32`) is UB. Left-shifting a negative value was UB before C++20. Mask the amount (`s & 31`) or use `std::rotl`.
- [ ] **Float to int out of range**: `static_cast<int>(1e10f)` or `static_cast<int>(NaN)` is UB, which matters for world coordinates and the results of `GetFrameTime()` math. Clamp first, or use `std::lround` with a range check.
- [ ] **Signed/unsigned mixing**: `for (size_t i = n - 1; i >= 0; --i)` never ends, and `v.size() - 1` wraps when the vector is empty. This is a logic bug rather than UB, but it often leads to UB. Use `std::ssize` and `std::cmp_*`.
- [ ] `char` signedness is implementation-defined, so use `unsigned char` or `std::byte` for raw bytes.

## Pointers, casts and aliasing
- [ ] **Strict aliasing**: reading a `float` through an `int*`, or a struct through a `char` buffer cast to `T*`, is UB. Use `std::bit_cast` or `std::memcpy`. `std::start_lifetime_as` (C++23) has little library support yet.
- [ ] **Union type punning** (writing one member and reading another) is UB in C++ (CG C.183). Use `bit_cast`.
- [ ] **Misaligned access**: `*reinterpret_cast<std::uint32_t*>(bytes + 1)`. Use `memcpy` into a local.
- [ ] **Casting away const** and writing to an object that was declared `const` (CG ES.50).
- [ ] **Out-of-bounds** indexing or pointer arithmetic, including forming a pointer more than one past the end. In emulators, check every address computed from guest data.
- [ ] **Null dereference**, including calling a member function on a null `this`.
- [ ] **`memcpy` with overlapping ranges** (use `memmove`), and `memcpy`/`memset` on non-trivially-copyable types.
- [ ] Deleting through a base pointer without a virtual destructor (CG C.35). Mixing `new[]`/`delete`, `malloc`/`delete` or `new`/`free`.

## Lifetime
- [ ] **Dangling views**: `std::string_view sv = make_string();`, `std::span s = get_vector();`, a returned `string_view` to a local, or a `string_view` member that outlives its source.
- [ ] **Iterator, pointer and reference invalidation**: holding `&v[i]` or an iterator across `push_back`, `insert`, `erase` or `resize`, or across `unordered_map` rehash. Store indices or handles instead.
- [ ] **Dangling lambda captures**: `[&]` or `[this]` in a callback, job or `std::async` that outlives the scope or object.
- [ ] **Returning a reference to a local**, or to a member of a temporary (`const auto& x = make().member;`).
- [ ] **Range-for over a temporary's subobject**: `for (auto& x : make().items())` was UB before C++23 (P2718 extended the temporary's lifetime). Check the project's standard.
- [ ] **Use after move**: after `std::move`, only assign to or destroy the object unless its type documents more. clang-tidy `bugprone-use-after-move` catches this.
- [ ] **Static initialization order** across translation units: one global's constructor reading another TU's global. Use function-local statics or `constinit`.
- [ ] **Uninitialized reads**: locals and members without initializers. This is UB until C++26, which makes it "erroneous behaviour" (diagnosable, but still a bug). Always initialize (ES.20). `-ftrivial-auto-var-init=zero` is a mitigation, not a fix.
- [ ] Calling a pure virtual function from a constructor or destructor.

## Concurrency
- [ ] **Data race**: two threads access the same memory without synchronization and at least one writes. That is UB, even for a "harmless" `bool` flag, so use `std::atomic`. TSan finds it.
- [ ] **`volatile` used as synchronization** is not atomic and doesn't order anything (CP.8).
- [ ] Destroying a `std::thread` that is still joinable calls `std::terminate`. Use `std::jthread`.
- [ ] Unlocking a mutex from a thread that doesn't own it, or locking a non-recursive mutex twice.

## Language traps
- [ ] An **infinite loop with no observable side effects** may be assumed to terminate (C++26 relaxes this only for trivial infinite loops). A busy-wait on a non-atomic flag can be removed by the optimizer.
- [ ] **ODR violations**: an inline function or class defined differently across TUs, often from per-file `#define` config before an include (for example `#define STB_IMAGE_IMPLEMENTATION` in two TUs, or mismatched `GLM_FORCE_*`). Define implementation macros in exactly one `.cpp`, and put config macros in `target_compile_definitions`.
- [ ] Modifying a `std::set`/`std::map` key in place, or a comparator that isn't a strict weak ordering (for example `<=` in `std::sort`), which can crash `sort`.
- [ ] `std::vector<bool>` isn't a container of `bool`, so `&v[0]` and `bool&` don't work.
- [ ] Calling `front()`, `back()` or `pop_back()` on an empty container, or `*opt` on an empty `std::optional`.

## Triage order for a crash
1. Reproduce under ASan+UBSan (or MSVC ASan). Most memory and lifetime bugs show up here with a stack trace.
2. If it's threaded or timing-dependent, run TSan.
3. If it only happens in Release, suspect UB first (aliasing, uninitialized reads, overflow, out-of-range float→int), not a compiler bug. Check `-Wall -Wextra -Wconversion` output, and diff the behavior at `-O0` versus `-O2` under UBSan.
4. Fix the root cause, add a regression test that failed before the fix, and re-run the sanitizer preset. Report what you ran.
