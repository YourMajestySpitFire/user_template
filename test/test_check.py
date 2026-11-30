"""Proste testy dla scripts/check.py (uruchom: pytest)."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check.py"

spec = importlib.util.spec_from_file_location("check", SCRIPT)
check = importlib.util.module_from_spec(spec)
sys.modules["check"] = check
spec.loader.exec_module(check)


def test_build_steps_check_mode():
    steps = {s.name: s.cmd for s in check.build_steps(fix=False)}
    assert "--check" in steps["ruff format"]
    assert "--fix" not in steps["ruff check"]
    assert "-check" in steps["terraform fmt"]


def test_build_steps_fix_mode():
    steps = {s.name: s.cmd for s in check.build_steps(fix=True)}
    assert "--fix" in steps["ruff check"]
    assert "--check" not in steps["ruff format"]
    assert "-check" not in steps["terraform fmt"]


def test_build_steps_includes_validate_when_initialized(monkeypatch, tmp_path):
    monkeypatch.setattr(check, "ROOT", tmp_path)
    assert "terraform validate" not in [s.name for s in check.build_steps(fix=False)]
    (tmp_path / ".terraform").mkdir()
    assert [s.cmd for s in check.build_steps(fix=False) if s.name == "terraform validate"] == [
        ["terraform", "validate"]
    ]


def test_run_skips_missing_tool(capsys):
    step = check.Step("fake", "ruff", ["x"], "narzedzie-ktorego-nie-ma-xyz")
    assert check.run(step) is True
    assert "SKIP" in capsys.readouterr().out


@pytest.mark.parametrize("returncode", [0, 1])
def test_run_reports_command_result(monkeypatch, capsys, returncode):
    step = check.Step("example", "ruff", ["ruff", "check", "scripts"], "ruff")
    monkeypatch.setattr(check.shutil, "which", lambda tool: "/usr/bin/ruff")

    def fake_run(cmd, **kwargs):
        assert cmd == step.cmd
        assert kwargs == {"cwd": check.ROOT, "capture_output": True, "text": True}
        return subprocess.CompletedProcess(cmd, returncode, stdout="output\n", stderr="error\n")

    monkeypatch.setattr(check.subprocess, "run", fake_run)
    assert check.run(step) is (returncode == 0)
    output = capsys.readouterr().out
    if returncode == 0:
        assert "OK" in output
        assert "output" not in output
    else:
        assert "FAIL" in output
        assert "output\nerror" in output


@pytest.mark.parametrize("fails", [False, True])
def test_main_filters_steps_and_reports_failures(monkeypatch, capsys, fails):
    steps = [
        check.Step("lint", "ruff", ["ruff"], "ruff"),
        check.Step("format", "terraform", ["terraform"], "terraform"),
        check.Step("validate", "terraform", ["terraform"], "terraform"),
    ]
    executed = []
    monkeypatch.setattr(sys, "argv", ["check.py", "--fix", "--skip", "ruff"])

    def fake_build_steps(fix):
        assert fix is True
        return steps

    def fake_run(step):
        executed.append(step.name)
        return not (fails and step.name == "format")

    monkeypatch.setattr(check, "build_steps", fake_build_steps)
    monkeypatch.setattr(check, "run", fake_run)
    assert check.main() == int(fails)
    assert executed == ["format", "validate"]
    output = capsys.readouterr().out
    assert ("Niepowodzenia: format" if fails else "Wszystko OK.") in output


def test_help_exits_zero():
    result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "--fix" in result.stdout
