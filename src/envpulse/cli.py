from __future__ import annotations

import argparse
import sys
from pathlib import Path

from envpulse.checks import (
    clean_directories,
    find_cleanable_dirs,
    format_bytes,
    inspect_disk,
    inspect_env,
    inspect_git,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envpulse",
        description="Inspect a project directory for .env issues, Git status, and heavy folders.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Target directory to inspect (default: current directory)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 if .env keys are missing/empty or Git working tree is dirty",
    )

    subparsers = parser.add_subparsers(dest="subcommand")
    clean_parser = subparsers.add_parser(
        "clean",
        help="Dry-run list of removable cache/build directories; pass --yes to delete.",
    )
    clean_parser.add_argument(
        "clean_path",
        nargs="?",
        default=".",
        help="Target directory to clean (default: current directory)",
    )
    clean_parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Delete listed cache/build directories (default is dry-run)",
    )
    return parser


def _run_clean(raw_path: str, *, apply: bool) -> int:
    target = Path(raw_path).expanduser().resolve()
    if not target.exists() or not target.is_dir():
        print(f"Error: directory not found: {target}", file=sys.stderr)
        return 2

    targets = find_cleanable_dirs(target)
    if not targets:
        print("No removable cache/build directories found.")
        return 0

    total_bytes = sum(item.size_bytes for item in targets)
    for item in targets:
        try:
            rel = item.path.relative_to(target)
        except ValueError:
            rel = item.path
        print(f"  {rel}  ({format_bytes(item.size_bytes)})")

    if not apply:
        print(
            f"[dry-run] Would reclaim {format_bytes(total_bytes)} "
            f"across {len(targets)} directories. Pass --yes to delete."
        )
        return 0

    reclaimed = clean_directories(targets, apply=True)
    print(f"[cleaned] Reclaimed {format_bytes(reclaimed)} across {len(targets)} directories.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.subcommand == "clean":
        return _run_clean(args.clean_path, apply=args.yes)

    target = Path(args.path).expanduser().resolve()

    if not target.exists() or not target.is_dir():
        print(f"Error: directory not found: {target}", file=sys.stderr)
        return 2

    env_report = inspect_env(target)
    git_report = inspect_git(target)
    disk_report = inspect_disk(target)

    print(f"Target: {target}")
    print("\n[.env]")
    print(f"  .env present:         {env_report.has_env}")
    print(f"  .env.example present: {env_report.has_example}")
    if env_report.missing_from_env:
        print(f"  missing keys:         {', '.join(env_report.missing_from_env)}")
    if env_report.empty_keys:
        print(f"  empty values:         {', '.join(env_report.empty_keys)}")
    if env_report.secret_keys:
        print(f"  secret-like keys:     {', '.join(env_report.secret_keys)}")

    print("\n[git]")
    if not git_report.is_repo:
        print("  not a git repository")
    else:
        print(f"  branch:               {git_report.branch}")
        print(f"  modified/staged:      {git_report.dirty_count}")
        print(f"  untracked files:      {git_report.untracked_count}")

    print("\n[disk]")
    print(f"  total size:           {format_bytes(disk_report.total_bytes)}")
    if disk_report.heavy_entries:
        for name, size in disk_report.heavy_entries[:5]:
            print(f"  heavy dir ({name}):  {format_bytes(size)}")

    has_issues = bool(
        env_report.missing_from_env
        or env_report.empty_keys
        or (git_report.is_repo and (git_report.dirty_count > 0 or git_report.untracked_count > 0))
    )
    if args.strict and has_issues:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
