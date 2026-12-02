from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

HEAVY_DIRS = {
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
    "target",
}
SECRET_HINTS = ("SECRET", "TOKEN", "PASSWORD", "API_KEY", "PRIVATE_KEY")


@dataclass
class EnvReport:
    has_env: bool
    has_example: bool
    missing_from_env: list[str]
    empty_keys: list[str]
    secret_keys: list[str]


@dataclass
class GitReport:
    is_repo: bool
    branch: str = ""
    dirty_count: int = 0
    untracked_count: int = 0


@dataclass
class DiskReport:
    total_bytes: int
    heavy_entries: list[tuple[str, int]]


def _parse_env_keys(path: Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            entries[key] = val
    return entries


def inspect_env(root: Path) -> EnvReport:
    env_path = root / ".env"
    example_path = root / ".env.example"

    has_env = env_path.is_file()
    has_example = example_path.is_file()

    env_map = _parse_env_keys(env_path) if has_env else {}
    example_map = _parse_env_keys(example_path) if has_example else {}

    missing_from_env = sorted(k for k in example_map if k not in env_map)
    empty_keys = sorted(k for k, v in env_map.items() if v == "")
    secret_keys = sorted(
        k for k in env_map if any(hint in k.upper() for hint in SECRET_HINTS)
    )

    return EnvReport(
        has_env=has_env,
        has_example=has_example,
        missing_from_env=missing_from_env,
        empty_keys=empty_keys,
        secret_keys=secret_keys,
    )


def inspect_git(root: Path) -> GitReport:
    inside = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return GitReport(is_repo=False)

    branch_res = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    branch = branch_res.stdout.strip() if branch_res.returncode == 0 else "unknown"

    status_res = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    dirty_count = 0
    untracked_count = 0
    if status_res.returncode == 0:
        for line in status_res.stdout.splitlines():
            if len(line) < 2:
                continue
            if line.startswith("??"):
                untracked_count += 1
            else:
                dirty_count += 1

    return GitReport(
        is_repo=True,
        branch=branch,
        dirty_count=dirty_count,
        untracked_count=untracked_count,
    )


def _dir_size(path: Path) -> int:
    total = 0
    for item in path.rglob("*"):
        if item.is_file() and not item.is_symlink():
            try:
                total += item.stat().st_size
            except OSError:
                continue
    return total


def inspect_disk(root: Path) -> DiskReport:
    total_bytes = 0
    heavy: list[tuple[str, int]] = []

    for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if child.is_symlink():
            continue
        if child.is_file():
            try:
                total_bytes += child.stat().st_size
            except OSError:
                continue
        elif child.is_dir():
            size = _dir_size(child)
            total_bytes += size
            if child.name in HEAVY_DIRS or size >= 50 * 1024 * 1024:
                heavy.append((child.name, size))

    heavy.sort(key=lambda pair: pair[1], reverse=True)
    return DiskReport(total_bytes=total_bytes, heavy_entries=heavy)


def format_bytes(num_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(num_bytes)
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024.0
    return f"{num_bytes} B"
