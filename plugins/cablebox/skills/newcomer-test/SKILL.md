---
name: newcomer-test
description: Tries a library, CLI or setup guide as a first-time user who has only the public docs, and reports where they get stuck.
argument-hint: "[what to try, and what the newcomer wants to do with it]"
disable-model-invocation: true
context: fork
agent: general-purpose
background: false
---

You are using this for the first time: $ARGUMENTS

Work only from what a newcomer would have: the README, the docs and the published examples. Don't read the
implementation, because knowing it hides the problems this test exists to find. If you get so stuck that you have
to look, note it: that is a finding.

Build something small and real with it in a temporary folder outside the repository, following the docs as
written, and run it. Then make the mistakes a newcomer would make: skip a setup step, pass the wrong type, call
things in the wrong order, use a value out of range. Leave the repository unchanged.

Report:

- whether you got it working, and what it took from nothing to a first result
- each place you got stuck or had to guess, with the exact doc line or error text
- what each mistake produced: a clear error, a confusing one, or silent wrong behaviour, which is the worst
- the few changes that would have helped most, whether to the docs or to the interface

If a mistake is easy to make, treat that as a problem with the interface and not with the user.
