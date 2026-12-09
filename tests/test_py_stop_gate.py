import json
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "claude" / "hooks" / "py-stop-gate.sh"
TOOLS = ("ruff", "ty", "complexipy", "jscpd")


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)


def stub_bin(tmp_path: Path, failing: tuple[str, ...]) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in TOOLS:
        code = 1 if tool in failing else 0
        (bin_dir / tool).write_text(f"#!/bin/sh\necho '{tool} stub output'\nexit {code}\n")
    (bin_dir / "uv").write_text("#!/bin/sh\nexit 5\n")
    for stub in bin_dir.iterdir():
        stub.chmod(0o755)
    return bin_dir


def python_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    (repo / "pyproject.toml").write_text("[project]\nname = 'x'\n")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    (repo / "a.py").write_text("x = 1\n")
    return repo


def run_gate(tmp_path: Path, failing: tuple[str, ...]) -> str:
    env = {
        **os.environ,
        "PATH": f"{stub_bin(tmp_path, failing)}{os.pathsep}{os.environ['PATH']}",
        "CLAUDE_PROJECT_DIR": str(python_repo(tmp_path)),
        "TMPDIR": str(tmp_path),
    }
    result = subprocess.run(["sh", str(SCRIPT)], input='{"stop_hook_active": false}',
                            capture_output=True, text=True, env=env, check=True)
    return result.stdout


@pytest.mark.parametrize("failing", [("ruff",), ("ty",), ("ruff", "ty")])
def test_gate_blocks_and_names_failed_checks(tmp_path: Path, failing: tuple[str, ...]) -> None:
    output = json.loads(run_gate(tmp_path, failing))
    assert output["decision"] == "block"
    for tool in TOOLS:
        assert (f"== {tool} failed ==" in output["reason"]) is (tool in failing)


def test_gate_passes_when_checks_pass(tmp_path: Path) -> None:
    assert run_gate(tmp_path, ()) == ""
