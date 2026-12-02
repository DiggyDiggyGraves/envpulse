from pathlib import Path

from envpulse.checks import format_bytes, inspect_disk, inspect_env


def test_inspect_env_detects_missing_empty_and_secrets(tmp_path: Path) -> None:
    (tmp_path / ".env.example").write_text(
        "APP_ENV=dev\nAPI_KEY=\nDB_URL=postgres://localhost/app\n",
        encoding="utf-8",
    )
    (tmp_path / ".env").write_text(
        "APP_ENV=dev\nAPI_KEY=\nSECRET_TOKEN=abc123\n",
        encoding="utf-8",
    )

    report = inspect_env(tmp_path)

    assert report.has_env is True
    assert report.has_example is True
    assert report.missing_from_env == ["DB_URL"]
    assert report.empty_keys == ["API_KEY"]
    assert report.secret_keys == ["API_KEY", "SECRET_TOKEN"]


def test_inspect_disk_flags_known_heavy_dirs(tmp_path: Path) -> None:
    cache_dir = tmp_path / "__pycache__"
    cache_dir.mkdir()
    (cache_dir / "mod.cpython-313.pyc").write_bytes(b"x" * 2048)

    report = inspect_disk(tmp_path)

    assert report.total_bytes >= 2048
    assert [name for name, _ in report.heavy_entries] == ["__pycache__"]


def test_format_bytes() -> None:
    assert format_bytes(512) == "512 B"
    assert format_bytes(1024) == "1.0 KB"
