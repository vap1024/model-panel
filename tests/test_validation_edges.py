"""Regression coverage for strict configuration and untrusted route metadata."""
import json
import os
import subprocess
import sys

import pytest

from model_panel.config import load_config
from model_panel.runner import run_route
from model_panel.config import Route


@pytest.mark.parametrize("route,field", [
    ({"name": 123, "command": ["echo"]}, "name"),
    ({"name": "r", "command": [123]}, "command"),
    ({"name": "r", "command": "echo hi"}, "command"),
    ({"name": "r", "command": ["echo"], "timeout_s": "30"}, "timeout_s"),
    ({"name": "r", "command": ["echo"], "model": 5}, "model"),
    ({"name": "r", "command": ["echo"], "fingerprint": 5}, "fingerprint"),
    ({"name": "r", "command": ["echo"], "kind": 5}, "kind"),
])
def test_malformed_config_fields_raise_value_error(tmp_path, route, field):
    path = tmp_path / "routes.json"
    path.write_text(json.dumps({"routes": [route]}), encoding="utf-8")
    with pytest.raises(ValueError, match=field):
        load_config(path)


@pytest.mark.parametrize("timeout", [float("nan"), True])
def test_invalid_numeric_timeouts_raise_value_error(tmp_path, timeout):
    path = tmp_path / "routes.json"
    path.write_text(json.dumps({"routes": [{"name": "r", "command": ["echo"], "timeout_s": timeout}]}), encoding="utf-8")
    with pytest.raises(ValueError, match="timeout_s"):
        load_config(path)


def test_panel_meta_bad_types_are_unknown_but_answer_survives():
    code = "print('kept answer'); print('PANEL_META {\"tokens_in\": \"lots\", \"tokens_out\": -5, \"finish_reason\": 42}')"
    route = Route("meta", [sys.executable, "-c", code])
    result = run_route(route, "")
    assert result.status == "ok"
    assert result.answer == "kept answer"
    assert (result.tokens_in, result.tokens_out, result.finish_reason) == (None, None, None)


def test_cli_out_oserror_is_reported_without_traceback(tmp_path):
    config = tmp_path / "routes.json"
    config.write_text(json.dumps({"routes": [{"name": "r", "command": [sys.executable, "-c", "print('answer')"]}]}), encoding="utf-8")
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("task", encoding="utf-8")
    env = dict(os.environ, PYTHONPATH="src")
    result = subprocess.run(
        [sys.executable, "-m", "model_panel.cli", "run", "--config", str(config), "--prompt-file", str(prompt), "--out", str(tmp_path / "missing" / "report.md")],
        env=env, capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert "error:" in result.stderr
    assert "Traceback" not in result.stderr
