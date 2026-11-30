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


def test_run_skips_missing_tool(capsys):
    step = check.Step("fake", "ruff", ["x"], "narzedzie-ktorego-nie-ma-xyz")
    assert check.run(step) is True
    assert "SKIP" in capsys.readouterr().out


@pytest.mark.parametrize("returncode", [0, 1])
def test_run_available_tool(monkeypatch, capsys, returncode):
    step = check.Step("fake", "ruff", ["ruff", "check"], "ruff")
    monkeypatch.setattr(check.shutil, "which", lambda tool: "/usr/bin/ruff")

    def run_command(cmd, *, cwd, capture_output, text):
        assert cmd == step.cmd
        assert cwd == check.ROOT
        assert capture_output is True
        assert text is True
        return subprocess.CompletedProcess(cmd, returncode, stdout="output\n", stderr="error\n")

    monkeypatch.setattr(check.subprocess, "run", run_command)
    assert check.run(step) is (returncode == 0)
    output = capsys.readouterr().out
    if returncode == 0:
        assert "OK    fake" in output
        assert "output" not in output
    else:
        assert "FAIL  fake" in output
        assert "output\nerror" in output


@pytest.mark.parametrize("initialized", [False, True])
def test_build_steps_validate_only_after_init(monkeypatch, tmp_path, initialized):
    monkeypatch.setattr(check, "ROOT", tmp_path)
    if initialized:
        (tmp_path / ".terraform").mkdir()
    names = [step.name for step in check.build_steps(fix=False)]
    assert ("terraform validate" in names) is initialized


@pytest.mark.parametrize("failing", [False, True])
def test_main_runs_selected_steps_and_reports_failures(monkeypatch, capsys, tmp_path, failing):
    monkeypatch.setattr(check, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["check.py", "--fix", "--skip", "terraform"])
    calls = []

    def run_step(step):
        calls.append(step)
        return not (failing and step.name == "ruff check")

    monkeypatch.setattr(check, "run", run_step)
    assert check.main() == int(failing)
    assert [step.name for step in calls] == ["ruff check", "ruff format"]
    assert "--fix" in calls[0].cmd
    output = capsys.readouterr().out
    if failing:
        assert "Niepowodzenia: ruff check" in output
    else:
        assert "Wszystko OK." in output


def test_help_exits_zero():
    result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "--fix" in result.stdout
