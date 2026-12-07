# Contributing to FOUNDRY

Start with [ROADMAP.md](ROADMAP.md) and [AGENTS.md](AGENTS.md). AF-001 is the standalone implementation candidate; use the current roadmap and status before advancing.

Open one focused PR per milestone or corrective change. Record the starting main commit/tree and the intended acceptance criteria. For defects, include a minimal reproducible case, expected versus actual behavior, affected identities and a regression. Use original or rights-cleared fixtures; keep private inputs and derivatives outside the public repository. Keep imports narrow, preserve licences and record donor provenance. Avoid speculative dependencies and unrelated changes.

## Verification

Use [standalone verification commands](docs/USAGE.md), including native Bun regressions, uv-based verification, real Blender CLI smoke and actual browser smoke. Separate source-only and historical observations from native execution. Later PRs should record exact tested head, tool versions, commands, results and limitations. Report historical or simulated evidence separately from execution. Maintain explicit NOT RUN for missing evidence.

Review all changes against the qualification contract. Do not merge, tag, release, publish assets or change downstream repositories without maintainer authorization. A green test result does not substitute for visual review, intended-use approval or redistribution rights.

Use [SECURITY.md](SECURITY.md) for sensitive vulnerability reporting. Do not include credentials or private assets in issues or review comments.
