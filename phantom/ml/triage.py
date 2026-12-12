"""Analyst action for a false-positive score.

AI SOC products in 2026 get this wrong when they auto-close alerts. Phantom
does not. A high false-positive probability can recommend suppression only
when the alert is not critical and not on a known-exploited list. Critical
and KEV alerts always stay with a person.
"""

from typing import Any, Dict, Optional


def triage_alert(
    false_positive_probability: float,
    severity: str = "medium",
    kev: Optional[bool] = None,
) -> Dict[str, Any]:
    """Return an analyst action for one alert.

    `false_positive_probability` is the model score in 0..1.
    `kev=True` means the related CVE is on CISA's known-exploited list.
    """
    score = max(0.0, min(1.0, float(false_positive_probability)))
    level = (severity or "medium").lower()
    human_required = level in {"critical", "high"} or kev is True

    if human_required:
        action = "investigate"
        reason = "High-impact or known-exploited alerts stay with an analyst, even if the model leans false positive."
    elif score >= 0.9:
        action = "suppress_candidate"
        reason = "Model is confident this is a false positive, and the alert is not high-impact. A person still confirms the suppression."
    elif score <= 0.4:
        action = "investigate"
        reason = "Model does not support a false-positive call."
    else:
        action = "analyst_review"
        reason = "Score is uncertain. Show the SHAP reasons and let an analyst decide."

    return {
        "action": action,
        "false_positive_probability": score,
        "auto_closed": False,
        "kev": kev,
        "reason": reason,
    }
