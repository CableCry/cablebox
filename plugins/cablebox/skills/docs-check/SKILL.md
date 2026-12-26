---
name: docs-check
description: Checks every claim in a README or docs page against the code and reports the ones that are wrong.
argument-hint: "[docs files]"
disable-model-invocation: true
context: fork
agent: general-purpose
background: false
---

Check these docs against the code: $ARGUMENTS

If no file is named, check the repository's README.

Take each claim that code can settle: commands, flags, names, defaults, limits, paths, links to files, error
messages and described behaviour. Find what settles it. Run a documented command when it is safe and local; for
one that installs, publishes, deletes or costs money, read the code behind it instead. Change nothing.

Report the wrong claims first, each with the doc's file, line and words beside what the code says. Then list
claims you couldn't settle and what you tried. Finish with how many claims you checked. Tone and completeness are
someone else's job. When docs and code disagree, don't assume the code is right: say which one looks intended if
the history or tests show it.
