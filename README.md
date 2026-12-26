# agents-arch-init

[![validate](https://github.com/KversKv/agents-arch-init/actions/workflows/validate.yml/badge.svg)](https://github.com/KversKv/agents-arch-init/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

An open, language-agnostic **Agent Skill** for bootstrapping, retrofitting, and auditing a scalable, progressive-disclosure `AGENTS.md` AI collaboration architecture in medium-to-large software repositories.

一个跨语言、跨工具的 **Agent Skill**，用于在大型软件工程中初始化、改造或审计可扩展的渐进式披露 `AGENTS.md` AI 协作文档体系与 CI 守卫。

---

## Why This Architecture? / 为什么需要这套体系？

Large codebases quickly outgrow a single monolithic `AGENTS.md` or `CLAUDE.md`:
- Preloading 50–100+ KB of mixed rules, gotchas, and changelogs wastes context tokens on every turn.
- Copying rules across IDE-specific files (`CLAUDE.md`, `.cursorrules`, `.trae/rules/`, checklists) causes silent drift.
- Prose-only red lines decay because agents imitate legacy code violations around them.

**`agents-arch-init` solves this with a Four-Piece Division of Labor (四件套分工):**

| Layer | Owns | Keeps Out |
|---|---|---|
| **Root `AGENTS.md`** | Loading Decision SOP, Single Source of Truth Hard Red Lines, Submodule Map, Dispatch Index, Quality Gates, Anti-Bloat rules | Deep tutorials, module internals, changelogs, lintable rules |
| **Nested `*/AGENTS.md`** | Local responsibilities, dependency boundaries, public contracts, concise pitfall pointers (`@see 03§N`) | Copies of root red lines, full gotcha bodies, source recaps |
| **`docs/ai/`** | Cross-module guides (`00`–`04`, `08`, `09`), **1-line-per-entry** `03_GOTCHAS.md` index + domain-split `gotchas/*.md`, slim `memory.md` (≤ 5 KB), ADRs (`decisions/`), status-indexed proposals | Duplicated red lines, git-log diaries, monolithic dumps |
| **`.agents/skills/` + CI Guards** | Repeatable runbooks (`closeout-sync`, `release-version`, domain flows) in Skills; **all machine-checkable rules** in linters, layer tests, ratchets, and `check_ai_docs.py` | Prose-only enforcement of rules a script can verify |

---

## Installation / 安装方式

### Option 1: Skills CLI (Recommended / 推荐)

```bash
npx skills add KversKv/agents-arch-init -g
```

### Option 2: Manual Install (Antigravity / Codex / Claude Code / Cursor / TRAE)

Clone directly into your global skills folder:

```bash
# Cross-agent standard directory (~/.agents/skills/)
git clone https://github.com/KversKv/agents-arch-init.git ~/.agents/skills/agents-arch-init

# Codex global directory (~/.codex/skills/)
git clone https://github.com/KversKv/agents-arch-init.git ~/.codex/skills/agents-arch-init
```

---

## Usage / 使用方式

### Inside Any AI Coding Agent

Open your new or existing large repository and prompt:

- **Greenfield bootstrap**: *"Use `agents-arch-init` to set up a scalable `AGENTS.md` architecture and CI doc guards for this project."*
- **Brownfield retrofit**: *"使用 `agents-arch-init` 扫描仓库模块热点，把现有规则迁移成渐进式 `AGENTS.md` 体系并建立基线棘轮。"*
- **Audit existing setup**: *"Use `agents-arch-init` to audit our `AGENTS.md` and `docs/ai/` setup."*

### Standalone Zero-Dependency CLI Scripts (Python 3.9+ stdlib only)

Both bundled scripts work with **zero third-party packages** across Python, TypeScript/JS, Go, Rust, C/C++, and JVM repositories:

#### 1. Scan an existing repository for module hotspots

```bash
python scripts/scaffold_agents_arch.py --root /path/to/repo --scan-only
```

#### 2. Scaffold the architecture (Chinese or English)

```bash
python scripts/scaffold_agents_arch.py \
  --root /path/to/repo \
  --name "MyProject" \
  --lang en \
  --modules "apps,apps/api,packages/core,tests" \
  --domains "runtime,database,build" \
  --adapters "claude,trae,cursor,copilot" \
  --with-guard \
  --with-skills
```

- Safe by default: skips existing files unless `--force` is specified (preview with `--dry-run`).
- `--with-guard` copies `scripts/check_ai_docs.py` directly into the target repository for CI.
- `--with-skills` scaffolds `.agents/skills/closeout-sync/SKILL.md` in the target repository.

#### 3. Run the CI doc guard in any repository

```bash
# Standard check (links, file:/// ban, bullet & size budgets, dynamic router detection,
# memory budget, 03_GOTCHAS §N index <-> domain sync, 03§N pointers, Submodule Map coverage)
python scripts/check_ai_docs.py --root .

# Also fail if unfinished [TODO:...] placeholders remain
python scripts/check_ai_docs.py --root . --strict-todo

# Also verify backticked repo code paths in AGENTS.md still exist on disk (catches rename/delete drift)
python scripts/check_ai_docs.py --root . --check-code-paths

# Brownfield ratchet: lock existing oversized AGENTS.md sizes into .ai-docs-guard.json (shrink-only)
python scripts/check_ai_docs.py --root . --write-baseline
```

---

## Repository Structure

```text
agents-arch-init/
├── SKILL.md                         # Skill entrypoint (frontmatter + core workflow)
├── agents/
│   └── openai.yaml                  # UI metadata & invocation policy
├── references/
│   ├── templates.md                 # Templates for AGENTS.md, gotchas, ADRs, thin IDE adapters
│   └── stack-adaptation.md          # Python / TS / Go / Rust / C++ / JVM guards, ratchets & CI
├── scripts/
│   ├── scaffold_agents_arch.py      # Zero-dependency repo scanner & scaffolder (zh / en)
│   └── check_ai_docs.py             # Zero-dependency CI doc guard & ratchet tool
├── .github/workflows/validate.yml   # Cross-platform CI validation (Ubuntu + Windows)
├── LICENSE                          # MIT
└── README.md
```

---

## License

[MIT](./LICENSE) © 2026 KversKv
