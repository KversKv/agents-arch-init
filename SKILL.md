---
name: agents-arch-init
description: >-
  Bootstrap, retrofit, or audit a scalable, progressive-disclosure AGENTS.md AI collaboration
  architecture for medium-to-large software repositories across any language or tech stack.
  Use when setting up AI guidance for a new large project, migrating bloated monolithic rule
  files (AGENTS.md / CLAUDE.md / .cursorrules / docs) into a four-piece system (Root Router +
  nested submodule AGENTS.md + indexed docs/ai/ + skills + CI doc guards), or auditing an
  existing AGENTS.md hierarchy. Do not use for small single-file scripts or routine feature
  work within an already configured repository.
license: MIT
metadata:
  short-description: Bootstrap scalable AGENTS.md AI docs and guards
---

# AGENTS.md Architecture Initializer

Build a maintainable, low-token, CI-guarded AI collaboration system for medium-to-large codebases.

## Core Architecture (Four-Piece Division of Labor)

Assign every piece of knowledge to exactly one home so rules never duplicate or drift:

| Layer | Owns | Must NOT Contain |
|---|---|---|
| **Root `AGENTS.md`** | Loading Decision SOP, Single Source of Truth Hard Red Lines, Submodule Map, Dispatch Index, Quality Gate commands, Anti-Bloat rules | Deep tutorials, module internals, changelogs, rules already enforced by linter/CI |
| **Nested `*/AGENTS.md`** | Module responsibilities, dependency boundaries, public contracts, local conventions, concise pitfall pointers (`@see 03§N`) | Copies of root red lines, full gotcha bodies, source-code recaps, incident diaries |
| **`docs/ai/`** | Cross-module deep topics (`00`–`04`, `08`, `09`), **indexed** `03_GOTCHAS.md` + domain-split `gotchas/*.md`, slim `memory.md` (≤ 5 KB), ADRs (`decisions/`), status-indexed proposals | Duplicated hard red lines, git-log changelogs, unindexed monolithic dumps |
| **`.agents/skills/` + Lint/CI** | Repeatable step-by-step runbooks (`closeout-sync`, `release-version`, domain flows) in Skills; **all machine-checkable rules** in linter, layer tests, ratchets, and doc-guard CI | Prose-only enforcement of rules a script or linter can check |

## Operating Modes

Choose the mode matching the user's repository:

1. **Greenfield Bootstrap** (new or early large repo): Confirm project profile, generate the baseline skeleton with `scripts/scaffold_agents_arch.py`, customize for the project's real stack and modules, then run `scripts/check_ai_docs.py`.
2. **Brownfield Retrofit** (existing large repo with monolithic or missing AI docs): First scan module hotspots (`--scan-only`), extract existing rules/gotchas without losing domain knowledge, migrate into the four-piece layout, lock pre-existing over-budget files with ratchets (`--write-baseline`), and wire guards into CI.
3. **Audit & Harden** (existing `AGENTS.md` setup): Run `scripts/check_ai_docs.py`, check for the classic failure modes below, and fix only what is actually broken.

## Workflow

### Step 1: Gather Project Profile (Inspect First, Ask Only What Cannot Be Inferred)

Inspect the workspace (`README`, manifest files such as `pyproject.toml` / `package.json` / `go.mod` / `Cargo.toml` / `CMakeLists.txt`, CI configs, existing rule files, and directory layout). For existing repos, run:

```bash
python <skill-dir>/scripts/scaffold_agents_arch.py --root <repo> --scan-only
```

Determine (ask the user only for genuinely missing decisions):
- **Doc language**: match the project's primary docs/conversation language (`zh` or `en`).
- **Tech stack & layering**: e.g., `app -> ui <-> core -> adapters/infra`, or `api -> service -> domain -> repo`, or monorepo `apps/* -> packages/*`.
- **Module boundaries**: pick 3–10 real architectural boundaries for initial submodule `AGENTS.md` files. Do **not** create empty `AGENTS.md` files for trivial directories.
- **IDE/Tool adapters**: optional thin pointer files (`CLAUDE.md`, `.trae/rules/project-rules.md`, `.cursor/rules/project.mdc`, `.github/copilot-instructions.md`) that delegate to root `AGENTS.md` with zero rule duplication.
- **Quality gate & CI**: exact lint, typecheck, test, and build commands.

### Step 2: Generate the Skeleton

Run the zero-dependency scaffolder (safe by default: skips existing files unless `--force` is given; preview first with `--dry-run`):

```bash
python <skill-dir>/scripts/scaffold_agents_arch.py \
  --root <repo> \
  --name "<ProjectName>" \
  --lang zh \
  --modules "src/core,src/ui,src/infra,tests" \
  --domains "runtime,architecture,build" \
  --adapters "claude,trae" \
  --with-guard \
  --with-skills
```

- `--with-guard` copies `scripts/check_ai_docs.py` into `<repo>/scripts/check_ai_docs.py` (or `--guard-dest tests/test_ai_docs_guard.py`) so the target repo owns its CI guard with zero external dependencies.
- `--with-skills` creates `<repo>/.agents/skills/closeout-sync/SKILL.md` (and optional workflow skills).
- For exact template structures, optional docs, and thin adapter formats, read [references/templates.md](./references/templates.md).

### Step 3: Populate Real Project Content (No Generic Placeholders)

Replace every scaffold placeholder with concrete, verified facts from the codebase or user architecture:
- **Root `AGENTS.md`**:
  - Keep **Loading Decision SOP** non-contradictory: inherit nearest `AGENTS.md` top-down, load only matched dispatch rows and matched `gotchas/<domain>.md`, **never** preload all docs.
  - Keep **Hard Red Lines** focused on high-blast-radius or non-machine-checkable constraints; explicitly delegate machine-checkable checks to lint/tests.
  - Keep **Anti-Bloat Rules**: "Three Don'ts" (don't repeat parent red lines/gotcha bodies; don't recap source code; don't keep incident diaries), budgets (router `AGENTS.md` ≤ 4 KB, leaf `AGENTS.md` ≤ 5 KB, single bullet ≤ 300 chars, `memory.md` ≤ 5 KB), long protocol/field tables go to sibling `REFERENCE.md`.
- **Submodule `AGENTS.md`**: Fill actual entrypoints, dependency prohibitions, public API/event contracts, and real pitfalls (`@see 03§N`).
- **`docs/ai/03_GOTCHAS.md` + `docs/ai/gotchas/*.md`**: Keep `03_GOTCHAS.md` as a 1-line-per-section index. **Never renumber `§N` once assigned.**
- **`docs/ai/08_CHECKLISTS.md`**: Align checklists to Root Red Line numbers; make the **Sync Matrix** (directory manifest, build/packaging manifest, help/docs, dependencies) the sole source of truth.
- **`docs/ai/09_WORKFLOW.md`**: Define Intake → Doing → Closeout sequence only; explicitly defer loading rules to Root `AGENTS.md` and sync matrix to `08_CHECKLISTS.md`. Avoid IDE-specific tool names.
- **`docs/ai/memory.md`**: Store only durable conventions and preferences (≤ 5 KB). Never log commit history (`git log` is the history).
- **Historical design docs**: If the repo has RFCs / PRDs / `feature_requests/`, add a `README.md` status index (`Draft` / `Partial` / `Done` / `Superseded`) and top banners warning that code and ADRs override proposals.

### Step 4: Wire Machine Guards & Stack-Specific Checks

Read [references/stack-adaptation.md](./references/stack-adaptation.md) for the target language's linter rules, layer-boundary enforcement, ratchet testing pattern, and CI wiring.

Principles:
- **Never** leave a machine-checkable red line (forbidden imports, banned APIs, bare catch/except, debug prints, broken doc links, absolute local paths) in prose alone.
- For brownfield repos with legacy violations or oversized `AGENTS.md`, lock current counts/sizes as **ratchet baselines** (allowed to shrink, forbidden to grow) instead of blocking adoption.
- Run `check_ai_docs.py` in CI (GitHub Actions / GitLab CI / pre-commit).

### Step 5: Verify Before Delivery

Run the doc guard on the target repository:

```bash
python <repo>/scripts/check_ai_docs.py --root <repo> --strict-todo --check-code-paths
```

Confirm all checks pass:
- Zero broken relative links and zero `file:///` or machine-local absolute path links.
- All `AGENTS.md` files satisfy dynamic router (≤ 4 KB) / leaf (≤ 5 KB) budgets (or are registered in ratchet baseline) and bullet ≤ 300 chars.
- `docs/ai/memory.md` ≤ 5 KB.
- `03_GOTCHAS.md` index `§1..§N` matches `docs/ai/gotchas/*.md` exactly with no gaps or duplicates, and all `03§N` pointers resolve.
- Every on-disk `AGENTS.md` is covered by the Root Submodule Map (directly or via a mapped ancestor), with zero stale map entries.
- No leftover `[TODO:` placeholders.

## Classic Failure Modes to Prevent

1. **SOP contradiction**: `09_WORKFLOW` telling agents to "read 00/03/08 + memory every time" while root `AGENTS.md` forbids preloading.
2. **Monolithic gotchas / memory**: Loading 50+ KB of unrelated pitfalls or git-log diaries on every task.
3. **Rule duplication drift**: Copying Hard Red Lines into `CLAUDE.md`, `.cursorrules`, `08_CHECKLISTS`, `09_WORKFLOW`, and `memory.md` instead of pointing to root `AGENTS.md`.
4. **Hardcoded router lists**: Manually listing router `AGENTS.md` in guard scripts instead of detecting them dynamically by presence of child `AGENTS.md`.
5. **Unenforced prose red lines**: Leaving dozens of legacy violations in code so agents imitate neighboring code instead of following docs.
6. **Over-scaffolding**: Creating empty `AGENTS.md` files in every minor directory instead of true architectural boundaries.
