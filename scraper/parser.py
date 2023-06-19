"""Parse raw API responses into structured program data."""

import logging

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def _strip_html(html: str) -> str:
    """Remove HTML tags and return clean text."""
    if not html:
        return ""
    return BeautifulSoup(html, "html.parser").get_text(separator=" ").strip()


def _safe_get(data: dict, *keys, default=""):
    """Safely traverse nested dict keys, returning default on any failure."""
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, default)
        elif isinstance(current, list) and isinstance(key, int) and key < len(current):
            current = current[key]
        else:
            return default
    return current if current is not None else default


def parse_program_details(raw: dict, program_id: str) -> dict | None:
    """Extract structured fields from a raw reflector API response.

    Args:
        raw: Raw JSON response from reflector API.
        program_id: The program ID being parsed.

    Returns:
        Flat dict of program fields, or None if data is missing.
    """
    try:
        study = raw["data"]["studies"]["ANY"]["details"]
    except (KeyError, TypeError):
        logger.warning("Unexpected response structure for program %s", program_id)
        return None

    # Basic info
    program = {
        "program_id": program_id,
        "name": _safe_get(study, "title"),
        "uni_key": _safe_get(study, "organisation_id"),
        "university": _safe_get(study, "organisation", "name"),
        "link": _safe_get(study, "link"),
    }

    # About / Summary
    about_html = _safe_get(study, "summary")
    program["about"] = _strip_html(about_html)

    # Start date & language
    program["start_date"] = _safe_get(study, "start_date")
    program["language"] = _safe_get(study, "language")

    # IELTS
    program["ielts_score"] = _safe_get(study, "ielts_score")

    # Credits
    program["credits"] = _safe_get(study, "credit_alternative")

    # Disciplines
    disciplines = _safe_get(study, "disciplines", default=[])
    if isinstance(disciplines, list):
        program["disciplines"] = "\n".join(
            d.get("name", "") for d in disciplines if isinstance(d, dict)
        )
    else:
        program["disciplines"] = ""

    # Full description
    overall_html = _safe_get(study, "overall_text")
    program["description"] = _strip_html(overall_html)

    # Program content
    program_html = _safe_get(study, "programme_text")
    program["program_content"] = _strip_html(program_html)

    # Requirements
    requirements_html = _safe_get(study, "requirements_text")
    program["requirements"] = _strip_html(requirements_html)

    # Living costs
    living = _safe_get(study, "living", default={})
    if isinstance(living, dict):
        program["living_cost_min"] = _safe_get(living, "minimum")
        program["living_cost_max"] = _safe_get(living, "maximum")
        program["living_currency"] = _safe_get(living, "currency")
    else:
        program["living_cost_min"] = ""
        program["living_cost_max"] = ""
        program["living_currency"] = ""

    # Tuition fees
    fees = _safe_get(study, "fees", default=[])
    if isinstance(fees, list) and fees:
        fee = fees[0] if isinstance(fees[0], dict) else {}
        program["tuition_amount"] = _safe_get(fee, "amount")
        program["tuition_currency"] = _safe_get(fee, "currency")
        program["tuition_type"] = _safe_get(fee, "type")
    else:
        program["tuition_amount"] = ""
        program["tuition_currency"] = ""
        program["tuition_type"] = ""

    # Duration
    durations = _safe_get(study, "durations", default=[])
    program["duration_fulltime"] = ""
    program["duration_parttime"] = ""
    if isinstance(durations, list):
        for d in durations:
            if not isinstance(d, dict):
                continue
            mode = _safe_get(d, "mode", default="").lower()
            value = f"{_safe_get(d, 'value')} {_safe_get(d, 'unit')}".strip()
            if "full" in mode:
                program["duration_fulltime"] = value
            elif "part" in mode:
                program["duration_parttime"] = value

    # Application deadline
    program["application_deadline"] = _safe_get(study, "application_deadline")

    return program
