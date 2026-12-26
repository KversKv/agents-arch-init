#!/usr/bin/env python3
"""Zero-dependency AI collaboration docs guard for AGENTS.md + docs/ai/ architectures.

Works across any language/stack (Python 3.9+ stdlib only). Run directly in CI or wrap in tests.

Checks:
  1. Broken relative links & forbidden local absolute paths (file:///, C:/..., /Users/..., /home/...)
  2. Bare file:/// references outside code fences / inline code
  3. AGENTS.md single-bullet length budget (default <= 300 chars)
  4. AGENTS.md byte-size budget with dynamic router detection (router <= 4 KB, leaf <= 5 KB; ratchet baselines)
  5. docs/ai/memory.md byte-size budget (default <= 5 KB)
  6. docs/ai/03_GOTCHAS.md index (§1..§N) exact match with docs/ai/gotchas/*.md headers
  7. All 03§N / 03_GOTCHAS §N pointers resolve to valid index entries
  8. Root AGENTS.md Submodule Map covers every on-disk submodule AGENTS.md with zero dead links
  9. Optional unfinished [TODO:...] placeholder check (--strict-todo)
 10. Optional inline-code path drift check (--check-code-paths) for backticked repo paths in AGENTS.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

DEFAULT_CONFIG: dict[str, Any] = {
    "bullet_max": 300,
    "router_max": 4 * 1024,
    "leaf_max": 5 * 1024,
    "memory_max": 5 * 1024,
    "skip_dirs": [
        ".git",
        ".venv",
        "venv",
        "env",
        "dist",
        "build",
        "out",
        "target",
        "__pycache__",
        "node_modules",
        "vendor",
        ".tox",
        ".mypy_cache",
        ".pytest_cache",
        "Results",
        "Temp",
        "Temp_Docs",
    ],
    "doc_globs": [
        "AGENTS.md",
        "**/AGENTS.md",
        "CLAUDE.md",
        "docs/ai/**/*.md",
        "docs/plans/*.md",
        ".trae/rules/*.md",
        ".cursor/rules/*.mdc",
        ".github/copilot-instructions.md",
        ".agents/skills/**/SKILL.md",
    ],
    "size_baseline": {},
    "code_path_ignore": [],
}

LINK_RE = re.compile(r"(!?)\[([^\]]*)\]\(([^)]+)\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
SECTION_RE = re.compile(r"^##\s+(\d+)\.\s+")
INDEX_ROW_RE = re.compile(r"^\|\s*(?:§\s*)?(\d+)\s*\|")
POINTER_RE = re.compile(r"03(?:_GOTCHAS)?\s*§\s*(\d+)")
BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")
TODO_RE = re.compile(r"\[TODO:[^\]]*\]")
LOCAL_ABS_RE = re.compile(r"^(?:file:///|[A-Za-z]:[/\\]|/(?:Users|home|root|var|tmp|opt)/)", re.I)
BAD_TARGET_CHARS = set("?*+()[]{}|\\^$<>=:;,\"'`")
BAD_CODE_PATH_CHARS = set(" \t?*+()[]{}|\\^$<>=;,\"'~")
EXT_RE = re.compile(r"^\.[A-Za-z0-9]{1,8}$")


def _norm_size(path: Path) -> int:
    text = path.read_text(encoding="utf-8", errors="replace")
    return len(text.replace("\r\n", "\n").encode("utf-8"))


def _visible_lines(text: str) -> list[str]:
    """Strip fenced code blocks and inline code spans while preserving line indices."""
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else INLINE_CODE_RE.sub("", line))
    return out


def _split_target(inner: str) -> str:
    s = inner.strip()
    if s.startswith("<") and ">" in s:
        return s[1 : s.index(">")]
    m = re.match(r"^(\S+)", s)
    return m.group(1) if m else s


def _looks_like_path(target: str) -> bool:
    if LOCAL_ABS_RE.match(target):
        return True
    if target.startswith(("#", "http://", "https://", "mailto:", "data:", "tel:")):
        return False
    if any(c in BAD_TARGET_CHARS for c in target):
        return False
    return ("/" in target) or ("." in target)


def load_config(root: Path, config_path: Path | None) -> dict[str, Any]:
    cfg = {
        k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v)
        for k, v in DEFAULT_CONFIG.items()
    }
    candidate = config_path or (root / ".ai-docs-guard.json")
    if candidate.is_file():
        user_cfg = json.loads(candidate.read_text(encoding="utf-8"))
        if not isinstance(user_cfg, dict):
            raise ValueError(f"Config must be a JSON object: {candidate}")
        for key, value in user_cfg.items():
            if key in cfg:
                cfg[key] = value
    return cfg


def iter_md_files(root: Path, cfg: dict[str, Any]) -> list[Path]:
    skip_dirs = set(cfg["skip_dirs"])
    out: list[Path] = []
    seen: set[Path] = set()
    for pat in cfg["doc_globs"]:
        for p in root.glob(pat):
            if p in seen or not p.is_file():
                continue
            seen.add(p)
            rel_parts = p.relative_to(root).parts
            if any(part in skip_dirs for part in rel_parts):
                continue
            out.append(p)
    return sorted(out)


def iter_agents_files(md_files: list[Path]) -> list[Path]:
    return [p for p in md_files if p.name == "AGENTS.md"]


def detect_router_agents(root: Path, agents: list[Path]) -> set[str]:
    """Any non-root AGENTS.md that has a descendant AGENTS.md is a router (4 KB budget)."""
    dirs = {p.parent for p in agents if p.parent != root}
    return {
        p.relative_to(root).as_posix()
        for p in agents
        if p.parent != root and any(d != p.parent and p.parent in d.parents for d in dirs)
    }


def check_links(root: Path, md_files: list[Path]) -> list[str]:
    problems: list[str] = []
    for path in md_files:
        rel = path.relative_to(root).as_posix()
        for lineno, raw in enumerate(_visible_lines(path.read_text(encoding="utf-8", errors="replace")), 1):
            for _bang, label, inner in LINK_RE.findall(raw):
                target = _split_target(inner)
                if not target:
                    continue
                if LOCAL_ABS_RE.match(target):
                    problems.append(f"{rel}:{lineno}: local absolute path link [{label}]({target})")
                    continue
                if not _looks_like_path(target):
                    continue
                clean = unquote(target.split("#", 1)[0])
                if not clean:
                    continue
                if not (path.parent / clean).exists():
                    problems.append(f"{rel}:{lineno}: broken link [{label}]({target})")
    return problems


def check_bare_file_urls(root: Path, md_files: list[Path]) -> list[str]:
    problems: list[str] = []
    for path in md_files:
        rel = path.relative_to(root).as_posix()
        for lineno, raw in enumerate(_visible_lines(path.read_text(encoding="utf-8", errors="replace")), 1):
            if "file:///" in raw.lower():
                problems.append(f"{rel}:{lineno}: bare file:/// path: {raw.strip()[:100]}")
    return problems


def check_bullet_budget(root: Path, agents: list[Path], bullet_max: int) -> list[str]:
    problems: list[str] = []
    for path in agents:
        rel = path.relative_to(root).as_posix()
        for lineno, raw in enumerate(_visible_lines(path.read_text(encoding="utf-8", errors="replace")), 1):
            if not BULLET_RE.match(raw):
                continue
            length = len(raw.strip())
            if length > bullet_max:
                problems.append(f"{rel}:{lineno}: bullet {length} chars > {bullet_max}: {raw.strip()[:80]}")
    return problems


def check_agents_size(root: Path, agents: list[Path], cfg: dict[str, Any]) -> list[str]:
    routers = detect_router_agents(root, agents)
    router_max = int(cfg["router_max"])
    leaf_max = int(cfg["leaf_max"])
    baseline: dict[str, int] = {k: int(v) for k, v in cfg.get("size_baseline", {}).items()}
    problems: list[str] = []
    for path in agents:
        rel = path.relative_to(root).as_posix()
        if rel == "AGENTS.md":
            continue
        size = _norm_size(path)
        limit = router_max if rel in routers else leaf_max
        kind = "router" if rel in routers else "leaf"
        if rel in baseline:
            if size > baseline[rel]:
                problems.append(f"{rel}: {size} B > baseline {baseline[rel]} B ({kind}, ratchet: shrink-only)")
            continue
        if size > limit:
            problems.append(f"{rel}: {size} B > {kind} budget {limit} B")
    return problems


def check_memory_size(root: Path, memory_max: int) -> list[str]:
    memory = root / "docs/ai/memory.md"
    if not memory.is_file():
        return []
    size = _norm_size(memory)
    if size > memory_max:
        return [f"docs/ai/memory.md: {size} B > {memory_max} B (durable conventions only, no changelog)"]
    return []


def _read_gotchas_index(root: Path) -> set[int]:
    index = root / "docs/ai/03_GOTCHAS.md"
    if not index.is_file():
        return set()
    return {
        int(m.group(1))
        for line in index.read_text(encoding="utf-8", errors="replace").splitlines()
        if (m := INDEX_ROW_RE.match(line))
    }


def check_gotchas_sync(root: Path) -> list[str]:
    index_path = root / "docs/ai/03_GOTCHAS.md"
    gotchas_dir = root / "docs/ai/gotchas"
    if not index_path.is_file() or not gotchas_dir.is_dir():
        return []

    problems: list[str] = []
    index_numbers = _read_gotchas_index(root)
    if not index_numbers:
        problems.append("docs/ai/03_GOTCHAS.md: gotchas index table has no §N rows")
        return problems

    expected = set(range(1, max(index_numbers) + 1))
    if index_numbers != expected:
        missing = sorted(expected - index_numbers)
        problems.append(f"docs/ai/03_GOTCHAS.md: §N index must be continuous from 1; missing {missing}")

    seen: dict[int, str] = {}
    for path in sorted(gotchas_dir.glob("*.md")):
        rel = path.relative_to(root).as_posix()
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            m = SECTION_RE.match(line)
            if not m:
                continue
            n = int(m.group(1))
            if n in seen:
                problems.append(f"gotchas duplicate §{n}: in both {seen[n]} and {rel}")
            seen[n] = rel

    only_index = sorted(index_numbers - set(seen))
    only_domain = sorted(set(seen) - index_numbers)
    if only_index or only_domain:
        problems.append(
            f"docs/ai/03_GOTCHAS.md vs docs/ai/gotchas/ mismatch: "
            f"only in index={only_index}, only in domain files={only_domain}"
        )
    return problems


def check_gotchas_pointers(root: Path, md_files: list[Path]) -> list[str]:
    index_numbers = _read_gotchas_index(root)
    if not index_numbers:
        return []
    problems: list[str] = []
    for path in md_files:
        rel = path.relative_to(root).as_posix()
        text = "\n".join(_visible_lines(path.read_text(encoding="utf-8", errors="replace")))
        for n in sorted({int(m.group(1)) for m in POINTER_RE.finditer(text)}):
            if n not in index_numbers:
                problems.append(f"{rel}: pointer 03§{n} does not exist in docs/ai/03_GOTCHAS.md")
    return problems


def check_submodule_map(root: Path, agents: list[Path]) -> list[str]:
    root_agents = root / "AGENTS.md"
    if not root_agents.is_file():
        return ["AGENTS.md: root router AGENTS.md not found"]

    mapped: set[str] = set()
    problems: list[str] = []
    for raw in _visible_lines(root_agents.read_text(encoding="utf-8", errors="replace")):
        for _bang, _label, inner in LINK_RE.findall(raw):
            target = _split_target(inner)
            clean = unquote(target.split("#", 1)[0])
            if not clean.endswith("AGENTS.md"):
                continue
            resolved = (root_agents.parent / clean).resolve()
            if not resolved.exists():
                problems.append(f"AGENTS.md: submodule map points to missing file {clean}")
                continue
            try:
                mapped.add(resolved.relative_to(root.resolve()).as_posix())
            except ValueError:
                problems.append(f"AGENTS.md: submodule map link escapes repo root: {clean}")

    for path in agents:
        rel = path.relative_to(root).as_posix()
        if rel == "AGENTS.md" or rel in mapped:
            continue
        parent = path.parent
        covered = False
        while parent != root and parent != parent.parent:
            candidate = parent / "AGENTS.md"
            if candidate.exists() and candidate.relative_to(root).as_posix() in mapped:
                covered = True
                break
            parent = parent.parent
        if not covered:
            problems.append(f"{rel}: not covered by root AGENTS.md Submodule Map (directly or via mapped parent)")
    return problems


def check_todos(root: Path, md_files: list[Path]) -> list[str]:
    problems: list[str] = []
    for path in md_files:
        rel = path.relative_to(root).as_posix()
        for lineno, raw in enumerate(_visible_lines(path.read_text(encoding="utf-8", errors="replace")), 1):
            if TODO_RE.search(raw):
                problems.append(f"{rel}:{lineno}: unfinished placeholder: {raw.strip()[:90]}")
    return problems


def _non_fenced_lines(text: str) -> list[str]:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return out


def check_code_paths(root: Path, agents: list[Path], cfg: dict[str, Any]) -> list[str]:
    """Detect stale backticked repo paths (e.g. `src/foo/bar.py`) inside AGENTS.md."""
    skip_dirs = set(cfg["skip_dirs"])
    ignores = tuple(str(x).strip().strip("/") for x in cfg.get("code_path_ignore", []) if str(x).strip())
    top_dirs = {
        p.name
        for p in root.iterdir()
        if p.is_dir() and p.name not in skip_dirs
    }
    if not top_dirs:
        return []

    problems: list[str] = []
    for path in agents:
        rel = path.relative_to(root).as_posix()
        for lineno, raw in enumerate(_non_fenced_lines(path.read_text(encoding="utf-8", errors="replace")), 1):
            for span in CODE_SPAN_RE.findall(raw):
                token = span.strip()
                if not token or "/" not in token or "..." in token:
                    continue
                if token.startswith(("/", ".", "-", "@", "http://", "https://")):
                    continue
                # Allow `path/to/file.py::symbol` or `path/to/file.py#L10`
                candidate = token.split("::", 1)[0].split("#", 1)[0]
                if ":" in candidate or any(c in BAD_CODE_PATH_CHARS for c in candidate):
                    continue
                first = candidate.split("/", 1)[0]
                if first not in top_dirs:
                    continue
                if any(candidate == ig or candidate.startswith(ig + "/") for ig in ignores):
                    continue
                is_dir_ref = candidate.endswith("/")
                clean = candidate.rstrip("/")
                if not is_dir_ref and not EXT_RE.match(Path(clean).suffix):
                    continue
                if not (root / clean).exists() and not (path.parent / clean).exists():
                    problems.append(f"{rel}:{lineno}: missing code path `{token}`")
    return problems


def write_size_baseline(root: Path, config_path: Path | None) -> Path:
    cfg = load_config(root, config_path)
    md_files = iter_md_files(root, cfg)
    agents = iter_agents_files(md_files)
    routers = detect_router_agents(root, agents)
    router_max = int(cfg["router_max"])
    leaf_max = int(cfg["leaf_max"])

    new_baseline: dict[str, int] = {}
    for path in agents:
        rel = path.relative_to(root).as_posix()
        if rel == "AGENTS.md":
            continue
        size = _norm_size(path)
        limit = router_max if rel in routers else leaf_max
        if size > limit:
            new_baseline[rel] = size

    dest = config_path or (root / ".ai-docs-guard.json")
    existing: dict[str, Any] = {}
    if dest.is_file():
        existing = json.loads(dest.read_text(encoding="utf-8"))
    existing["size_baseline"] = dict(sorted(new_baseline.items()))
    dest.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return dest


def run_all_checks(
    root: Path,
    cfg: dict[str, Any],
    strict_todo: bool = False,
    verify_code_paths: bool = False,
) -> dict[str, list[str]]:
    md_files = iter_md_files(root, cfg)
    agents = iter_agents_files(md_files)
    results = {
        "links": check_links(root, md_files),
        "bare_file_urls": check_bare_file_urls(root, md_files),
        "bullet_budget": check_bullet_budget(root, agents, int(cfg["bullet_max"])),
        "agents_size": check_agents_size(root, agents, cfg),
        "memory_size": check_memory_size(root, int(cfg["memory_max"])),
        "gotchas_sync": check_gotchas_sync(root),
        "gotchas_pointers": check_gotchas_pointers(root, md_files),
        "submodule_map": check_submodule_map(root, agents),
    }
    if strict_todo:
        results["todos"] = check_todos(root, md_files)
    if verify_code_paths:
        results["code_paths"] = check_code_paths(root, agents, cfg)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate AGENTS.md + docs/ai/ collaboration architecture.")
    parser.add_argument("--root", default=".", help="Repository root directory (default: .)")
    parser.add_argument("--config", default=None, help="Optional JSON config path (default: <root>/.ai-docs-guard.json)")
    parser.add_argument("--strict-todo", action="store_true", help="Fail if unfinished [TODO:...] markers remain")
    parser.add_argument(
        "--check-code-paths",
        action="store_true",
        help="Verify backticked repo paths in AGENTS.md still exist on disk",
    )
    parser.add_argument("--write-baseline", action="store_true", help="Write/update size_baseline ratchet in config")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON summary")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    config_path = Path(args.config).resolve() if args.config else None

    if not root.is_dir():
        print(f"[ERROR] Root directory not found: {root}", file=sys.stderr)
        return 2

    if args.write_baseline:
        dest = write_size_baseline(root, config_path)
        print(f"[OK] Updated size_baseline in {dest}")
        return 0

    try:
        cfg = load_config(root, config_path)
    except Exception as exc:
        print(f"[ERROR] Failed to load config: {exc}", file=sys.stderr)
        return 2

    results = run_all_checks(
        root,
        cfg,
        strict_todo=args.strict_todo,
        verify_code_paths=args.check_code_paths,
    )
    failed = {k: v for k, v in results.items() if v}

    if args.as_json:
        print(json.dumps({"ok": not failed, "checks": results}, indent=2, ensure_ascii=False))
        return 0 if not failed else 1

    for name, issues in results.items():
        status = "PASS" if not issues else f"FAIL ({len(issues)})"
        print(f"[{status}] {name}")
        for item in issues:
            print(f"  - {item}")

    if failed:
        total = sum(len(v) for v in failed.values())
        print(f"\nAI docs guard failed with {total} issue(s).")
        return 1

    print(f"\nAll {len(results)} AI docs checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
