---
name: spec
description: Turns a rough idea into a spec that a fresh session can build from, asking only what the code can't answer.
argument-hint: "[what you want to build]"
disable-model-invocation: true
---

Write a spec for: $ARGUMENTS

A different session will build from this file without seeing our conversation. The spec is finished when that
builder has no decision left that would change the result.

Look up facts in the code and docs yourself. Ask me about intent, preferences and trade-offs, since only I know
those. Ask the independent questions together, each with the answer you recommend, so I can reply "yes" to most
of them. If the purpose is unclear, settle that before the rest.

Save it where this repository keeps plans, or in `docs/specs/` if it has no such place. Cover:

- the problem, and why it's worth solving now
- what will be true when it's done, and the command or observation that shows each point
- what is deliberately left out
- decisions, with mine kept apart from the ones you made for me
- the work, split into pieces that can each be checked alone, with exact names and formats where two pieces meet
- the inputs or conditions most likely to break it, and what should happen for each

Then read it once as the builder. Fix what you would have to guess, and tell me about any guess that needs me.
