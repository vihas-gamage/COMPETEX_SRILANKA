from app.models.competitions import Competition
from app.schemas.competitions import EligibilityCheckIn, EligibilityCheckOut


def evaluate_eligibility(comp: Competition, data: EligibilityCheckIn) -> EligibilityCheckOut:
    reasons: list[str] = []
    warnings: list[str] = []
    eligible = True
    uncertain = False

    allowed_levels = set(comp.education_levels or [])
    if allowed_levels and "open" not in allowed_levels:
        if not data.education_level:
            uncertain = True
            warnings.append(
                f"Education level required to verify match (accepts: {', '.join(sorted(allowed_levels))})."
            )
        elif data.education_level in allowed_levels:
            reasons.append(f"Your education level ({data.education_level}) matches this competition.")
        else:
            eligible = False
            reasons.append(
                f"This competition is restricted to {', '.join(sorted(allowed_levels))}, not {data.education_level}."
            )
    else:
        reasons.append("Open across education levels.")

    allowed_streams = set(comp.al_streams or [])
    if allowed_streams and data.education_level == "al":
        if not data.al_stream:
            uncertain = True
            warnings.append(f"Requires A/L stream: {', '.join(sorted(allowed_streams))}.")
        elif data.al_stream.lower() in {s.lower() for s in allowed_streams}:
            reasons.append(f"Your A/L stream ({data.al_stream}) is eligible.")
        else:
            eligible = False
            reasons.append(f"Restricted to A/L {', '.join(sorted(allowed_streams))} stream(s).")

    if comp.min_age is not None or comp.max_age is not None:
        if data.age is None:
            uncertain = True
            age_range = f"{comp.min_age or 0}–{comp.max_age or 'any'}"
            warnings.append(f"Age restriction applies ({age_range} years). Provide age to confirm.")
        else:
            if comp.min_age is not None and data.age < comp.min_age:
                eligible = False
                reasons.append(f"Minimum age is {comp.min_age} (you entered {data.age}).")
            elif comp.max_age is not None and data.age > comp.max_age:
                eligible = False
                reasons.append(f"Maximum age is {comp.max_age} (you entered {data.age}).")
            else:
                reasons.append(f"Your age ({data.age}) is within the eligible range.")

    if data.team_size is not None and (comp.team_min is not None or comp.team_max is not None):
        if comp.team_min and data.team_size < comp.team_min:
            eligible = False
            reasons.append(f"Minimum team size is {comp.team_min}.")
        elif comp.team_max and data.team_size > comp.team_max:
            eligible = False
            reasons.append(f"Maximum team size is {comp.team_max}.")
        else:
            reasons.append(f"Team size of {data.team_size} fits the competition rules.")

    if comp.nationality_restriction and not data.is_sri_lankan_resident:
        eligible = False
        reasons.append(f"Restriction: {comp.nationality_restriction}.")

    if not eligible:
        status = "not_eligible"
    elif uncertain:
        status = "likely_eligible"
    else:
        status = "eligible"

    return EligibilityCheckOut(eligible=eligible, status=status, reasons=reasons, warnings=warnings)
