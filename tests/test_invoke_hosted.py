from evaluations.invoke_hosted import extract_output_text, response_diagnostic


def test_extract_output_text_returns_all_text_parts() -> None:
    payload = {
        "output": [
            {"content": [{"type": "output_text", "text": "first"}]},
            {"content": [{"type": "other"}, {"type": "output_text", "text": "second"}]},
        ]
    }

    assert extract_output_text(payload) == ["first", "second"]


def test_extract_output_text_rejects_empty_response() -> None:
    assert extract_output_text({"output": []}) == []


def test_response_diagnostic_exposes_only_failure_metadata() -> None:
    diagnostic = response_diagnostic(
        {
            "status": "incomplete",
            "incomplete_details": {"reason": "timeout"},
            "output": [{"type": "function_call", "arguments": "sensitive"}],
        }
    )

    assert diagnostic == {
        "status": "incomplete",
        "error": None,
        "incomplete_details": {"reason": "timeout"},
        "output_types": ["function_call"],
    }
