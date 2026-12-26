#!/usr/bin/env python3
"""Zero-dependency scaffolder for the progressive-disclosure AGENTS.md architecture.

Supports greenfield bootstrap and brownfield repo hotspot scanning across any language/stack.
Never overwrites existing files unless --force is explicitly passed.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "dist",
    "build",
    "out",
    "target",
    "vendor",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
    "Results",
    "Temp",
    "Temp_Docs",
}

SOURCE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".kts", ".scala",
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp",
    ".cs", ".rb", ".php", ".swift", ".dart", ".lua", ".sh", ".ps1",
}

STACK_SIGNATURES = {
    "Python": ("pyproject.toml", "setup.py", "requirements.txt"),
    "TypeScript/JavaScript": ("package.json", "tsconfig.json"),
    "Go": ("go.mod",),
    "Rust": ("Cargo.toml",),
    "C/C++": ("CMakeLists.txt", "Makefile", "meson.build"),
    "Java/Kotlin": ("pom.xml", "build.gradle", "build.gradle.kts"),
    ".NET/C#": ("*.sln", "*.csproj"),
}


def detect_stacks(root: Path) -> list[str]:
    found: list[str] = []
    for stack, markers in STACK_SIGNATURES.items():
        for marker in markers:
            if "*" in marker:
                if any(root.glob(marker)):
                    found.append(stack)
                    break
            elif (root / marker).exists():
                found.append(stack)
                break
    return found


def scan_repo(root: Path, max_depth: int = 3, top_n: int = 15) -> None:
    stacks = detect_stacks(root)
    print(f"Repository: {root}")
    print(f"Detected stacks: {', '.join(stacks) if stacks else '(none / greenfield)'}")

    existing_rules = [
        p.relative_to(root).as_posix()
        for pat in ("AGENTS.md", "**/AGENTS.md", "CLAUDE.md", ".cursorrules", ".cursor/rules/*", ".trae/rules/*", ".github/copilot-instructions.md")
        for p in root.glob(pat)
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS)
    ]
    print(f"Existing AI rule files ({len(existing_rules)}):")
    for rel in sorted(set(existing_rules))[:20]:
        print(f"  - {rel}")

    stats: dict[str, list[int]] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dp = Path(dirpath)
        rel = dp.relative_to(root)
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        depth = 0 if str(rel) == "." else len(rel.parts)
        if depth == 0 or depth > max_depth:
            continue
        src_files = [f for f in filenames if Path(f).suffix.lower() in SOURCE_EXTS]
        if not src_files:
            continue
        loc = 0
        for fname in src_files:
            try:
                with open(dp / fname, "r", encoding="utf-8", errors="ignore") as fh:
                    loc += sum(1 for _ in fh)
            except OSError:
                pass
        key = rel.as_posix()
        stats[key] = [len(src_files), loc]

    print(f"\nTop candidate directories for submodule AGENTS.md (depth <= {max_depth}):")
    ranked = sorted(stats.items(), key=lambda kv: (kv[1][1], kv[1][0]), reverse=True)[:top_n]
    if not ranked:
        print("  (no source files found — greenfield repo)")
    for rel, (count, loc) in ranked:
        print(f"  {loc:7d} LOC  {count:3d} files  {rel}")


def rel_link(from_file: Path, to_target: Path) -> str:
    return Path(os.path.relpath(to_target, from_file.parent)).as_posix()


def build_root_agents(name: str, lang: str, modules: list[str], with_guard: bool, with_skills: bool) -> str:
    guard_cmd = "python scripts/check_ai_docs.py" if with_guard else "# add check_ai_docs.py in CI"
    if lang == "en":
        map_rows = "\n".join(
            f"| `{m}/` | [TODO: responsibility] | [{m}/AGENTS.md](./{m}/AGENTS.md) | 04_ARCHITECTURE |"
            for m in modules
        ) or "| `src/` | [TODO: responsibility] | [src/AGENTS.md](./src/AGENTS.md) | 04_ARCHITECTURE |"
        skills_note = (
            "\n> Reusable runbooks live in `.agents/skills/` (e.g., `closeout-sync`).\n"
            if with_skills
            else ""
        )
        return f"""# {name} — AI Agents Guide (Root Router)

> Single Source of Truth for AI collaboration and Hard Red Lines.
> Deep knowledge is loaded on demand from `docs/ai/` and matched submodule `AGENTS.md`. **Never preload all docs.**

---

## Loading Decision SOP (Mandatory Step 1)

1. **Identify target submodule path(s)** touched by the task.
2. **Inherit nearest `AGENTS.md` top-down** along the path (lower overrides upper) and report `Read <path>/AGENTS.md`.
3. **Consult the Dispatch Index below** and load only matched `Must-Read` docs (union for multi-match; add `04_ARCHITECTURE` for cross-layer edits).
4. **Gotchas on demand**: Check [03_GOTCHAS Index](./docs/ai/03_GOTCHAS.md) first (1 line per item), then read **only** matched `docs/ai/gotchas/<domain>.md`. Never preload all domain files.
5. Follow `@see` pointers and `.agents/skills/` on demand.

### Closeout Maintenance Rules (Anti-Bloat)

- Update **only** the `AGENTS.md` level actually modified; cross-module pitfalls go to `docs/ai/gotchas/<domain>.md` + index `§N`.
- **Three Don'ts**: don't repeat parent red lines or gotcha bodies (`@see 03§N` only); don't write feature manuals or recap code; don't log incident diaries (keep only active constraints).
- **Budgets**: single bullet ≤ 300 chars; router `AGENTS.md` ≤ 4 KB; leaf `AGENTS.md` ≤ 5 KB; `memory.md` ≤ 5 KB; move long protocol/field tables to sibling `REFERENCE.md`.
- Machine-checkable rules belong in lint/tests, not prompt prose.

---

## Hard Red Lines

1. Follow the architectural dependency direction defined in [04_ARCHITECTURE](./docs/ai/04_ARCHITECTURE.md) (enforced by tests/lint where possible).
2. Use structured project logging; never swallow exceptions silently.
3. Never hardcode secrets, tokens, or machine-local paths (`file:///`, `C:\\...`, `/Users/...`).
4. Do not run `git commit` or destructive VCS operations unless explicitly requested by the user.
5. Keep a single version/config source of truth; sync required manifests per [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md).
6. [TODO: add project-specific non-lintable invariants, e.g., hardware/data safety, UX language].

---

## Submodule Map

| Module Path | Responsibility | Local `AGENTS.md` | Deep Topics (`@see`) |
|---|---|---|---|
{map_rows}

---

## Run / Build / Quality Gate

```bash
# [TODO: replace with exact project commands]
# lint / typecheck / unit tests
{guard_cmd}
```

---

## Dispatch Index (`docs/ai/` On-Demand)

| Task Type | Must-Read | Optional |
|---|---|---|
| **Architecture / Refactoring** | [04_ARCHITECTURE](./docs/ai/04_ARCHITECTURE.md) · [00_OVERVIEW](./docs/ai/00_OVERVIEW.md) · [decisions/](./docs/ai/decisions/) | [01_CONVENTIONS](./docs/ai/01_CONVENTIONS.md) |
| **Bugfix / Regression** | [03_GOTCHAS Index](./docs/ai/03_GOTCHAS.md) · [09_WORKFLOW](./docs/ai/09_WORKFLOW.md) | [memory.md](./docs/ai/memory.md) |
| **Build / CI / Dependencies** | [02_COMMANDS](./docs/ai/02_COMMANDS.md) · [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md) | — |
| **Task Closeout / Manifest Sync** | [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md) | [09_WORKFLOW](./docs/ai/09_WORKFLOW.md) |
| **Full SOP / Large Task** | [09_WORKFLOW](./docs/ai/09_WORKFLOW.md) · [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md) | Matched topics |
{skills_note}"""

    # Chinese (default)
    map_rows = "\n".join(
        f"| `{m}/` | [TODO: 补充模块职责] | [{m}/AGENTS.md](./{m}/AGENTS.md) | 04_ARCHITECTURE |"
        for m in modules
    ) or "| `src/` | [TODO: 补充模块职责] | [src/AGENTS.md](./src/AGENTS.md) | 04_ARCHITECTURE |"
    skills_note = (
        "\n> `.agents/skills/` 下的可复用流程 skill 按 description 按需触发（如 `closeout-sync`）。\n"
        if with_skills
        else ""
    )
    return f"""# {name} — AI Agents 协作指引（总入口 · 路由器）

> 本文件是 {name} 全项目 **AI 协作唯一总入口与硬红线事实源**，同时承担路由职责。
> 深度知识按需从 `docs/ai/` 与命中子模块 `AGENTS.md` 拉取，**禁止预防性通读全量文档**。

---

## 加载决策 SOP（每次任务第一步，禁止跳过）

1. **判定任务涉及的【子模块路径】**。
2. **就近继承读取命中路径的 `AGENTS.md`**（沿路径从上到下叠加，下层覆盖上层），并向用户报告：`已读 <路径>/AGENTS.md`。
3. **查下方【分发索引表】**，只加载命中行的「必读」专题（命中多行取并集；跨层改动加读 `04_ARCHITECTURE`）。
4. **坑点按需加载**：先查 [03_GOTCHAS 索引](./docs/ai/03_GOTCHAS.md)（每节一行），再**只读命中的** `docs/ai/gotchas/<分域>.md`；**禁止通读全部分域文件**。
5. 遇 `@see` 或 `.agents/skills/` 按需追加，全程不预读无关文档。

### 收尾维护规则（防膨胀铁律）

- **只维护本次真正改动所在的那一级 `AGENTS.md`**；跨模块坑写入 `docs/ai/gotchas/<分域>.md` 并在 `03_GOTCHAS.md` 索引登记 `§N`。
- **三不写**：不复述父级红线与坑点正文（只留 `@see 03§N` 指针）；不写功能说明书/源码复述；不留事故流水账（只保留当前生效的约束）。
- **篇幅预算**：单条 bullet ≤ 300 字；中间路由层 ≤ 4 KB，叶子模块 ≤ 5 KB，`memory.md` ≤ 5 KB；长协议/字段表抽至同目录 `REFERENCE.md`。
- 机器可判定的规则一律交给 lint / 测试，不占提示词。

---

## 硬红线（贯穿全项目，唯一事实源）

1. 严格遵守 [04_ARCHITECTURE](./docs/ai/04_ARCHITECTURE.md) 定义的分层依赖方向（优先由测试/lint 机器校验）。
2. 统一使用项目日志设施，禁静默吞异常（带堆栈/上下文）。
3. 禁硬编码密钥、本机绝对路径（`file:///` / 盘符路径）或环境专用地址。
4. **不主动 `git commit`** 或执行破坏性版本控制操作（除非用户明确要求）。
5. 版本号与清单维护单一事实源；落盘变更按 [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md) 同步矩阵核对。
6. [TODO: 补充项目特有的不可机检红线，如硬件/数据安全、UI 语言、外部接口兼容等]。

---

## 子模块地图（就近加载路由）

| 子模块路径 | 职责 | 局部 `AGENTS.md` | 深度专题 `@see` |
|---|---|---|---|
{map_rows}

---

## 运行 / 构建 / 质量门禁

```bash
# [TODO: 替换为本项目的实际构建、lint、类型检查与测试命令]
{guard_cmd}
```

---

## 分发索引表（`docs/ai/` 按需加载）

| 任务类型 | 必读（Must-Read） | 可选 |
|---|---|---|
| **重构 / 架构与分层调整** | [04_ARCHITECTURE](./docs/ai/04_ARCHITECTURE.md) · [00_OVERVIEW](./docs/ai/00_OVERVIEW.md) · [decisions/](./docs/ai/decisions/) | [01_CONVENTIONS](./docs/ai/01_CONVENTIONS.md) |
| **排查 Bug / 回归报错** | [03_GOTCHAS 索引](./docs/ai/03_GOTCHAS.md) · [09_WORKFLOW](./docs/ai/09_WORKFLOW.md) | [memory.md](./docs/ai/memory.md) |
| **构建 / CI / 依赖变更** | [02_COMMANDS](./docs/ai/02_COMMANDS.md) · [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md) | — |
| **任务收尾 / 清单同步** | [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md) | [09_WORKFLOW](./docs/ai/09_WORKFLOW.md) |
| **大任务开工 / 按 SOP 走** | [09_WORKFLOW](./docs/ai/09_WORKFLOW.md) · [08_CHECKLISTS](./docs/ai/08_CHECKLISTS.md) | 命中专题 |
{skills_note}"""


def build_submodule_agents(root: Path, mod_rel: str, all_modules: list[str], lang: str) -> str:
    mod_file = root / mod_rel / "AGENTS.md"
    to_root = rel_link(mod_file, root / "AGENTS.md")
    to_arch = rel_link(mod_file, root / "docs/ai/04_ARCHITECTURE.md")
    to_gotchas = rel_link(mod_file, root / "docs/ai/03_GOTCHAS.md")

    mod_path = Path(mod_rel)
    parent_mod = next(
        (m for m in sorted(all_modules, key=len, reverse=True) if m != mod_rel and Path(m) in mod_path.parents),
        None,
    )
    children = [m for m in all_modules if m != mod_rel and mod_path in Path(m).parents and Path(m).parent == mod_path]

    if lang == "en":
        parent_ref = f" and [{parent_mod}/AGENTS.md]({rel_link(mod_file, root / parent_mod / 'AGENTS.md')})" if parent_mod else ""
        child_line = (
            "- Child modules → " + " · ".join(f"[{c}/AGENTS.md]({rel_link(mod_file, root / c / 'AGENTS.md')})" for c in children) + "\n"
            if children
            else ""
        )
        return f"""# {mod_rel}/ — Local AI Guidance

> Applies locally; inherits [root AGENTS.md]({to_root}){parent_ref}.

## Loading Pointers

{child_line}- Architecture → @see [04_ARCHITECTURE]({to_arch})
- Cross-module pitfalls → @see [03_GOTCHAS]({to_gotchas})

## Responsibilities & Boundaries

- **Owns**: [TODO: core responsibility of `{mod_rel}/`].
- **Allowed dependencies**: [TODO: permitted upstream/internal packages].
- **Forbidden dependencies**: [TODO: explicit layering bans].

## Public Contracts

- [TODO: stable entrypoints, exported interfaces, lifecycle/concurrency invariants].

## Local Conventions & Pitfalls

- [TODO: module-specific pitfalls; cite cross-module entries via `@see 03§N`].
"""

    parent_ref = f" 与 [{parent_mod}/AGENTS.md]({rel_link(mod_file, root / parent_mod / 'AGENTS.md')})" if parent_mod else ""
    child_line = (
        "- 下级模块 → " + " · ".join(f"[{c}/AGENTS.md]({rel_link(mod_file, root / c / 'AGENTS.md')})" for c in children) + "\n"
        if children
        else ""
    )
    return f"""# {mod_rel}/ — 局部 AI 协作指引

> 就近生效，继承根 [AGENTS.md]({to_root}){parent_ref}。

## 加载指针

{child_line}- 架构与分层 → @see [04_ARCHITECTURE]({to_arch})
- 跨模块坑点 → @see [03_GOTCHAS]({to_gotchas})

## 职责边界

- **职责**：[TODO: 说明 `{mod_rel}/` 的核心职责]。
- **允许依赖**：[TODO: 允许依赖的上游/基础模块]。
- **禁止依赖**：[TODO: 明确禁止的反向或跨层依赖]。

## 公共契约

- [TODO: 对外入口、核心接口签名、状态/并发/清理不变量]。

## 局部约定与坑点

- [TODO: 仅与本模块相关的坑点与约定；跨模块坑用 `@see 03§N` 回指]。
"""


def build_docs_files(
    name: str,
    lang: str,
    domains: list[str],
    modules: list[str],
    with_guard: bool,
    with_skills: bool,
) -> dict[str, str]:
    first_domain = domains[0]
    guard_line = "python scripts/check_ai_docs.py" if with_guard else "# run AI docs guard"
    files: dict[str, str] = {}

    if lang == "en":
        files["docs/ai/00_OVERVIEW.md"] = f"""# 00 - Project Overview

> 📌 When to read: First-time orientation or cross-cutting architecture changes.

## 1. Summary

- **Project**: {name}
- **Tech Stack**: [TODO: language, runtime, frameworks, OS]
- **Entrypoints**: [TODO: main binary/service/app entrypoints]

## 2. Top-Level Layout

{chr(10).join(f'- `{m}/` — [TODO: purpose]' for m in modules) or '- `src/` — [TODO: purpose]'}
- `docs/ai/` — Cross-module AI knowledge base & ADRs
"""
        files["docs/ai/01_CONVENTIONS.md"] = """# 01 - Code Conventions

> 📌 When to read: Writing non-trivial new modules or adjusting project coding standards.

## 1. Logging & Error Handling

- [TODO: logger helper, structured fields, exception policy].

## 2. Naming & Module Style

- [TODO: file/symbol naming, formatting, typing standards].
"""
        files["docs/ai/02_COMMANDS.md"] = f"""# 02 - Commands & Quality Gates

> 📌 When to read: Running local dev, build, test, lint, or CI commands.

## 1. Local Development

```bash
# [TODO: install & run commands]
```

## 2. Quality Gates

```bash
# [TODO: lint / typecheck / test commands]
{guard_line}
```
"""
        domain_rows = "\n".join(
            f"| {d} | [TODO: scope for {d}] | [gotchas/{d}.md](./gotchas/{d}.md) |" for d in domains
        )
        files["docs/ai/03_GOTCHAS.md"] = f"""# 03 - Gotchas & Pitfalls (Index)

> 📌 When to read: Read this index first (1 line per entry), then read **only** the matched file under `docs/ai/gotchas/`. **Never preload all domain files.**
> `§N` IDs are permanent and **never renumbered**.

## Domain Files

| Domain | Scope | File |
|---|---|---|
{domain_rows}

## §N Index

| §N | Summary | Domain |
|---|---|---|
| 1 | Local absolute paths (`file:///`) break portability in docs | [{first_domain}](./gotchas/{first_domain}.md) |
"""
        for idx, d in enumerate(domains):
            if idx == 0:
                files[f"docs/ai/gotchas/{d}.md"] = f"""# Gotchas — {d}

> Indexed by [03_GOTCHAS.md](../03_GOTCHAS.md). Append new entries at the end with the next `§N` and register a row in the index.

## 1. Local absolute paths (`file:///`) break portability in docs

- **Symptom**: Markdown links using `file:///...` or drive/home paths break on other machines and CI.
- **Rule**: Always use repo-relative links in Markdown docs (enforced by `check_ai_docs.py`).
"""
            else:
                files[f"docs/ai/gotchas/{d}.md"] = f"""# Gotchas — {d}

> Indexed by [03_GOTCHAS.md](../03_GOTCHAS.md). Append new entries as `## <N>. <Title>` and register a row in the index.
"""
        files["docs/ai/04_ARCHITECTURE.md"] = f"""# 04 - Architecture & Layering

> 📌 When to read: Cross-layer changes, adding new subsystems, or refactoring boundaries.

## 1. Dependency Direction

```text
[TODO: e.g. app -> ui <-> core -> adapters -> infra]
```

## 2. Boundary Rules

- [TODO: document allowed/forbidden cross-layer imports and where tests enforce them].
"""
        files["docs/ai/08_CHECKLISTS.md"] = """# 08 - Delivery Checklists & Sync Matrix

> 📌 When to read: Task closeout self-check; **Single Source of Truth** for the Manifest Sync Matrix.

## General Checks (Aligned to Root `AGENTS.md` Hard Red Lines)

- [ ] Red Line #1: Layering & dependency direction preserved.
- [ ] Red Line #2: Proper logging; no silently swallowed exceptions.
- [ ] Red Line #3: No hardcoded secrets or machine-local paths.
- [ ] Red Line #4: No unrequested `git commit`.
- [ ] Red Line #5: Manifest Sync Matrix checked below.
- [ ] Quality gates & doc guard passed.

## Manifest Sync Matrix (Single Source of Truth)

| Trigger | Must Sync |
|---|---|
| Add / remove / rename top-level directories or modules | [TODO: e.g. `DIRECTORY_STRUCTURE.txt` / root `AGENTS.md` Submodule Map] |
| Add / change runtime assets or packaging inputs | [TODO: e.g. build/packaging manifest] |
| Add / upgrade third-party dependencies | [TODO: e.g. `pyproject.toml` / `package.json` / lockfile] |
| Pure AI docs changes (`AGENTS.md` / `docs/ai/`) | Run doc guard; update root Submodule Map if a new `AGENTS.md` was added |
"""
        files["docs/ai/09_WORKFLOW.md"] = f"""# 09 - Task Workflow SOP (Intake / Doing / Closeout)

> 📌 When to read: Large tasks or when the user asks to follow SOP.
> **Loading rules Single Source of Truth = root [AGENTS.md](../../AGENTS.md)**; this file defines phase order only and never duplicates loading checklists.

## 1. Intake

1. Follow root [AGENTS.md](../../AGENTS.md) Loading Decision SOP (inherit nearest `AGENTS.md`, load matched dispatch rows and matched `gotchas/<domain>.md` only).
2. Read [memory.md](./memory.md) only when durable project preferences are needed.
3. Inspect impacted files, callers, and existing patterns before editing; ask the user when requirements or trade-offs are ambiguous.

## 2. Doing

1. Respect layering boundaries ([04_ARCHITECTURE.md](./04_ARCHITECTURE.md)).
2. Keep edits scoped to the task; avoid creating unsolicited explanatory docs.
3. Run independent read/search operations in parallel.

## 3. Closeout

1. Run general & domain checklists plus the Sync Matrix in [08_CHECKLISTS.md](./08_CHECKLISTS.md).
2. Execute quality gates ({guard_line}, linter, typecheck, tests).
3. Distill durable findings only: ADR → `decisions/`, new pitfall → `gotchas/<domain>.md` + `03_GOTCHAS.md` index, durable preference → `memory.md` (no changelog), local contract → edited submodule's `AGENTS.md`.
4. Deliver a concise summary (changed files, verification, risks/follow-ups) and ask before committing.
"""
        files["docs/ai/memory.md"] = f"""# {name} — Durable AI Conventions (Session Memory)

> 📌 When to read: On demand when checking durable project preferences (≤ 5 KB, not mandatory every turn).
> Rule: Record **only** durable conventions (1–3 lines each). **Never record changelogs** (`git log` is the history).
> Hard Red Lines SSoT = root [AGENTS.md](../../AGENTS.md); Gotchas SSoT = [03_GOTCHAS.md](./03_GOTCHAS.md).

## Project Core

- **{name}**: [TODO: one-line description].
- Entry: root [AGENTS.md](../../AGENTS.md) → nearest submodule `AGENTS.md` → on-demand `docs/ai/`.

## Durable Conventions

- [TODO: add durable team/project conventions as they emerge].
"""
        files["docs/ai/decisions/001-ai-collab-architecture.md"] = f"""# ADR 001 - Progressive-Disclosure AGENTS.md Collaboration Architecture

- **Status**: Accepted
- **Date**: [TODO: YYYY-MM-DD]
- **Scope**: Root `AGENTS.md`, submodule `AGENTS.md`, `docs/ai/`, CI doc guard

## Context

Large repositories accumulate rules, gotchas, and procedures quickly. Monolithic prompt files waste context tokens, drift across tools, and fail to enforce rules that machines can check deterministically.

## Decision

1. **Root `AGENTS.md`** acts as the router and Single Source of Truth for Loading SOP and Hard Red Lines.
2. **Nested submodule `AGENTS.md`** holds local boundaries, contracts, and `@see 03§N` pointers (router ≤ 4 KB, leaf ≤ 5 KB).
3. **`docs/ai/03_GOTCHAS.md`** is a 1-line-per-entry index pointing to domain-split `docs/ai/gotchas/*.md`; `§N` IDs are never renumbered.
4. **`docs/ai/memory.md`** stays ≤ 5 KB with durable conventions only (no changelog).
5. **Repeatable runbooks** live in `.agents/skills/`; **machine-checkable rules** live in linters, architecture tests, and `check_ai_docs.py` in CI.

## Consequences

- Lower per-task token overhead and zero rule duplication across IDE adapters.
- Automated prevention of link rot, absolute paths, budget bloat, and map drift.
"""
        files["docs/ai/proposals/README.md"] = """# Design Proposals & RFCs (Status Index)

> 📌 When to read: Tracing historical design intent for a feature or refactor.
> **Warning**: Proposals in this folder are historical/in-flight designs. **Whenever a proposal conflicts with code or `docs/ai/decisions/` ADRs, code and ADRs win.**
> Statuses: `Draft` · `Partial` · `Done` · `Superseded`.

| File | Topic | Status | Implementation Notes |
|---|---|---|---|
| — | [TODO: register proposals here] | Draft | — |
"""
    else:
        files["docs/ai/00_OVERVIEW.md"] = f"""# 00 - 项目概览

> 📌 何时读我：首次接手项目或进行跨模块架构调整时。

## 1. 一句话定位

- **项目**：{name}
- **技术栈**：[TODO: 语言 / 运行时 / 框架 / 目标平台]
- **主入口**：[TODO: 服务 / 应用 / CLI 启动入口]

## 2. 顶层目录速览

{chr(10).join(f'- `{m}/` —— [TODO: 模块职责]' for m in modules) or '- `src/` —— [TODO: 核心源码]'}
- `docs/ai/` —— 跨模块 AI 知识库与架构决策（ADR）
"""
        files["docs/ai/01_CONVENTIONS.md"] = """# 01 - 代码规范

> 📌 何时读我：新增重要模块或调整编码、日志、异常、命名约定时。

## 1. 日志与异常

- [TODO: 统一日志入口、异常上下文与禁止静默吞异常的约定]。

## 2. 命名与风格

- [TODO: 文件/符号命名、格式化工具、类型注解规范]。
"""
        files["docs/ai/02_COMMANDS.md"] = f"""# 02 - 常用命令与质量门禁

> 📌 何时读我：需要本地运行、构建、打包、测试或排查 CI 门禁时。

## 1. 本地运行与构建

```bash
# [TODO: 补充依赖安装、本地启动与构建命令]
```

## 2. 质量门禁

```bash
# [TODO: 补充 lint / 类型检查 / 单元测试命令]
{guard_line}
```
"""
        domain_rows = "\n".join(
            f"| {d} | [TODO: {d} 域覆盖范围] | [gotchas/{d}.md](./gotchas/{d}.md) |" for d in domains
        )
        files["docs/ai/03_GOTCHAS.md"] = f"""# 03 - 坑点与重要注意事项（索引）

> 📌 何时读我：查坑点时**先读本索引**（每节一行），再按 `§N` 只读命中的 `docs/ai/gotchas/` 分域文件；**禁止通读全部分域文件**。
> `§N` 编号全局稳定、**永不重排**；子模块 `AGENTS.md` 的 `@see 03§N` 指针一律以此索引为准。

## 分域文件

| 分域 | 覆盖范围 | 文件 |
|---|---|---|
{domain_rows}

## §N 索引

| §N | 坑点 | 分域 |
|---|---|---|
| 1 | 文档中禁止使用 `file:///` 或本机绝对路径链接 | [{first_domain}](./gotchas/{first_domain}.md) |
"""
        for idx, d in enumerate(domains):
            if idx == 0:
                files[f"docs/ai/gotchas/{d}.md"] = f"""# 坑点分域 — {d}

> 由 [03_GOTCHAS.md](../03_GOTCHAS.md) 索引。新坑点追加至文末（`## <N>. <标题>`）并在索引登记一行。

## 1. 文档中禁止使用 `file:///` 或本机绝对路径链接

- **现象**：写入 `file:///...` 或本机盘符/家目录路径后，换机器或进 CI 链接即失效。
- **规则**：所有 Markdown 内部链接一律使用仓库相对路径（由 `check_ai_docs.py` 机器校验）。
"""
            else:
                files[f"docs/ai/gotchas/{d}.md"] = f"""# 坑点分域 — {d}

> 由 [03_GOTCHAS.md](../03_GOTCHAS.md) 索引。新坑点按 `## <N>. <标题>` 追加至文末，并在索引表登记一行。
"""
        files["docs/ai/04_ARCHITECTURE.md"] = """# 04 - 架构与分层

> 📌 何时读我：跨层改造、新增子系统或调整模块边界时。

## 1. 依赖方向

```text
[TODO: 例如 app -> ui <-> core -> adapters -> infra]
```

## 2. 边界约束

- [TODO: 明确各层允许/禁止的依赖方向，以及对应的机器守卫测试]。
"""
        files["docs/ai/08_CHECKLISTS.md"] = """# 08 - 交付 Checklist 与同步矩阵

> 📌 何时读我：任务收尾回归期逐项自检；「工程清单同步矩阵」的唯一事实源。

## 通用自检（按根 `AGENTS.md` 硬红线编号对齐）

- [ ] 红线 #1：未破坏分层依赖方向。
- [ ] 红线 #2：日志规范，未静默吞异常。
- [ ] 红线 #3：无硬编码密钥或本机绝对路径。
- [ ] 红线 #4：未主动执行 `git commit`（除非用户明确要求）。
- [ ] 红线 #5：已逐项核对下方工程清单同步矩阵。
- [ ] 质量门禁与文档守卫全部通过。

## 工程清单同步矩阵（唯一事实源）

| 触发条件 | 必须同步 |
|---|---|
| 新增 / 删除 / 重命名顶层目录或关键模块 | [TODO: 如 `DIRECTORY_STRUCTURE.txt` / 根 `AGENTS.md` 子模块地图] |
| 新增运行时资源 / 构建打包输入 | [TODO: 如打包 spec / Dockerfile / 构建清单] |
| 引入或升级第三方依赖 | [TODO: 如 `pyproject.toml` / `package.json` / lockfile] |
| 仅修改 `AGENTS.md` / `docs/ai/` 等纯文档 | 运行文档守卫；若新增 `AGENTS.md` 同步根子模块地图 |
"""
        files["docs/ai/09_WORKFLOW.md"] = f"""# 09 - 任务工作流 SOP（调用 / 执行 / 回归）

> 📌 何时读我：用户要求"按 SOP 做"或大型任务开工时；定义调用 / 执行 / 回归三阶段顺序。
> **加载规则以根 [AGENTS.md](../../AGENTS.md)「加载决策 SOP」为唯一事实源**；本文件不重复必读清单。

## 一、调用期（Intake）

1. 按根 [AGENTS.md](../../AGENTS.md) 判定任务范围 → 就近继承命中 `AGENTS.md` → 按分发索引只读命中专题与命中 `gotchas/<分域>.md`，**禁止预防性通读**。
2. 仅在需要长期偏好时按需读 [memory.md](./memory.md)。
3. 改动前先定位相关文件、调用方与既有风格；存在分歧或高风险时先向用户确认。

## 二、执行期（Doing）

1. 遵守 [04_ARCHITECTURE.md](./04_ARCHITECTURE.md) 的分层约束。
2. 只改与任务相关的文件；不主动新增说明性文档。
3. 独立的检索/读取操作并行执行。

## 三、回归期（Closeout）

1. 对照 [08_CHECKLISTS.md](./08_CHECKLISTS.md) 完成通用勾选项与同步矩阵核对。
2. 运行统一质量门禁（`{guard_line}`、lint、类型检查、测试）。
3. 按需沉淀长期有效内容：架构决策 → `decisions/`；新坑 → `gotchas/<分域>.md` + `03_GOTCHAS.md` 索引；长期偏好 → `memory.md`（不记变更履历）；局部契约 → 本次改动的子模块 `AGENTS.md`。
4. 交付结构化摘要（改动文件 / 核心逻辑 / 验证方式 / 风险待办），等待用户确认再提交。
"""
        files["docs/ai/memory.md"] = f"""# {name} — AI 长期约定（Session Memory）

> 📌 何时读我：需要确认项目长期偏好 / 约定时**按需**读取（≤ 5 KB，非每次必读）。
> 写入规则：只记录**长期有效**的约定（每条 1–3 行）；**不记变更履历**（历史查 `git log`）。
> 硬红线唯一事实源 = 根 [AGENTS.md](../../AGENTS.md)；坑点唯一事实源 = [03_GOTCHAS.md](./03_GOTCHAS.md)。

## 项目核心

- **{name}**：[TODO: 一句话项目简介]。
- 入口：根 [AGENTS.md](../../AGENTS.md) → 命中子模块 `AGENTS.md` → 按需 `docs/ai/`。

## 长期约定

- [TODO: 随项目演进沉淀长期有效的偏好与约定]。
"""
        files["docs/ai/decisions/001-ai-collab-architecture.md"] = f"""# ADR 001 - 渐进式披露 AGENTS.md 协作文档体系

- **状态**：Accepted
- **日期**：[TODO: YYYY-MM-DD]
- **范围**：根 `AGENTS.md`、子模块 `AGENTS.md`、`docs/ai/`、文档守卫脚本

## 背景

大型工程的规则、坑点与操作流程若堆砌在单体文档中，会导致单次加载 token 过高、多工具规则漂移，以及可机检红线全靠自觉执行。

## 决策

1. **根 `AGENTS.md`** 作为路由器与硬红线/加载 SOP 唯一事实源。
2. **嵌套子模块 `AGENTS.md`** 承载局部边界、契约与 `@see 03§N` 指针（路由层 ≤ 4 KB，叶子 ≤ 5 KB）。
3. **`docs/ai/03_GOTCHAS.md`** 仅作每节一行索引，正文拆入 `docs/ai/gotchas/*.md`，`§N` 编号永不重排。
4. **`docs/ai/memory.md`** 限制 ≤ 5 KB，只记长期约定，不记变更履历。
5. **可复用操作流程**沉淀至 `.agents/skills/`；**机器可判定规则**交由 lint、分层测试与 CI 文档守卫把关。

## 影响

- 显著降低单次任务无关上下文开销，消除多处规则重复。
- 依赖机器守卫防止链接腐化、本机绝对路径、篇幅膨胀与地图遗漏。
"""
        files["docs/ai/proposals/README.md"] = """# 历史方案与设计文档（状态索引）

> 📌 何时读我：追溯某功能或重构的设计意图时。
> **注意**：本目录均为历史/进行中方案，**与代码或 `docs/ai/decisions/` ADR 冲突时一律以代码和 ADR 为准**。
> 状态：`Draft` 草稿 · `Partial` 部分落地 · `Done` 已落地 · `Superseded` 已废弃。

| 文件 | 主题 | 状态 | 落地线索 |
|---|---|---|---|
| — | [TODO: 新增方案文档在此登记] | Draft | — |
"""

    if with_skills:
        if lang == "en":
            files[".agents/skills/closeout-sync/SKILL.md"] = f"""---
name: closeout-sync
description: >-
  Use at the end of any meaningful change in {name} to verify the Manifest Sync Matrix,
  distill durable docs (ADRs, domain gotchas, memory, nearest AGENTS.md), run quality gates
  and doc guards, and deliver a structured summary without unauthorized commits.
---

# Closeout Sync

> Sync Matrix SSoT: [08_CHECKLISTS.md](../../../docs/ai/08_CHECKLISTS.md). Workflow order: [09_WORKFLOW.md](../../../docs/ai/09_WORKFLOW.md).

## Steps

1. **Check Sync Matrix** in [08_CHECKLISTS.md](../../../docs/ai/08_CHECKLISTS.md) for every trigger hit by this change.
2. **Distill durable knowledge (only if applicable)**:
   - Architecture decision → `docs/ai/decisions/NNN-slug.md`
   - New pitfall → append `## <N>. <Title>` to `docs/ai/gotchas/<domain>.md` + register row in [03_GOTCHAS.md](../../../docs/ai/03_GOTCHAS.md)
   - Durable preference → [memory.md](../../../docs/ai/memory.md) (no changelog)
   - Local contract → update only the `AGENTS.md` level actually modified (router ≤ 4 KB, leaf ≤ 5 KB, bullet ≤ 300 chars)
3. **Run quality gates**: linter, typecheck, tests, and `{guard_line}`.
4. **Report**: summarize changed files, core logic, verification results, and open risks; do not run `git commit` unless requested.
"""
        else:
            files[".agents/skills/closeout-sync/SKILL.md"] = f"""---
name: closeout-sync
description: >-
  在 {name} 任何改动收尾时使用。覆盖工程清单同步矩阵核对、文档沉淀（ADR / 坑点分域 / memory）、
  AGENTS.md 就近维护与篇幅预算、质量门禁与文档守卫执行、结构化汇报与提交纪律。
---

# 收尾同步（操作流程）

> 同步矩阵唯一事实源：[08_CHECKLISTS.md](../../../docs/ai/08_CHECKLISTS.md)；流程顺序：[09_WORKFLOW.md](../../../docs/ai/09_WORKFLOW.md)；防膨胀规则：根 [AGENTS.md](../../../AGENTS.md)。

## 步骤

1. **逐项核对同步矩阵**：按 [08_CHECKLISTS.md](../../../docs/ai/08_CHECKLISTS.md) 检查目录、构建资源、帮助文档、依赖清单是否需要同步。
2. **按需文档沉淀（只写长期有效内容）**：
   - 架构决策 → `docs/ai/decisions/NNN-xxx.md`
   - 新坑点 → 追加 `## <N>. <标题>` 到对应 `docs/ai/gotchas/<分域>.md`，并在 [03_GOTCHAS.md](../../../docs/ai/03_GOTCHAS.md) 登记一行
   - 长期偏好 → [memory.md](../../../docs/ai/memory.md)（不记变更履历）
   - 局部契约 → 只维护本次真正改动所在那一级 `AGENTS.md`（路由 ≤ 4 KB，叶子 ≤ 5 KB，bullet ≤ 300 字）
3. **运行质量门禁**：执行 lint、类型检查、测试以及 `{guard_line}`。
4. **汇报与提交纪律**：输出结构化摘要（改动文件 / 核心逻辑 / 验证方式 / 风险待办）；未获用户明确指令不执行 `git commit`。
"""
    return files


def build_adapters(adapters: list[str], name: str, lang: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in adapters:
        key = item.strip().lower()
        if not key:
            continue
        if key == "claude":
            out["CLAUDE.md"] = (
                f"# {name} — Claude Code Thin Adapter\n\n"
                "**Single Source of Truth**: Read [AGENTS.md](./AGENTS.md) first and follow its Loading Decision SOP.\n"
                "Do not preload all of `docs/ai/`; inherit only the nearest submodule `AGENTS.md` and matched topics.\n"
                if lang == "en"
                else f"# {name} — Claude Code 薄入口\n\n"
                "> **唯一事实源**：所有加载 SOP、硬红线与子模块地图均以根 [AGENTS.md](./AGENTS.md) 为准，本文件不重复抄写。\n\n"
                "先读 [AGENTS.md](./AGENTS.md)，按其加载决策 SOP 就近读取命中子模块 `AGENTS.md` 与对应 `docs/ai/` 专题，禁全量预读。\n"
            )
        elif key == "trae":
            out[".trae/rules/project-rules.md"] = (
                f"# {name} — TRAE Rules (Thin Adapter)\n\n"
                "> **Single Source of Truth**: Root [AGENTS.md](../../AGENTS.md) owns Loading SOP, Hard Red Lines, and Submodule Map.\n\n"
                "1. Read [AGENTS.md](../../AGENTS.md) and inherit nearest submodule `AGENTS.md` along the task path.\n"
                "2. Load only matched topics from the Dispatch Index; check [03_GOTCHAS.md](../../docs/ai/03_GOTCHAS.md) index first.\n"
                "3. On closeout, follow [08_CHECKLISTS.md](../../docs/ai/08_CHECKLISTS.md) Sync Matrix.\n"
                if lang == "en"
                else f"# {name} — TRAE 规则（薄入口）\n\n"
                "> **唯一事实源**：所有加载 SOP、全项目硬红线与子模块地图均以根 [AGENTS.md](../../AGENTS.md) 为准，本文件不重复抄写。\n\n"
                "1. 先读根 [AGENTS.md](../../AGENTS.md)，按加载决策 SOP 就近读取命中子模块 `AGENTS.md`（禁通读全量）。\n"
                "2. 按分发索引拉取命中 `docs/ai/` 专题；坑点先查 [03_GOTCHAS.md](../../docs/ai/03_GOTCHAS.md) 索引再读分域文件。\n"
                "3. 收尾按 [08_CHECKLISTS.md](../../docs/ai/08_CHECKLISTS.md) 同步矩阵核对。\n"
            )
        elif key == "cursor":
            out[".cursor/rules/agents-router.mdc"] = (
                "---\n"
                "description: Route AI tasks to AGENTS.md and progressive-disclosure docs\n"
                "alwaysApply: true\n"
                "---\n"
                "Follow root `AGENTS.md` as the single source of truth for Loading Decision SOP, Hard Red Lines, and Submodule Map.\n"
                "Inherit nearest submodule `AGENTS.md` along the edited path; never preload all files in `docs/ai/`.\n"
            )
        elif key == "copilot":
            out[".github/copilot-instructions.md"] = (
                f"# {name} — Copilot Instructions (Thin Adapter)\n\n"
                "Follow [AGENTS.md](../AGENTS.md) as the single source of truth for loading rules, hard red lines, architecture boundaries, and quality gates.\n"
            )
        else:
            raise ValueError(f"Unsupported adapter '{item}'. Supported: claude, trae, cursor, copilot")
    return out


def write_outputs(root: Path, files: dict[str, str], guard_src: Path | None, guard_dest: str, dry_run: bool, force: bool) -> None:
    created = 0
    skipped = 0
    for rel, content in sorted(files.items()):
        dest = root / rel
        if dest.exists() and not force:
            print(f"[SKIP] {rel} (already exists)")
            skipped += 1
            continue
        if dry_run:
            print(f"[DRY-RUN] would write {rel} ({len(content.encode('utf-8'))} B)")
            created += 1
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        print(f"[OK] wrote {rel}")
        created += 1

    if guard_src is not None:
        dest = root / guard_dest
        if dest.exists() and not force:
            print(f"[SKIP] {guard_dest} (already exists)")
            skipped += 1
        elif dry_run:
            print(f"[DRY-RUN] would copy guard script to {guard_dest}")
            created += 1
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(guard_src, dest)
            print(f"[OK] copied guard script to {guard_dest}")
            created += 1

    print(f"\nSummary: {created} written{' (dry-run)' if dry_run else ''}, {skipped} skipped.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold or scan a repo for the AGENTS.md progressive-disclosure architecture.")
    parser.add_argument("--root", default=".", help="Target repository root (default: .)")
    parser.add_argument("--scan-only", action="store_true", help="Scan repo stacks, existing rules, and module hotspots without writing")
    parser.add_argument("--name", default=None, help="Project name (defaults to root folder name)")
    parser.add_argument("--lang", choices=("zh", "en"), default="zh", help="Document language (default: zh)")
    parser.add_argument("--modules", default="", help="Comma-separated submodule paths for nested AGENTS.md (e.g. src/core,src/ui,tests)")
    parser.add_argument("--domains", default="runtime,architecture,build", help="Comma-separated gotcha domain names (default: runtime,architecture,build)")
    parser.add_argument("--adapters", default="", help="Comma-separated thin tool adapters: claude,trae,cursor,copilot")
    parser.add_argument("--with-guard", action="store_true", help="Copy standalone check_ai_docs.py into target repo")
    parser.add_argument("--guard-dest", default="scripts/check_ai_docs.py", help="Destination path for copied guard script")
    parser.add_argument("--with-skills", action="store_true", help="Scaffold .agents/skills/closeout-sync/SKILL.md in target repo")
    parser.add_argument("--dry-run", action="store_true", help="Preview files without writing")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[ERROR] Target directory not found: {root}", file=sys.stderr)
        return 2

    if args.scan_only:
        scan_repo(root)
        return 0

    name = args.name or root.name
    modules = [m.strip().strip("/\\").replace("\\", "/") for m in args.modules.split(",") if m.strip()]
    domains = [d.strip() for d in args.domains.split(",") if d.strip()]
    adapters = [a.strip() for a in args.adapters.split(",") if a.strip()]

    if not domains:
        print("[ERROR] At least one gotcha domain is required (--domains).", file=sys.stderr)
        return 2

    files: dict[str, str] = {
        "AGENTS.md": build_root_agents(name, args.lang, modules, args.with_guard, args.with_skills),
    }
    for mod in modules:
        files[f"{mod}/AGENTS.md"] = build_submodule_agents(root, mod, modules, args.lang)
    files.update(build_docs_files(name, args.lang, domains, modules, args.with_guard, args.with_skills))
    try:
        files.update(build_adapters(adapters, name, args.lang))
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    guard_src = (Path(__file__).resolve().parent / "check_ai_docs.py") if args.with_guard else None
    write_outputs(root, files, guard_src, args.guard_dest, args.dry_run, args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
