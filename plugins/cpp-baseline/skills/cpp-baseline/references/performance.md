# Performance reference: data-oriented checklist and profiling workflow

Read this before optimizing anything, before writing per-frame or per-element code, and before claiming a speedup. The Core Guidelines rule applies throughout: "Don't make claims about performance without measurements" (Per.6).

## 1. Profiling workflow

1. **Reproduce.** Pick a fixed scene, save or ROM, seed and camera path, and a frame count. Turn off vsync and frame caps (raylib: don't call `SetTargetFPS`, or set it to 0; Vulkan: `VK_PRESENT_MODE_IMMEDIATE_KHR` or `MAILBOX`).
2. **Build for profiling.** Use RelWithDebInfo with `-fno-omit-frame-pointer` (MSVC: `/Zi` plus `/DEBUG` on the linker; frame pointers are on by default on x64), and the same optimization level you ship. Never profile Debug or sanitizer builds.
3. **Get the frame picture first.** Add Tracy: `ZoneScoped` / `ZoneScopedN("name")` in systems, `FrameMark` once per frame, and `TracyAlloc`/`TracyFree` (or `TracySecureAlloc`) if allocation is suspected. For GPU zones use Tracy's Vulkan/OpenGL contexts, RenderDoc or Nsight Graphics. Find whether the bottleneck is the CPU main thread, CPU workers, GPU or present.
4. **Then sample.** Use perf (`perf record -g --call-graph=fp`, `perf report`) on Linux, Superluminal or the Visual Studio profiler on Windows, and VTune or AMD uProf for microarchitecture work (cache misses, branch mispredicts, port pressure). `perf stat -e cache-misses,branch-misses` is a quick first look.
5. **Form one hypothesis**, make one change, and re-measure on the same scenario. Record the median and spread of frame times over at least a few hundred frames, not a single number.
6. **Micro-benchmark only once you have isolated the kernel.** Use Google Benchmark (`benchmark::DoNotOptimize`, `ClobberMemory`) or nanobench (`ankerl::nanobench::doNotOptimizeAway`). Use realistic data sizes, both cold and warm, and pin the CPU governor if you can.
7. **Report it**: the before and after numbers, the machine, the build type, and what you didn't measure.

## 2. Data-oriented checklist

Layout
- [ ] Know the hot loop's access pattern before choosing a container. Ask which fields are read, how many elements there are, and how often.
- [ ] Use SoA (`std::vector<float> x, y, z;`) when a system streams over a few fields of many entities. Use AoS when code touches most fields of one entity at a time. A hybrid (AoSoA, or chunks of 8–16) suits SIMD.
- [ ] Split hot fields from cold ones. Move rarely used data (names, debug info, editor state) into a parallel cold array.
- [ ] Keep data contiguous: `std::vector`, `std::array`, flat arrays, `std::flat_map`, or open-addressing hash maps. Avoid `std::list`, `std::map` and `std::unordered_map<K, big V>` on hot paths.
- [ ] Use 32-bit indices or generational handles instead of pointers between objects. They are smaller, relocatable, serializable, and survive vector growth.
- [ ] Shrink types: `std::uint8_t`/`std::uint16_t` enums, bitfields or bitsets for flags, `float` rather than `double` unless precision demands it. Check with `static_assert(sizeof(T) == N)`.
- [ ] Order members largest to smallest to cut padding, and `static_assert` sizes for anything that is uploaded to the GPU or written to disk.

Allocation
- [ ] No heap allocation per frame in steady state. Verify it with Tracy memory zones or an allocation counter in a test.
- [ ] `reserve` when the count is known, and reuse scratch vectors with `clear()`, which keeps the capacity.
- [ ] Use a frame or arena allocator for transient data (`std::pmr::monotonic_buffer_resource` over a reused buffer), reset once per frame.
- [ ] Use small-buffer containers for small, bounded collections: SSO strings, `absl::InlinedVector`/`boost::small_vector`, or `std::inplace_vector` (C++26; check `__cpp_lib_inplace_vector`). Ask before adding a dependency.
- [ ] Build strings only off the hot path. Use `std::format_to` into a reused buffer, and intern IDs as integers.

Access and branches
- [ ] Iterate in memory order. In a flat voxel chunk `index = x + z*W + y*W*D` (or whatever the codebase uses), make the innermost loop index adjacent memory.
- [ ] Sort or partition by type or state so each loop is branch-light (for example, process all active entities, then all sleeping ones). Don't branch per element on a type tag.
- [ ] Replace per-element virtual calls with per-type arrays, `std::variant` batches, or a `switch` over a dense opcode.
- [ ] Hoist invariant work, such as lookups and `size()` through an aliasing pointer, out of loops. Use `const` locals so the compiler can prove there is no aliasing.
- [ ] Use `[[likely]]`/`[[unlikely]]` only after a profile shows a mispredict problem.

SIMD and compute
- [ ] Write simple loops over contiguous `float`/`int` data first, and confirm vectorization with `-fopt-info-vec-missed` (GCC), `-Rpass-missed=loop-vectorize` (Clang) or `/Qvec-report:2` (MSVC).
- [ ] If the loop doesn't vectorize: remove aliasing (copy to locals), avoid calls in the body, use SoA, and align to 16/32 bytes.
- [ ] Explicit SIMD: `std::simd` (C++26, experimental in GCC 16 libstdc++, gated), `std::experimental::simd` (GCC 11+), or intrinsics behind a tiny wrapper with a scalar fallback and a test that compares the two.
- [ ] Use `constexpr` tables for decode and lookup work (emulator opcode tables, trig LUTs only if measured faster than `std::sin`).

Threads
- [ ] Use a job system or a thread pool sized to the hardware, and avoid spawning threads per frame.
- [ ] Give each job its own output range and merge at a sync point. Don't share writes to the same cache line (pad to 64 bytes).

## 3. Domain notes

**raylib**
- Load textures, models, shaders and fonts once and `Unload*` them on shutdown. Never `LoadTexture` or `LoadFont` inside the frame loop.
- Batch: draw many sprites from one atlas with `DrawTexturePro`/`DrawTextureRec`, and use `DrawMeshInstanced` for repeated meshes. Watch draw calls in RenderDoc.
- Keep `TextFormat` (static internal buffer, limited count) out of hot loops, and don't hold its result across calls.

**Vulkan**
- Use 2–3 frames in flight, each with its own command pool and buffers, descriptor sets or pool, and uniform ring slice. Reset per frame; don't free and reallocate.
- Use VMA for memory. Sub-allocate big blocks, upload through a staging buffer with batched copies, and keep persistently mapped buffers for dynamic data.
- Build pipelines up front and use a `VkPipelineCache`. Never compile pipelines mid-frame. Turn validation layers on in Debug and off in profiling builds.
- Keep pipeline barriers minimal and batched, and use synchronization2 if available.

**Voxel engines**
- Store chunks as a flat array (for example 32³ or 16×256×16) plus palette compression for memory. Never use `unordered_map<ivec3, Block>` per voxel.
- Mesh on worker threads (greedy or binary meshing) into reused vertex buffers, then upload on the render thread. Rebuild only dirty chunks, plus neighbours on border edits.
- Keep chunk lookups O(1): a flat ring buffer or region array keyed by chunk coordinates.

**Emulators**
- Dispatch with a `switch` over a dense opcode, or a `constexpr` table of function pointers. Avoid a virtual call per instruction. Use computed goto only behind a compiler check.
- Map memory through a page table (an array of pointers or offsets per page) for fast reads, with a slow path for I/O registers.
- Use fixed-width unsigned types for registers. Wrapping is intended there, so keep it in unsigned types and use `std::rotl`, `std::byteswap` (C++23) and `std::bit_cast` instead of hand-rolled punning.
- Schedule by cycle counts in batches instead of synchronizing every component on every cycle, unless accuracy requires it.
