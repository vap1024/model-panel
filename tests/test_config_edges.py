"""Edge cases for environment expansion and secret redaction."""
import pytest

from model_panel.config import collect_secrets, expand_env, redact


def test_expand_env_empty_value_uses_default():
    # An env var that is set but empty counts as missing, so the
    # ${NAME:-default} fallback applies.
    out = expand_env(["run", "${EMPTY:-fallback}"], environ={"EMPTY": ""})
    assert out == ["run", "fallback"]


def test_expand_env_empty_value_without_default_raises():
    with pytest.raises(ValueError, match="missing environment variable"):
        expand_env(["${EMPTY}"], environ={"EMPTY": ""})


def test_expand_env_multiple_placeholders_in_one_item():
    out = expand_env(
        ["${HOST:-local}:${PORT:-8080}"],
        environ={"PORT": "9090"},
    )
    assert out == ["local:9090"]


def test_redact_overlapping_secrets_prefers_longest():
    # The longer secret must be replaced first, otherwise a prefix of it
    # would leak through the shorter replacement.
    text = "token=abcdef and abc"
    assert redact(text, ["abc", "abcdef"]) == "token=*** and ***"


def test_redact_ignores_empty_secrets():
    assert redact("unchanged", ["", ""]) == "unchanged"


def test_collect_secrets_skips_short_values_and_plain_names():
    env = {
        "API_KEY": "abc",  # too short to be a real secret value
        "SERVICE_TOKEN": "long-enough-value",
        "PLAIN_NAME": "not-a-secret-value",
    }
    assert collect_secrets(env) == ["long-enough-value"]
