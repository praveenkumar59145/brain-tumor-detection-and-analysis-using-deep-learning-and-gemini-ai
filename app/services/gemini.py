import json
import logging
from typing import Any

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)
DISCLAIMER = (
    "Academic prototype only. This AI-assisted output is not a medical diagnosis, "
    "has not been clinically validated, and must not guide treatment decisions."
)
REQUIRED_FIELDS = {
    "tumor_detected",
    "possible_tumor_type",
    "observations",
    "confidence_or_uncertainty",
    "recommendation",
    "disclaimer",
}
ANALYSIS_PROMPT = """You are assisting with an academic research prototype that reviews a brain MRI image.
This is not a diagnostic system. Carefully describe only visible image characteristics; do not infer
clinical facts that are not visible, do not claim certainty, and do not imply this is a CNN model.
If the image is not clearly a brain MRI or is insufficient, state that explicitly and express uncertainty.
Return only a JSON object with exactly these string fields:
tumor_detected (one of "yes", "no", "uncertain"; use "uncertain" unless visual evidence is clear),
possible_tumor_type (use "Undetermined" unless a cautious visual description is possible),
observations, confidence_or_uncertainty, recommendation, disclaimer.
Do not give a treatment plan. Recommend review by a qualified radiologist/clinician. Clearly state
that image-only AI output is not a confirmed diagnosis and requires professional review."""


class GeminiError(RuntimeError):
    pass


class GeminiUnavailable(GeminiError):
    pass


class InvalidGeminiResponse(GeminiError):
    pass


def _validate_response(parsed: Any) -> dict[str, str]:
    if not isinstance(parsed, dict) or set(parsed) != REQUIRED_FIELDS:
        raise InvalidGeminiResponse("The AI service returned an unexpected response format.")
    result = {}
    for field in REQUIRED_FIELDS:
        value = parsed.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > 5000:
            raise InvalidGeminiResponse("The AI service returned incomplete analysis fields.")
        result[field] = value.strip()
    tumor_status = result["tumor_detected"].lower()
    if tumor_status not in {"yes", "no", "uncertain"}:
        raise InvalidGeminiResponse("The AI service returned an invalid uncertainty status.")
    result["tumor_detected"] = tumor_status
    result["disclaimer"] = DISCLAIMER
    return result


def analyze_mri(image_bytes: bytes, mime_type: str, api_key: str, model_name: str) -> dict[str, str]:
    if not api_key:
        raise GeminiUnavailable("Gemini is not configured. Set GEMINI_API_KEY in your environment.")
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=[
                ANALYSIS_PROMPT,
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            ],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        text = response.text
        if not text:
            raise InvalidGeminiResponse("The AI service returned an empty analysis.")
        return _validate_response(json.loads(text))
    except InvalidGeminiResponse:
        raise
    except json.JSONDecodeError as error:
        raise InvalidGeminiResponse("The AI service returned invalid structured data.") from error
    except Exception as error:
        logger.exception("Gemini analysis request failed")
        raise GeminiUnavailable(
            "The AI analysis service is unavailable or rejected the request. Please try again later."
        ) from error
