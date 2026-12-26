# Tools matrix

Commands checked against upstream docs in December 2026. Run `<tool> --help` if a flag fails, since tools change. Sources are listed at the end.

## Pick by question

| Question | Linux | Windows 11 | Any OS |
|---|---|---|---|
| Is a whole command faster? | hyperfine | hyperfine | hyperfine |
| Where does CPU time go? | `perf record -g`, samply | samply, WPR + WPA, VTune, Superluminal | language profiler (below) |
| Why is the hot loop slow (cache, branch, front end)? | `perf stat`, VTune/μProf TMA | VTune (Intel), AMD μProf | nanobench counters (Linux) |
| Is it waiting rather than computing? | off-CPU: `perf sched`, `offcputime` (bcc) | WPA CPU Usage (Precise), wait analysis | Tracy zones |
| Where does memory go? | heaptrack, DHAT, Valgrind massif | WPA heap (VirtualAlloc/Heap), VS Diagnostic Tools | dhat-rs, Scalene, `node --heap-prof` |
| Is the GPU the limiter? | Nsight Systems | Nsight Systems, PIX timing capture | RenderDoc / Nsight Graphics per frame |
| Did a PR regress perf? | Gungraun, CodSpeed, Bencher | Bencher (wall time) | pytest-benchmark compare, criterion baselines |

## Whole programs: hyperfine

```sh
hyperfine --warmup 3 --runs 20 -N './old input.csv' './new input.csv' --export-json h.json --export-markdown h.md
hyperfine --warmup 3 -N --parameter-list branch main,perf --setup 'git switch {branch} && cargo build --release' './target/release/app in.csv'
hyperfine -N --prepare 'sync; echo 3 | sudo tee /proc/sys/vm/drop_caches' './app'
python scripts/welch_ttest.py h.json
```

- Recent hyperfine runs commands without a shell by default (`-N`/`--shell=none`). Use `-S` for pipes, `&&` or globs; on Windows that shell is `cmd.exe`. `--setup` and `--prepare` always use a shell.
- The first command is the reference. The output gives mean ± σ, min…max, and flags outliers. For the statistical test, use `welch_ttest.py` and `advanced_statistics.py` from the repo's `scripts/` folder.
- Windows has no single cold-cache command. Use a fresh file copy per run in `--prepare`, or report warm only and say so.

## Rust

```toml
# Cargo.toml
[profile.release]
debug = "line-tables-only"
[profile.bench]
debug = "line-tables-only"
[[bench]]
name = "parse"
harness = false
```

```sh
cargo bench --bench parse -- --save-baseline main
cargo bench --bench parse -- --baseline main
cargo bench -- --test
RUSTFLAGS="-C force-frame-pointers=yes" cargo build --release
samply record ./target/release/app in.csv
cargo flamegraph --bin app -- in.csv
```

- On Windows set `$env:RUSTFLAGS="-C force-frame-pointers=yes"`.
- criterion uses `--save-baseline`/`--baseline` and reports a CI and a p-value. divan reports fastest/slowest/median/mean; use `#[divan::bench(args = [..])]`.
- Wrap inputs and outputs: `black_box(f(black_box(&input)))`. `black_box` is best-effort, so also check the asm or the iteration time scaling (pitfalls.md).
- cargo-flamegraph backends: perf on Linux, xctrace on macOS, blondie (built in) or DTrace on Windows. The Windows backends need an elevated shell.
- Build settings worth one A/B each: `codegen-units = 1`, `lto = "thin"` or `"fat"`, `panic = "abort"`, PGO. The Rust Performance Book reports LTO at 10–20%+ on some programs, so measure, don't assume.
- Memory: `dhat-rs` (cross-platform, small code change), DHAT/heaptrack on Linux.
- Instruction-count benchmarks for CI: **Gungraun** (formerly iai-callgrind), Linux + Valgrind: `cargo bench --bench gungraun_parse`.

## C / C++

```sh
cmake -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo
./build/bench --benchmark_repetitions=10 --benchmark_enable_random_interleaving=true --benchmark_out=new.json --benchmark_out_format=json
python tools/compare.py benchmarks old.json new.json
perf stat -e cycles,instructions,cache-misses,branch-misses ./app
perf record -g --call-graph dwarf ./app && perf report
taskset -c 2 ./build/bench
```

- MSVC: use `/O2 /Zi` and link with `/DEBUG /OPT:REF /OPT:ICF` so you get PDB symbols for profilers.
- Google Benchmark: put `benchmark::DoNotOptimize(result)` on every result and `benchmark::ClobberMemory()` after writes. `DoNotOptimize` forces the result to exist but does **not** stop the compiler from folding a constant input, so feed inputs that aren't known at compile time. `compare.py` runs a Mann-Whitney U test.
- nanobench: `ankerl::nanobench::Bench().minEpochIterations(n).run("x", [&]{ ankerl::nanobench::doNotOptimizeAway(f()); });`. It prints err%, plus ins/op, cyc/op, IPC and branch-miss% on Linux.
- Linux 6.x top-down analysis: `perf stat -M TopdownL1 ./app` (metric-group names vary by CPU; list them with `perf list metricgroup`).
- VTune CLI: `vtune -collect hotspots -r r1 -- ./app`, `vtune -collect uarch-exploration -r r2 -- ./app`, `vtune -report summary -r r1`.
- Tracy: add `ZoneScoped;` to functions, define `TRACY_ENABLE`, connect the Tracy GUI. Good for frame-based apps and for locks or waits, which samplers miss.
- Superluminal (Windows/Linux, commercial): attach or launch from the GUI; it resolves PDBs automatically.

## Windows-native profiling (any language with PDBs or symbols)

```bat
wpr -profiles
wpr -start CPU -filemode
app.exe in.csv
wpr -stop trace.etl
wpa trace.etl
samply record -a
```

- Run from an elevated prompt. `-filemode` writes to disk instead of a ring buffer. Open the `.etl` in WPA → CPU Usage (Sampled) for hot stacks, CPU Usage (Precise) for waits and context switches. Set the symbol path to the Microsoft server plus your PDB dir.
- samply on Windows: `samply record app.exe`, or `-a` for all processes. Microsoft symbols come preconfigured. Results open in the Firefox Profiler UI.
- VTune on Core Ultra (Meteor, Lunar, Arrow, Panther Lake) is supported by 2025.x. Hardware event sampling can fail while Defender real-time protection holds the PMU (Intel known issue). Fall back to `-collect hotspots -knob sampling-mode=sw` (user-mode sampling) rather than disabling security software yourself.

## Node / TypeScript

```sh
NODE_ENV=production node --cpu-prof --cpu-prof-dir=prof dist/main.js
node --heap-prof dist/main.js
npx 0x -o dist/main.js
node --expose-gc bench.mjs
```

- On Windows PowerShell set `$env:NODE_ENV="production"` first.
- Open `.cpuprofile` in Chrome DevTools → Performance → Load profile, or in speedscope. `--cpu-prof` has been stable since Node 22.4 and 20.16.
- Benchmark the compiled JS (`tsc`/bundler output), not `ts-node`/`tsx`, whose transpile cost pollutes the number.
- mitata:
  ```js
  import { bench, run, do_not_optimize } from 'mitata';
  bench('parse', function* () {
    yield { [0]() { return makeInput(); }, bench(x) { do_not_optimize(parse(x)); } };
  }).gc('inner');
  await run();
  ```
  Computed parameters (`[0]()`) stop loop-invariant hoisting. A `!` next to a result means the work was likely eliminated as dead code.
- tinybench: `const b = new Bench({ time: 1000, warmupTime: 200 }); b.add('parse', () => parse(input)); await b.run(); console.table(b.table());` and return the result from the task.

## Python

```sh
py-spy record -o prof.svg --native -- python -m app in.csv
py-spy record --format speedscope -o prof.json --pid 12345
py-spy top --pid 12345
scalene --cli --cpu --memory app.py
pytest --benchmark-only --benchmark-autosave
pytest --benchmark-only --benchmark-compare --benchmark-compare-fail=median:5%
python -X importtime -c "import app" 2> import.log
```

- py-spy works on Linux, macOS, Windows and FreeBSD and samples out of process, so it's safe in production. Add `--native` for C extensions and `--subprocesses` for workers. Use `--gil` to see only GIL holders.
- Scalene splits Python time from native time and reports memory and copy volume, so use it to decide "vectorize or move to native?". On Windows run it natively or under WSL2.
- pytest-benchmark: use `benchmark.pedantic(f, args=(x,), rounds=20, warmup_rounds=2)` for expensive calls, and `--benchmark-disable-gc` only if production GC behavior doesn't matter.

## Web frontend

- Chrome DevTools → Performance: record with 4× CPU throttling plus Slow 4G or Fast 4G and a mobile viewport. Read Long Tasks, Interactions (INP breakdown) and the LCP element.
- React: use the DevTools Profiler tab or `<Profiler id onRender>`. Profiling is off in production builds, so use the profiling build (`react-dom/profiling`) and never compare a dev build against prod.
- Lab gates: `npx @lhci/cli autorun`, and `lhci assert --preset=lighthouse:recommended --budgetsFile=budgets.json`. Bundle gates: `npx size-limit`, `npx size-limit --why`. Details in web-vitals.md.

## GPU

- **Nsight Systems** (Win/Linux): `nsys profile -t cuda,nvtx,osrt,dx12,vulkan -o run ./app` and `nsys stats run.nsys-rep`. Start here to see whether the CPU or GPU is the limiter, and whether there are queue bubbles or sync stalls.
- **Nsight Graphics** (Win/Linux): GPU Trace and frame debugging for D3D12, Vulkan, OpenGL.
- **PIX** (Windows, D3D12): timing captures show CPU and GPU together; GPU captures give per-draw cost and counters.
- **RenderDoc** (Win/Linux, MIT, v1.47): single-frame capture and inspection. Use it for correctness and per-draw state; its timings are coarse.
- Add markers (NVTX ranges, `PIXBeginEvent`, Tracy GPU zones) so the trace maps to your passes.

## CI regression gates

| Gate | Metric | Where it works | Command / config |
|---|---|---|---|
| Gungraun (ex-iai-callgrind) | instructions, est. cycles, cache sim | Linux + Valgrind; stable on shared VMs | `cargo bench --bench <gungraun bench>`, with a regression limit set in the bench config |
| CodSpeed | simulated cycles (CPU simulation), walltime on macro runners, memory | GitHub/GitLab CI; Rust, C++, Python, Node, Go | `codspeed` action around `cargo codspeed run` / `pytest --codspeed` / vitest plugin |
| Bencher | any metric from many harnesses | any CI; you own the thresholds | `bencher run --threshold-measure latency --threshold-test t_test --threshold-upper-boundary 0.99 "cargo bench"` |
| pytest-benchmark | wall time | dedicated runner | `--benchmark-compare --benchmark-compare-fail=median:5%` |
| Google Benchmark | wall/CPU time | dedicated runner | `compare.py` U-test on JSON from base and head |
| criterion | wall time | dedicated runner | `--save-baseline main` on main, `--baseline main` on PRs |
| size-limit / LHCI | bytes, Lighthouse scores | any CI | see web-vitals.md |

Wall time on shared cloud runners drifts with neighbors and host hardware, so prefer instruction-count gates there. Set every threshold above the spread you observed on that runner across ≥5 runs of an unchanged commit.

## Sources

hyperfine README (github.com/sharkdp/hyperfine); Google Benchmark user_guide.md, reducing_variance.md, tools.md; nanobench README; divan README; criterion.rs book "analysis"; Rust Performance Book (nnethercote.github.io/perf-book: benchmarking, profiling, build-configuration, general-tips); std::hint::black_box docs; samply README; flamegraph-rs README; py-spy README; Scalene README; pytest-benchmark usage docs; Node.js CLI docs; 0x README; mitata README; tinybench README; Tracy README; Superluminal site; Microsoft WPR command-line docs; Intel VTune 2025 release notes and EBS user guide; Nsight Systems user guide; PIX introduction; renderdoc.org; Gungraun README; Bencher thresholds docs; CodSpeed docs (quickstart, CPU simulation); React Profiler docs; Lighthouse CI configuration docs; size-limit README.
