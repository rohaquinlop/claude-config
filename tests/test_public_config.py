import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SETTINGS = "claude/settings.json"
PRIVATE_PATTERNS = {
    "home-path": re.compile(r"/Users/"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
}


def git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                          check=True).stdout


def has_automode(settings_text: str) -> bool:
    return "autoMode" in json.loads(settings_text)


def private_hits(text: str) -> list[str]:
    return [name for name, pattern in PRIVATE_PATTERNS.items() if pattern.search(text)]


@pytest.mark.parametrize(("settings", "expected"), [
    ({"model": "opus"}, False),
    ({"model": "opus", "autoMode": {"environment": ["x"]}}, True),
])
def test_has_automode(settings: dict, expected: bool) -> None:
    assert has_automode(json.dumps(settings)) is expected


@pytest.mark.parametrize(("text", "expected"), [
    ("plain text", []),
    ("see /Users/someone/repo", ["home-path"]),
    ("mail me at someone@example.io", ["email"]),
])
def test_private_hits(text: str, expected: list[str]) -> None:
    assert private_hits(text) == expected


def test_committed_settings_has_no_automode() -> None:
    assert not has_automode(git("show", f":{SETTINGS}"))


@pytest.mark.parametrize("path", git("ls-files", "claude").splitlines())
def test_tracked_file_has_no_private_data(path: str) -> None:
    assert private_hits(git("show", f":{path}")) == []


def test_install_filter_strips_automode(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "claude").mkdir(parents=True)
    shutil.copy2(ROOT / SETTINGS, repo / SETTINGS)
    for name in ("install.sh", ".gitattributes"):
        shutil.copy2(ROOT / name, repo / name)
    git("init", "-q", cwd=tmp_path / "repo")
    home = tmp_path / "home"
    subprocess.run(["bash", str(repo / "install.sh")], check=True, capture_output=True,
                   env={**os.environ, "HOME": str(home)})

    settings = repo / SETTINGS
    data = json.loads(settings.read_text())
    data["autoMode"] = {"environment": ["private"]}
    settings.write_text(json.dumps(data, indent=2))
    git("add", "-A", cwd=repo)

    staged = json.loads(git("show", f":{SETTINGS}", cwd=repo))
    assert "autoMode" not in staged
    assert staged == {k: v for k, v in data.items() if k != "autoMode"}
    assert "autoMode" in json.loads(settings.read_text())


def test_install_fails_without_jq(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in ("dirname", "date"):
        found = shutil.which(tool)
        assert found
        (bin_dir / tool).symlink_to(found)
    result = subprocess.run(["/bin/bash", str(ROOT / "install.sh")], check=False, capture_output=True,
                            text=True, env={"PATH": str(bin_dir), "HOME": str(tmp_path / "home")})
    assert result.returncode == 1
    assert "jq is required" in result.stderr
