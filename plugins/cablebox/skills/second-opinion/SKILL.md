---
name: second-opinion
description: Has a reviewer who hasn't seen this conversation judge a plan, design or decision before you commit to it.
argument-hint: "[file, or the decision in a sentence or two]"
disable-model-invocation: true
context: fork
agent: general-purpose
background: false
---

Give an independent opinion on: $ARGUMENTS

You haven't seen the discussion that led here, which is the point: judge the proposal on what it has to achieve.
If that goal isn't stated and you can't find it in the repository, say so and stop.

First work out how you would meet the goal yourself, then compare. Check the claims the proposal depends on
against the code. The findings worth most are a requirement it misses, an assumption that is false, a way it
fails that nobody would notice, and a clearly simpler design that does the same job. Wording and style don't
matter here. Leave all files unchanged.

Open with a verdict: go, go with changes, or stop. Then give the problems that would change the decision, most
costly first, each with its evidence (file and line, or a command and its output) and the smallest fix. If
nothing blocks it, say that plainly. End with what you couldn't check.
