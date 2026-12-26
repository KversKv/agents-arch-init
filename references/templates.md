# Reference: Templates & Thin Tool Adapters

Read this reference when customizing generated files, adding optional docs, or wiring thin IDE/agent adapters.

## Contents

1. [Root `AGENTS.md` Structure](#1-root-agentsmd-structure)
2. [Submodule `AGENTS.md` Template](#2-submodule-agentsmd-template)
3. [Gotchas Index & Domain File Pattern](#3-gotchas-index--domain-file-pattern)
4. [Thin IDE / Agent Adapters](#4-thin-ide--agent-adapters)
5. [Project-Local Skills to Consider](#5-project-local-skills-to-consider)
6. [ADR Template (`docs/ai/decisions/NNN-slug.md`)](#6-adr-template)

---

## 1. Root `AGENTS.md` Structure

Keep root `AGENTS.md` under ~8–10 KB so its always-on token cost stays low. Required sections in order:

1. **Loading Decision SOP** (4–6 numbered steps):
   - Identify target submodule path(s).
   - Read nearest `AGENTS.md` along the path top-down (lower overrides upper) and report `Read <path>/AGENTS.md`.
   - Look up the Dispatch Index Table; read only matched `Must-Read` docs (union for multi-match; add `04_ARCHITECTURE` for cross-layer work).
   - For pitfalls: read `docs/ai/03_GOTCHAS.md` index first, then read **only** matched `docs/ai/gotchas/<domain>.md`.
   - Follow `@see` links and `.agents/skills/` on demand. Never preload all docs.
2. **Closeout Maintenance Rules (Anti-Bloat)**:
   - Update only the `AGENTS.md` level actually modified; cross-module pitfalls go to `docs/ai/gotchas/<domain>.md` + index `§N`.
   - Three Don'ts: don't repeat parent red lines or gotcha bodies (`@see 03§N` only); don't write feature manuals or restate source code; don't record incident diaries (keep only active constraints).
   - Size budgets: bullet ≤ 300 chars; router `AGENTS.md` ≤ 4 KB; leaf `AGENTS.md` ≤ 5 KB; `memory.md` ≤ 5 KB; extract long tables/protocols to sibling `REFERENCE.md`.
   - Machine-checkable rules belong in lint/tests, not prompt text.
3. **Hard Red Lines** (numbered `#1..#N`, 8–15 items max):
   - Numbering is stable so `08_CHECKLISTS.md` and code reviews can cite `#N` without copying prose.
   - Include only high-blast-radius invariants (layering, safety/hardware/data-loss, secrets/VCS hygiene, commit policy, non-lintable conventions).
4. **Submodule Map** (Markdown table):
   - Columns: `Module Path | Responsibility | Local AGENTS.md | Deep Topics (@see)`.
   - Must cover every on-disk `AGENTS.md` (either directly or via a mapped parent directory).
5. **Run / Build / Quality Gate**:
   - Exact single-screen commands for local run, build, lint, typecheck, unit/integration tests, and doc-guard check.
6. **Dispatch Index Table**:
   - Columns: `Task Type | Must-Read | Optional`.
   - Point repeatable procedures to `.agents/skills/<name>` rather than giant guide docs.
7. **Shell & Edit Quick Notes** (optional, 2–4 bullets):
   - OS/shell syntax pitfalls (e.g., PowerShell 5.1 vs bash) and safe large-file edit rules.

---

## 2. Submodule `AGENTS.md` Template

Target ≤ 4 KB if the directory has child `AGENTS.md` (router), ≤ 5 KB if leaf.

```markdown
# <module/path> — Local AI Guidance

> Applies locally; inherits [root AGENTS.md](../AGENTS.md) [and parent].
> Covers <1-line scope>.

## Loading Pointers

- Related module → [path/AGENTS.md](../path/AGENTS.md)
- Deep topics → @see [04_ARCHITECTURE](../docs/ai/04_ARCHITECTURE.md) · ADR [001](../docs/ai/decisions/001-ai-collab-architecture.md)
- Cross-module pitfalls → @see [03_GOTCHAS](../docs/ai/03_GOTCHAS.md) §N

## Responsibilities & Boundaries

- Owns: <core responsibility>.
- Allowed dependencies: <upstream/sibling packages>.
- Forbidden dependencies: <explicit bans, e.g., no UI framework, no direct DB access>.

## Public Contracts

- Entrypoints / exports: `<symbol>` (`file.ext`) — <contract>.
- State / lifecycle invariants: <e.g., idempotency, cleanup, thread/async safety>.

## Local Conventions & Pitfalls

- <Non-obvious rule that changes agent decisions> (@see 03§N).
- <Long field tables / wire protocols → extract to [REFERENCE.md](./REFERENCE.md)>.
```

---

## 3. Gotchas Index & Domain File Pattern

**`docs/ai/03_GOTCHAS.md` (Index ONLY)**:
- Header: `> 📌 When to read: Read this index first (1 line per item), then read ONLY the matched file under docs/ai/gotchas/. Never preload all domain files. §N IDs are permanent and never renumbered.`
- Table 1: Domain Files (`Domain | Scope | File`). Choose 4–8 domains matching the project (e.g., `runtime`, `concurrency`, `build_deploy`, `data_storage`, `ui_layout`, `network_api`, `hardware_io`, `testing`).
- Table 2: `| §N | Summary | Domain |` with strictly continuous `1..N`.

**`docs/ai/gotchas/<domain>.md`**:
- Each pitfall uses exact heading format: `## <N>. <Concise Title>` (matched by `check_ai_docs.py`).
- Structure each entry concisely: **Symptom / Root Cause → Rule / Fix → Reference file (relative link)**.
- When a domain file grows past ~25 KB / 15+ entries, split into two domains and update the index links — **keep all `§N` numbers unchanged**.

---

## 4. Thin IDE / Agent Adapters

Never copy Hard Red Lines into tool-specific rule files. Use a ≤ 15-line pointer adapter instead:

### `CLAUDE.md` (Claude Code)
```markdown
# Project AI Guidance (Thin Adapter)

**Single Source of Truth**: Read [AGENTS.md](./AGENTS.md) first and follow its Loading Decision SOP.
Do not preload all of `docs/ai/`; load only the nearest submodule `AGENTS.md` and matched topics.
```

### `.trae/rules/project-rules.md` (TRAE IDE)
```markdown
# Project Rules (Thin Adapter)

> **Single Source of Truth**: Root [AGENTS.md](../../AGENTS.md) owns the Loading SOP, Hard Red Lines, and Submodule Map.

1. Read [AGENTS.md](../../AGENTS.md) and inherit the nearest submodule `AGENTS.md` along the task path.
2. Load only matched topics from the Dispatch Index; check [03_GOTCHAS.md](../../docs/ai/03_GOTCHAS.md) index before reading any domain gotcha file.
3. On closeout, follow [08_CHECKLISTS.md](../../docs/ai/08_CHECKLISTS.md) Sync Matrix (and skill `closeout-sync`).
```

### `.cursor/rules/agents-router.mdc` (Cursor)
```markdown
---
description: Route AI tasks to AGENTS.md and progressive-disclosure docs
alwaysApply: true
---
Follow root `AGENTS.md` as the single source of truth for Loading Decision SOP, Hard Red Lines, and Submodule Map.
Inherit nearest submodule `AGENTS.md` along the edited path; never preload all files in `docs/ai/`.
```

### `.github/copilot-instructions.md` (GitHub Copilot)
```markdown
# Copilot Instructions (Thin Adapter)

Follow [AGENTS.md](../AGENTS.md) as the single source of truth for loading rules, hard red lines, architecture boundaries, and quality gates.
```

---

## 5. Project-Local Skills to Consider

Extract repeatable multi-step runbooks out of `docs/ai/` guides into `.agents/skills/<name>/SKILL.md` so guides stay thin reference docs:

- **`closeout-sync`** (universal — generated by `--with-skills`): Sync Matrix verification, doc distillation (ADR / gotcha domain / memory / commands), nearest `AGENTS.md` maintenance, quality gate execution, structured summary, commit discipline.
- **`release-version`** (universal): Single version source of truth, bump rules, pre-release checks, build/package verification, changelog/tag policy.
- **Domain-specific skills** (create only for recurring high-ceremony workflows):
  - Backend / microservices: `add-api-endpoint`, `add-db-migration`, `add-background-job`
  - Frontend / desktop: `add-ui-page`, `add-shared-component`
  - Hardware / embedded / SDK: `add-device-driver`, `add-protocol-codec`
  - Monorepo: `add-workspace-package`

---

## 6. ADR Template

Path: `docs/ai/decisions/NNN-short-slug.md` (zero-padded 3 digits, monotonic).

```markdown
# ADR NNN - <Decision Title>

- **Status**: Proposed | Accepted | Superseded by ADR MMM
- **Date**: YYYY-MM-DD
- **Scope**: <affected directories/files>
- **Related**: <relative links to ADRs / docs>

## Context
<Problem, constraints, and forces at the time of decision.>

## Decision
<Clear, numbered decisions.>

## Consequences
- **Positive**: ...
- **Trade-offs / Follow-ups**: ...
```
