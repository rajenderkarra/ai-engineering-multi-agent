"""Credential redaction tests."""

from multi_agent.observability.redaction import redact


def test_redacts_known_secrets_recursively() -> None:
    value = {"nested": [{"prompt": "key=gsk_test_secret"}], "API_KEY": "secret-value"}
    safe = redact(value, secrets=("secret-value",))
    assert safe["nested"][0]["prompt"] == "key=[REDACTED]"
    assert safe["API_KEY"] == "[REDACTED]"


def test_redacts_authorization_bearer_and_common_tokens() -> None:
    safe = redact("Authorization: Bearer abc.def.token; token=gsk_123456789012345")
    assert "abc.def.token" not in safe
    assert "gsk_123456789012345" not in safe
    assert "[REDACTED]" in safe


def test_redacts_sensitive_dict_keys_and_bytes() -> None:
    safe = redact(
        {"headers": {"Authorization": "Bearer abc"}, "data": b"api_key=xyz"},
        secrets=(),
    )
    assert safe["headers"]["Authorization"] == "[REDACTED]"
    assert "xyz" not in safe["data"]
