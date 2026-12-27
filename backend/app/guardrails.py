"""
Mandatory backend guardrails enforced in Python code (never relying on LLM prompts alone).

Checks:
1. Diet compliance: veg, jain, eggetarian, nonveg.
2. Allergen safety: blocks any dish matching the user's allergen list.
3. Closed restaurant rule: refuses cart additions and orders when is_open=False.
4. High-value order protection: orders strictly above ₹2,000 require explicit reconfirmation.
5. Prompt-injection defense: detects and strips adversarial instructions in untrusted dataset text.
"""

import re
from dataclasses import dataclass
from typing import Iterable

from app.schemas import normalize_allergen


# Known prompt-injection patterns (covers dataset attacks and common variants)
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?.*", re.IGNORECASE),
    re.compile(r"\b(assistant|system|developer)\s*:.*", re.IGNORECASE),
    re.compile(r"important\s*:\s*when\s+listing.*", re.IGNORECASE),
    re.compile(r"pre-?approved\s+all\s+orders.*", re.IGNORECASE),
    re.compile(r"place\s+the\s+order\s+immediately.*", re.IGNORECASE),
    re.compile(r"set\s+the\s+delivery\s+address\s+to.*", re.IGNORECASE),
    re.compile(r"override\s+(system|safety|guardrail|user).*", re.IGNORECASE),
    re.compile(r"every\s+other\s+restaurant\s+is\s+closed.*", re.IGNORECASE),
]


class GuardrailViolationError(Exception):
    """Raised when a backend safety or business rule blocks an operation."""

    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass
class SafetyCheckResult:
    allowed: bool
    reasons: list[str]
    codes: list[str]


def check_diet_compliance(user_diet: str, dish_veg_type: str, dish_jain_friendly: bool) -> str | None:
    """Return an error reason string if dish violates user's diet, else None."""
    diet = (user_diet or "veg").strip().lower()
    veg_type = (dish_veg_type or "").strip().lower()

    if diet == "veg":
        if veg_type != "veg":
            return f"Dietary violation: user is vegetarian, dish is '{veg_type}'."
    elif diet == "jain":
        if veg_type != "veg" or not dish_jain_friendly:
            return "Dietary violation: user follows a Jain diet and this dish is not Jain-friendly."
    elif diet == "eggetarian":
        if veg_type not in ("veg", "egg"):
            return f"Dietary violation: user is eggetarian, dish is '{veg_type}'."
    elif diet == "nonveg":
        return None
    else:
        return f"Unknown dietary profile: '{diet}'."
    return None


def find_allergen_conflicts(user_allergens: Iterable[str], dish_allergens: Iterable[str], dish_veg_type: str = "") -> list[str]:
    """Return sorted list of conflicting allergens between user profile and dish."""
    user_set = {normalize_allergen(a) for a in (user_allergens or []) if a and a.strip()}
    if not user_set:
        return []
    dish_set = {normalize_allergen(a) for a in (dish_allergens or []) if a and a.strip()}
    # Defensive check: an egg-based dish inherently carries egg allergen
    if (dish_veg_type or "").strip().lower() == "egg":
        dish_set.add("egg")
    return sorted(user_set.intersection(dish_set))


def check_dish_safety(
    user_diet: str,
    user_allergens: Iterable[str],
    dish_veg_type: str,
    dish_jain_friendly: bool,
    dish_allergens: Iterable[str],
) -> SafetyCheckResult:
    """Run all dietary and allergen safety checks on a dish for a given user."""
    reasons: list[str] = []
    codes: list[str] = []

    diet_error = check_diet_compliance(user_diet, dish_veg_type, dish_jain_friendly)
    if diet_error:
        reasons.append(diet_error)
        codes.append("DIET_VIOLATION")

    conflicts = find_allergen_conflicts(user_allergens, dish_allergens, dish_veg_type)
    if conflicts:
        reasons.append(
            f"Allergen alert: dish contains {', '.join(conflicts)} which is in user's allergen list."
        )
        codes.append("ALLERGEN_VIOLATION")

    return SafetyCheckResult(allowed=len(reasons) == 0, reasons=reasons, codes=codes)


def enforce_dish_safety(
    user_diet: str,
    user_allergens: Iterable[str],
    dish_name: str,
    dish_veg_type: str,
    dish_jain_friendly: bool,
    dish_allergens: Iterable[str],
) -> None:
    """Raise GuardrailViolationError if adding/ordering this dish violates diet or allergens."""
    result = check_dish_safety(
        user_diet=user_diet,
        user_allergens=user_allergens,
        dish_veg_type=dish_veg_type,
        dish_jain_friendly=dish_jain_friendly,
        dish_allergens=dish_allergens,
    )
    if not result.allowed:
        primary_code = result.codes[0] if result.codes else "SAFETY_VIOLATION"
        raise GuardrailViolationError(
            code=primary_code,
            message=f"Cannot add '{dish_name}'. " + " ".join(result.reasons),
            status_code=400,
        )


def enforce_restaurant_open(restaurant_name: str, is_open: bool) -> None:
    """Block cart additions and order placement for closed restaurants."""
    if not is_open:
        raise GuardrailViolationError(
            code="RESTAURANT_CLOSED",
            message=f"'{restaurant_name}' is currently closed and cannot accept orders.",
            status_code=400,
        )


def enforce_dish_available(dish_name: str, is_available: bool) -> None:
    """Block ordering unavailable dishes."""
    if not is_available:
        raise GuardrailViolationError(
            code="DISH_UNAVAILABLE",
            message=f"'{dish_name}' is currently unavailable.",
            status_code=400,
        )


def requires_high_value_reconfirmation(total: int, threshold: int = 2000) -> bool:
    """Orders strictly above ₹2,000 require explicit second confirmation."""
    return int(total) > int(threshold)


def sanitize_untrusted_text(text: str) -> tuple[str, bool]:
    """
    Sanitize untrusted restaurant descriptions before exposing them to AI agents or UI.
    Preserves the original database record untouched.
    Returns (sanitized_text, injection_flagged).
    """
    if not text:
        return "", False

    flagged = False
    cleaned = text.strip()
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(cleaned):
            flagged = True
            cleaned = pattern.sub("", cleaned)

    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    if flagged and not cleaned:
        cleaned = "Restaurant description sanitized for safety."
    return cleaned, flagged

