---
name: perf-loop
description: Makes code measurably faster or smaller by profiling, changing one thing, and comparing against a baseline with statistics. Use when asked to speed something up, cut latency, memory, startup time or bundle size, benchmark two versions, or find a performance regression, and before reporting any speedup number.
---

Improve one number and prove it. A speedup that can't be told apart from noise is a finding of "no measurable
difference", and that is a useful answer.

## Set up the measurement

Agree on the metric, the workload and the target. Reproduce the slowness at a realistic size before changing
anything.

Build one command that compiles in release mode, runs the workload repeatedly, checks the output against a known
good copy, and prints the median and spread. Show that it can tell a deliberately slow version from the current
one. Then leave it alone: changing it midway makes earlier numbers useless.

Read [references/pitfalls.md](references/pitfalls.md) before trusting the first baseline, or when a result looks
too good. [references/tools.md](references/tools.md) has the profiler, benchmark and statistics commands for each
language and OS. For a web page, read [references/web-vitals.md](references/web-vitals.md).

## Work through ideas

Profile first, in a separate run from the one you report, since profilers add overhead. The profile gives the
ceiling: speeding up something that takes a fraction `s` of the time gains at most `1/(1-s)`.

Make one change at a time and measure it by alternating old and new runs, at least 10 pairs, so that heat and
background load affect both sides. Keep a change only when all of these hold:

- the 95% confidence interval excludes zero
- the gain is larger than the baseline's own spread
- the tests pass and the output still matches

Revert everything else completely. Profile again after each change you keep, because the bottleneck moves.

Log every attempt, including the reverted ones, in `perf-ledger.tsv` outside version control: the idea, the
evidence, before, after, the interval and the verdict. It stops a dead idea from being tried twice.

Stop at the target, when the remaining ideas can't beat the noise, or when the limit is something you don't
control. If the next gain needs a new dependency, a redesign or a change in behaviour, ask first.

## Report

Lead with the verdict and one number in this form:

> p50 export latency 41.2 ms to 33.0 ms (-19.9%, 95% CI -21.4% to -18.1%), median of 12 alternating runs per side

Then the workload, the machine and build, what changed and why it helped, and what you tried that didn't.
