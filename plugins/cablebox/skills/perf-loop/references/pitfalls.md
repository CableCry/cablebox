# Pitfalls

Each entry gives the symptom you'll see, the cause, and the check that rules it out. Run the checks before you trust a baseline, and again whenever a result looks too good, too flat or too noisy.

## 1. The optimizer deleted the work (dead-code elimination, constant folding, hoisting)

**Symptom:** sub-nanosecond or constant-time results; time doesn't scale with input size; a "1000× speedup" from a small change; mitata prints `!`.

**Cause:** the compiler or JIT sees that a result is unused, or that the input is a compile-time constant, and removes or hoists the computation.

**Fixes by language:**
- Rust: `std::hint::black_box` on the input *and* the output. It's documented as best-effort only, with no guarantee on any backend.
- C++: `benchmark::DoNotOptimize(result)` plus `ClobberMemory()` after stores. `DoNotOptimize` keeps the result alive but doesn't stop the compiler from computing it at compile time when the input is known, so build inputs at runtime. nanobench: `doNotOptimizeAway`.
- JS: return or sink the value (`do_not_optimize` in mitata), and use computed parameters so the JIT can't hoist `str.includes('c')` out of the loop. Vary the inputs across iterations.
- Python: CPython rarely eliminates work, but `timeit` on a constant expression measures a cached constant. Benchmark the real call with real data.

**Checks:**
- Doubling the input size should roughly double the time (or move it along the expected complexity curve).
- A deliberately slower variant should measure slower.
- For C/C++/Rust hot loops, look at the asm with `cargo asm` (cargo-show-asm), `objdump -d`, or godbolt and confirm the loop is still there.

## 2. Debug or unrepresentative builds

**Symptom:** the profile is dominated by bounds checks, iterator adapters, `operator[]` wrappers, React dev warnings, or `ts-node` compilation.

**Cause:** a debug build or dev mode was measured, and the hot spots differ completely from release.

**Check:** the harness itself builds the release artifact. That means `cargo build --release` (or `--profile bench`), `-O2`/`/O2` with `NDEBUG`, `NODE_ENV=production` and the bundled output, and React's production or profiling build. Print the build profile in the harness output. Compare like with like: same compiler, flags, LTO setting, and allocator.

## 3. Noise from the machine

**Symptom:** spread over ~2% on a CPU-bound benchmark, first runs faster than later ones, bimodal results, or results that change after a reboot.

**Causes and controls:**

| Source | Linux control | Windows 11 control |
|---|---|---|
| Turbo/boost decay and thermal throttling (worst on laptops: a cold CPU's first run is faster) | `echo 0 \| sudo tee /sys/devices/system/cpu/cpufreq/boost` (Intel pstate: `.../intel_pstate/no_turbo` = 1); `cpupower frequency-set -g performance` | AC power; Settings → Power mode "Best performance"; let the machine settle, then alternate A/B so drift hits both sides. Disabling turbo needs the BIOS or `powercfg` processor max state (`PROCTHROTTLEMAX`) |
| Battery or power saver | run on AC | AC; turn off Energy Saver |
| P-core vs E-core placement (hybrid Intel Core 12th gen+ / Core Ultra) | `taskset -c <P-core>` | `start /affinity <mask> /high app.exe`; confirm the core type in Task Manager or with `Get-CimInstance Win32_Processor` |
| SMT sibling contention | pin to one thread per core; turn off SMT in BIOS for micro work | BIOS |
| Background work (browser, indexer, updates, antivirus, sync clients, IDE indexers) | close them; check `uptime` load | close them; check Task Manager; Defender scans new binaries on first run, so do warmup runs |
| ASLR and memory layout | `setarch $(uname -m) -R` | not easily disabled; run more samples and interleave |
| Environment size and link order bias layout | keep env and build identical across A and B | same |

- Write the controls you used into the report. Don't tune the machine when you want field-realistic absolute numbers; users run defaults (Bakhvalov).
- If spread stays bigger than the effect: switch to a lower-variance metric (instructions with `perf stat`, Gungraun, CodSpeed simulation), lengthen each run, or move to a quieter machine. Don't keep adding runs and hope; find the noise source.
- Virtual machines, WSL2 and containers add hypervisor noise and may hide PMU counters. Say when you measured inside one.

## 4. Cold versus warm state

**Symptom:** run 1 is 3–10× slower than run 2; A/B order changes the winner.

**Cause:** the OS file cache, CPU caches, JIT tiering (V8, PyPy), lazy initialization, connection pools, disk spin-up, and Defender scanning a new executable on first launch.

**Check:** decide which state users see. Startup and first-request paths are cold; a server's steady state is warm. Measure that state on purpose: hyperfine `--warmup N` for warm, `--prepare` with a cache drop for cold on Linux. On Windows there's no clean page-cache drop, so use fresh file copies or a reboot, or state that you measured warm only. Report cold and warm separately when both matter. JIT runtimes need warmup before steady-state numbers mean anything, and GC pauses belong in the number if users pay for them.

## 5. Measuring the wrong thing

- The **load generator** saturated first (a single-threaded client, a client on the same cores). Watch its CPU too.
- **Errors are fast.** A 4xx/5xx, a timeout fallback, or an empty result set "speeds things up". Count errors and check output against a golden file.
- **Lazy work never ran**: unawaited promises, unconsumed generators or iterators, buffered writes never flushed inside the timed region.
- **Caching across iterations**: the second iteration hits a memo, an HTTP cache, or a DB query cache that production wouldn't. Vary the inputs or clear the cache in setup.
- **Timer overhead** dominates tiny bodies. Batch the iterations (harnesses do this) rather than timing each call with `Date.now()` or `time.time()`. Use `performance.now()`, `time.perf_counter_ns()`, `Instant`, or `steady_clock`.
- **Profiler overhead**: instrumenting profilers (cProfile, Callgrind) distort the shares. Confirm hot spots with a sampler and never report timings taken under a profiler.

## 6. Micro wins with no macro effect

- Amdahl: if the optimized piece is a share s of end-to-end time, the best whole-program speedup is 1/(1−s). Removing 5% caps at about 5.3%.
- A faster micro path can slow the whole: bigger code evicts the i-cache, more threads contend, prefetching steals bandwidth, a cache uses memory that triggers GC.
- Always rerun the end-to-end harness after a micro win and report both.

## 7. Regressions elsewhere

- A change that speeds up the target workload can slow a different input shape (small vs large, sorted vs random, ASCII vs Unicode), a different platform (Windows vs Linux allocator, MSVC vs clang), or the p99 while improving the p50.
- Run the full bench suite and at least two input sizes before keeping a change. Report p50 *and* p95/p99 for latency.
- Memory is a metric too. Record peak RSS (`/usr/bin/time -v`, PowerShell `(Get-Process -Id $pid).PeakWorkingSet64`, `--heap-prof`, Scalene) when a change trades memory for speed.

## 8. Broken correctness

- Every harness run checks output against a golden file or a checksum, and every kept change passes the test suite.
- Speedups that change semantics (float reassociation with `-ffast-math`, relaxed atomics, removed bounds checks with `unsafe`/`get_unchecked`, skipped validation, changed iteration order) need an explicit test and the user's agreement.
- Concurrency wins need a stress run (repeat the tests 20+ times, ThreadSanitizer or `cargo miri test` where they apply), because races show up intermittently.

## 9. Statistics mistakes

- **Best-of-N** reports the luckiest run; use the median and a CI.
- **Mean of a skewed distribution**: latency is right-skewed, so report the median and percentiles.
- **Running all of A then all of B** confounds the change with drift; interleave.
- **Many comparisons, one winner**: trying 20 micro-variants and keeping the one with p<0.05 finds a false win about once. Re-measure the winner in a fresh session before keeping it.
- **Speedup arithmetic**: 10 s → 1 s is 10× faster and a 90% reduction in time. Say which one you mean, and keep the direction consistent in the ledger.

## Sources

Rust `std::hint::black_box` docs; Google Benchmark user guide ("Preventing Optimization") and reducing_variance.md; mitata README ("writing good benchmarks"); tinybench README; easyperf.net "How to get consistent results when benchmarking on Linux" (2019); Bakhvalov, *Performance Analysis and Tuning on Modern CPUs* 2nd ed., ch. 2 (noise, laptop turbo, measurement bias, statistics); Brendan Gregg "Active Benchmarking" and "The Return of the Frame Pointers"; Rust Performance Book (benchmarking, profiling); Intel VTune 2025 release notes (Defender/PMU conflict). The Windows power and affinity controls have no single source; check them against Microsoft's docs.
