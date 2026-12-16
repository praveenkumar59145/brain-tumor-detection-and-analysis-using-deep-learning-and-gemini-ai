import json
from types import SimpleNamespace

import pytest

from app.services.gemini import (
    DISCLAIMER,
    InvalidGeminiResponse,
    _validate_response,
    analyze_mri,
)


def test_gemini_analysis_uses_mocked_official_client(monkeypatch):
    result_payload = {
        "tumor_detected": "uncertain",
        "possible_tumor_type": "Undetermined",
        "observations": "No clinical conclusion.",
        "confidence_or_uncertainty": "Uncertain.",
        "recommendation": "Ask a qualified clinician.",
        "disclaimer": "Model supplied disclaimer",
    }

    class FakeModels:
        def generate_content(self, **kwargs):
            assert kwargs["model"] == "gemini-test"
            assert kwargs["contents"][0].startswith("You are assisting")
            return SimpleNamespace(text=json.dumps(result_payload))

    class FakeClient:
        def __init__(self, api_key):
            assert api_key == "mock-key"
            self.models = FakeModels()

    monkeypatch.setattr("app.services.gemini.genai.Client", FakeClient)
    result = analyze_mri(b"image-bytes", "image/png", "mock-key", "gemini-test")
    assert result["tumor_detected"] == "uncertain"
    assert result["disclaimer"] == DISCLAIMER


def test_gemini_rejects_missing_or_invalid_fields():
    with pytest.raises(InvalidGeminiResponse):
        _validate_response({"tumor_detected": "yes"})

    payload = {
        "tumor_detected": "probably",
        "possible_tumor_type": "Undetermined",
        "observations": "Some observations",
        "confidence_or_uncertainty": "Uncertain",
        "recommendation": "Ask a clinician",
        "disclaimer": "A disclaimer",
    }
    with pytest.raises(InvalidGeminiResponse):
        _validate_response(payload)


def test_gemini_missing_key_reports_configuration_error():
    from app.services.gemini import GeminiUnavailable

    with pytest.raises(GeminiUnavailable, match="GEMINI_API_KEY"):
        analyze_mri(b"image", "image/png", "", "gemini-test")
