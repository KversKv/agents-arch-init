# Reference: Tech Stack Adaptation & Machine Guards

Read this reference during Step 4 to translate prose red lines into deterministic linter rules, layering guards, ratchets, and CI checks for the target repository's stack.

## Contents

1. [Rule Mechanization Matrix](#1-rule-mechanization-matrix)
2. [Stack-Specific Guard Recipes](#2-stack-specific-guard-recipes)
3. [Ratchet Pattern for Brownfield Repos](#3-ratchet-pattern-for-brownfield-repos)
4. [CI Integration Recipes](#4-ci-integration-recipes)
5. [Monorepo Adaptation](#5-monorepo-adaptation)

---

## 1. Rule Mechanization Matrix

Before adding a rule to root `AGENTS.md`, ask: **Can a linter, compiler, AST check, or test catch this?**

| Category | Keep in `AGENTS.md`? | Enforce by Machine |
|---|---|---|
| Forbidden imports / layer direction | 1-line summary + pointer | Architecture test / `import-linter` / `eslint-plugin-boundaries` / `depcruise` / Cargo workspace crates |
| Debug prints / bare catch / unused vars | Pointer only | `ruff` / `eslint` / `golangci-lint` / `clippy` / `clang-tidy` |
| Banned legacy APIs (e.g., `setFixedHeight`, `eval`, hardcoded secrets) | 1-line rationale if non-obvious | Linter rule or ratchet test (`<= baseline`) |
| Broken doc links, `file:///` paths, `AGENTS.md` size/bullet budgets, `§N` index sync, Submodule Map drift | Budget rule only | `scripts/check_ai_docs.py` in CI |
| Hardware safety, domain invariants, UX tone, commit/PR policy, product boundaries | **Yes (Hard Red Line)** | Human review + targeted unit tests where feasible |

---

## 2. Stack-Specific Guard Recipes

### Python
- **Lint & Typecheck**: `ruff` (`E9`, `F`, `E722`, `T20` with `per-file-ignores` for CLI/demo files) + `mypy` or `pyright`.
- **Layering Guard**: `import-linter` OR a ~60-line stdlib `ast` pytest (`tests/test_architecture_layers.py`) walking `ast.Import` / `ast.ImportFrom` to forbid e.g. `core/` and `infra/` importing `ui/`.
- **Doc Guard Integration**: Either run `python scripts/check_ai_docs.py` directly in CI or wrap its check functions in `tests/test_ai_docs.py` so `pytest` runs it automatically.
- **Sync Matrix typical targets**: `DIRECTORY_STRUCTURE.txt` (if maintained), `pyproject.toml` / `requirements.txt`, packaging specs (`*.spec` / `MANIFEST.in`), `docs/` / `helps/`.

### TypeScript / JavaScript (App or Monorepo)
- **Lint & Typecheck**: `eslint` (`no-console`, `no-restricted-imports`, `eslint-plugin-boundaries`) + `tsc --noEmit` (or `biome`).
- **Layering Guard**: `dependency-cruiser` (`depcruise --validate`) or ESLint `boundaries/element-types` + `import/no-restricted-paths`.
- **Doc Guard Integration**: Add `"check:ai-docs": "python3 scripts/check_ai_docs.py"` to `package.json` scripts (or Node/CI step) and run in PR workflow.
- **Sync Matrix typical targets**: `package.json` / workspace lockfile, `tsconfig.json` path aliases, `turbo.json` / `nx.json`, OpenAPI / schema exports.

### Go
- **Lint**: `golangci-lint` (`forbidigo` for banned APIs, `depguard` for layer import restrictions, `errcheck`).
- **Layering Guard**: Enforce via `internal/` package visibility + `depguard` rules in `.golangci.yml`.
- **Doc Guard Integration**: Add a Makefile / Taskfile target `check-ai-docs` calling `python3 scripts/check_ai_docs.py`.
- **Sync Matrix typical targets**: `go.mod`, `cmd/` entrypoints, `api/` / protobuf definitions, deployment manifests.

### Rust
- **Lint**: `cargo clippy --all-targets -- -D warnings` + `clippy.toml` (`disallowed-methods`, `disallowed-types`).
- **Layering Guard**: Split architectural layers into separate Cargo workspace crates so Cargo enforces DAG dependencies at compile time!
- **Doc Guard Integration**: Run `python3 scripts/check_ai_docs.py` alongside `cargo test` in CI.
- **Sync Matrix typical targets**: workspace `Cargo.toml`, feature flags, FFI/ABI headers, build scripts.

### C / C++ / Embedded / Firmware
- **Lint**: `clang-tidy`, `cppcheck`, compiler `-Wall -Wextra -Werror`.
- **Layering Guard**: Enforce via CMake target link visibility (`PRIVATE` vs `PUBLIC`) and include-dir isolation; optional Python include-scanner test checking `#include` direction.
- **Special Red Lines**: Always document hardware-destructive invariants (power sequencing, register lock/unlock order, watchdog/ISR timing, DMA buffer alignment) in root or driver `AGENTS.md`, and extract register maps into sibling `REFERENCE.md`.
- **Sync Matrix typical targets**: `CMakeLists.txt` / linker scripts, HAL/board configs, generated headers, flash/packaging manifests.

### Java / Kotlin (JVM)
- **Lint & Layering**: `ArchUnit` (JUnit tests enforcing package/layer dependencies) + `SpotBugs` / `Detekt` / `Checkstyle`.
- **Sync Matrix typical targets**: `settings.gradle` / `pom.xml`, DB migration scripts (`flyway`/`liquibase`), OpenAPI specs.

---

## 3. Ratchet Pattern for Brownfield Repos

When retrofitting a large existing codebase, never block adoption on fixing hundreds of legacy violations at once:

1. Measure current counts per file (e.g., legacy `print()`, banned API calls, oversized `AGENTS.md` files).
2. Store the exact per-file baseline in code or `.ai-docs-guard.json`.
3. Fail CI if:
   - Any **new file** introduces a violation (`count > 0`), OR
   - Any **existing file** increases above its baseline (`count > baseline[file]`).
4. When engineers clean up a file, lower its baseline (optionally warn or fail when `count < baseline` if the team wants strict tightening).

For `AGENTS.md` size budgets, `scripts/check_ai_docs.py --write-baseline` automates step 1–2 into `.ai-docs-guard.json`.

---

## 4. CI Integration Recipes

### GitHub Actions (`.github/workflows/ai-docs-guard.yml` or step in main CI)
```yaml
- name: AI docs architecture guard
  run: python3 scripts/check_ai_docs.py
```
*(On Windows runners use `python scripts/check_ai_docs.py`.)*

### Pre-commit (`.pre-commit-config.yaml`)
```yaml
- repo: local
  hooks:
    - id: ai-docs-guard
      name: Check AGENTS.md & docs/ai integrity
      entry: python scripts/check_ai_docs.py
      language: system
      pass_filenames: false
      files: '(AGENTS\.md|SKILL\.md|^docs/ai/)'
```

---

## 5. Monorepo Adaptation

For large monorepos (`apps/`, `packages/`, `services/`, `libs/`):

- **Root `AGENTS.md`**: Global SOP, cross-repo Hard Red Lines, Workspace Map (`apps/*`, `packages/*`, `services/*`), shared CI/build commands.
- **Group Router `AGENTS.md`** (`apps/AGENTS.md`, `services/AGENTS.md`, `packages/AGENTS.md`, ≤ 4 KB each): Conventions shared by that tier (e.g., all services expose `/healthz`, use structured logging, emit OpenTelemetry spans).
- **Package Leaf `AGENTS.md`** (`services/billing/AGENTS.md`, ≤ 5 KB each): Service-specific contracts, owned tables/topics, external dependencies, local pitfalls.
- **Gotchas domains**: Split by cross-cutting concern (`build_ci.md`, `database.md`, `messaging.md`, `auth_security.md`, `frontend.md`), not by team org chart.
- **Directory depth**: Keep `AGENTS.md` nesting ≤ 3 levels below root (Root → Group Router → Package Leaf) to avoid token accumulation when inheriting top-down.
