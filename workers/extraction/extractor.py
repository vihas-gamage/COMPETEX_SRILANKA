"""
AI-Powered Competition Extraction Layer with Strict Evidence-Span Validation.
- Provider-agnostic: supports Anthropic Claude when ANTHROPIC_API_KEY is set, and degrades cleanly
  to a high-precision deterministic Sri Lankan trilingual heuristic extractor when no key is set.
- Hard invariant (§2.2 & §8.6): EVERY extracted field MUST carry an exact `evidence_text` span that
  literally occurs in the source text (case-insensitive whitespace-normalized check). Fields without
  valid literal evidence are deterministically DROPPED (set to None).
"""

import hashlib
import json
import re
from datetime import date
from decimal import Decimal
from typing import Any

import httpx
from app.core.config import get_settings
from app.services.status_engine import colombo_date_end_to_utc
from pydantic import BaseModel, Field

COMPETITION_KEYWORDS = (
    "competition",
    "hackathon",
    "olympiad",
    "challenge",
    "contest",
    "datathon",
    "ideathon",
    "capture the flag",
    "ctf",
    "quiz",
    "debate",
    "championship",
    "awards",
    "robotics",
    "pitching",
    "තරඟාවලිය",
    "තරගය",
    "ඔලිම්පියාඩ්",
    "හැකැටෝන්",
    "போட்டி",
    "ஹேக்கத்தான்",
    "ஒலிம்பியாட்",
)

NON_COMPETITION_KEYWORDS = (
    "vacancy",
    "vacancies",
    "procurement",
    "tender",
    "bid invitation",
    "job opening",
    "hiring",
    "calling applications for the post of",
    "graduation list",
    "semester timetable",
)

SL_SIGNAL_KEYWORDS = (
    "sri lanka",
    "sri lankan",
    "colombo",
    "moratuwa",
    "peradeniya",
    "kelaniya",
    "jayewardenepura",
    "ruhuna",
    "jaffna",
    "sabaragamuwa",
    "sliit",
    "nsbm",
    "iit",
    "ucsc",
    "ieee",
    "slasscom",
    "icta",
    "nsf",
    "slic",
    "nysc",
    "ichemc",
    "lkr",
    "rs.",
    "all-island",
    "all island",
    "island-wide",
    "islandwide",
    ".lk",
    "ශ්‍රී ලංකා",
    "කොළඹ",
    "இலங்கை",
    "கொழும்பு",
)

MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


class ExtractedField(BaseModel):
    value: Any = None
    evidence_text: str | None = None
    confidence: float = 0.0


class ExtractionResult(BaseModel):
    is_competition: bool = False
    is_sri_lanka_relevant: bool = False
    provider: str = "heuristic"
    model_name: str = "competex-heuristic-v1"
    content_hash: str = ""
    overall_confidence: float = 0.0
    title: ExtractedField = Field(default_factory=ExtractedField)
    organiser: ExtractedField = Field(default_factory=ExtractedField)
    category_slug: ExtractedField = Field(default_factory=ExtractedField)
    eligibility: ExtractedField = Field(default_factory=ExtractedField)
    education_levels: list[str] = Field(default_factory=list)
    registration_deadline: ExtractedField = Field(default_factory=ExtractedField)
    registration_deadline_precision: str = "unknown"
    competition_date: ExtractedField = Field(default_factory=ExtractedField)
    format: ExtractedField = Field(default_factory=ExtractedField)
    location: ExtractedField = Field(default_factory=ExtractedField)
    prize_amount: ExtractedField = Field(default_factory=ExtractedField)
    prize_currency: str = "LKR"
    prize_summary: ExtractedField = Field(default_factory=ExtractedField)
    registration_url: ExtractedField = Field(default_factory=ExtractedField)
    summary: str = ""
    dropped_fields: list[str] = Field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0


def _ws_norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def validate_evidence_spans(source_text: str, result: ExtractionResult) -> ExtractionResult:
    """
    Deterministic validator (§8.6):
    Every extracted field MUST have an evidence_text that literally appears in source_text.
    If missing or hallucinated, drop the field value to None and record it in dropped_fields.
    """
    norm_source = _ws_norm(source_text)
    field_names = (
        "title",
        "organiser",
        "category_slug",
        "eligibility",
        "registration_deadline",
        "competition_date",
        "format",
        "location",
        "prize_amount",
        "prize_summary",
        "registration_url",
    )
    dropped: list[str] = list(result.dropped_fields)
    valid_confidences: list[float] = []

    for fname in field_names:
        ef: ExtractedField = getattr(result, fname)
        if ef.value is None:
            continue
        ev = (ef.evidence_text or "").strip()
        if not ev or _ws_norm(ev) not in norm_source:
            setattr(result, fname, ExtractedField(value=None, evidence_text=None, confidence=0.0))
            if fname == "registration_deadline":
                result.registration_deadline_precision = "unknown"
            dropped.append(fname)
        else:
            # Extra plausibility checks
            if fname == "prize_amount":
                try:
                    val = Decimal(str(ef.value))
                    if val < 0 or val > Decimal("500000000"):
                        setattr(result, fname, ExtractedField(value=None, evidence_text=None, confidence=0.0))
                        dropped.append(fname)
                        continue
                except Exception:
                    setattr(result, fname, ExtractedField(value=None, evidence_text=None, confidence=0.0))
                    dropped.append(fname)
                    continue
            if fname == "registration_url":
                u = str(ef.value).strip()
                if not (u.startswith("http://") or u.startswith("https://")):
                    setattr(result, fname, ExtractedField(value=None, evidence_text=None, confidence=0.0))
                    dropped.append(fname)
                    continue
            valid_confidences.append(ef.confidence)

    result.dropped_fields = sorted(set(dropped))
    if valid_confidences:
        result.overall_confidence = round(sum(valid_confidences) / len(valid_confidences), 3)
    elif not result.is_competition:
        result.overall_confidence = 0.0
    return result


def _parse_date_from_text(snippet: str) -> tuple[str | None, str]:
    # ISO YYYY-MM-DD
    m = re.search(r"\b(202[4-9]|203\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b", snippet)
    if m:
        d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return colombo_date_end_to_utc(d).isoformat(), "day"

    # DD Month YYYY (e.g. 14 December 2026 / 8th March 2026)
    m = re.search(
        r"\b(0?[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?\s+"
        r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
        r",?\s+(202[4-9]|203\d)\b",
        snippet,
        re.IGNORECASE,
    )
    if m:
        d = date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
        return colombo_date_end_to_utc(d).isoformat(), "day"

    # Month DD, YYYY (e.g. January 7, 2027)
    m = re.search(
        r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
        r"\s+(0?[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?,?\s+(202[4-9]|203\d)\b",
        snippet,
        re.IGNORECASE,
    )
    if m:
        d = date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
        return colombo_date_end_to_utc(d).isoformat(), "day"

    return None, "unknown"


def _heuristic_extract(text: str, source_url: str = "") -> ExtractionResult:
    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    low = text.lower()

    has_non_comp = any(k in low for k in NON_COMPETITION_KEYWORDS)
    comp_hits = [k for k in COMPETITION_KEYWORDS if k in low]
    is_comp = bool(comp_hits) and not (has_non_comp and len(comp_hits) <= 1)
    is_sl = any(k in low for k in SL_SIGNAL_KEYWORDS) or ".lk" in source_url.lower()

    res = ExtractionResult(
        is_competition=is_comp,
        is_sri_lanka_relevant=is_sl,
        provider="heuristic",
        model_name="competex-heuristic-v1",
        content_hash=content_hash,
    )
    if not is_comp:
        return res

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    first_line = lines[0] if lines else text[:140].strip()
    title_val = re.sub(r"^(?:title|competition|event)\s*[:\-]\s*", "", first_line, flags=re.IGNORECASE).strip()
    if title_val:
        res.title = ExtractedField(value=title_val[:220], evidence_text=title_val[:220], confidence=0.88)

    # Organiser extraction
    org_patterns = [
        r"(?:organized|organised|hosted|conducted|presented)\s+by\s+([^\n\.;]{3,110})",
        r"(?:organizer|organiser|institution)\s*[:\-]\s*([^\n\.;]{3,110})",
        r"((?:University of [A-Za-z\s]+|IEEE [A-Za-z\s\-]+|SLIIT|NSBM|IIT|IChemC|Institute of [A-Za-z\s]+|Ministry of [A-Za-z\s]+|SLASSCOM|Sri Lanka Inventors Commission|National Science Foundation|National Youth Services Council))",
    ]
    for pat in org_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            raw_org = m.group(1).strip(" ,.-")
            res.organiser = ExtractedField(value=raw_org[:180], evidence_text=m.group(0).strip(), confidence=0.86)
            break

    # Category classification (must point to literal keyword as evidence)
    cat_rules = [
        ("technology", ("hackathon", "ideathon", "fintech", "coding", "robotics", "artificial intelligence", "ai ", "machine learning", "cybersecurity", "ctf", "capture the flag", "game dev", "iot", "programming", "හැකැටෝන්", "ஹேக்கத்தான்")),
        ("academic", ("olympiad", "chemistry", "physics", "biology", "mathematics", "quiz", "debate", "essay", "science research", "ඔලිම්පියාඩ්", "ஒலிம்பியாட்")),
        ("business", ("startup", "business plan", "pitching", "entrepreneur", "invention", "innovation challenge", "case study", "grant")),
        ("creative", ("photography", "short film", "drawing", "design", "poster", "art competition", "videography", "animation", "creative writing")),
        ("sports", ("esports", "valorant", "cricket", "football", "athletics", "badminton", "gaming tournament", "music", "drama")),
    ]
    for cslug, kws in cat_rules:
        matched_kw = next((k for k in kws if k in low), None)
        if matched_kw:
            # Find exact-case substring in original text
            idx = low.find(matched_kw)
            ev = text[idx : idx + len(matched_kw)].strip()
            res.category_slug = ExtractedField(value=cslug, evidence_text=ev, confidence=0.85)
            break

    # Registration deadline extraction
    deadline_patterns = [
        r"(?:registration|application|submission|entries|applications)?\s*(?:deadline|closes?(?:\s+on)?|extended(?:\s+to|\s+until)?|closing\s+date|cutoff)\s*(?:is|:|-|on|by)?\s*([^\n\.]{4,70})",
        r"(?:register|apply|submit)\s+(?:before|by|on or before)\s+([^\n\.]{4,60})",
    ]
    for pat in deadline_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            iso, prec = _parse_date_from_text(m.group(0))
            if iso:
                res.registration_deadline = ExtractedField(
                    value=iso, evidence_text=m.group(0).strip(), confidence=0.9
                )
                res.registration_deadline_precision = prec
                break
        if res.registration_deadline.value:
            break

    # Competition / finale date
    comp_date_pat = r"(?:grand\s+finale|final\s+round|competition\s+date|event\s+date|examination\s+date|preliminary\s+round|held\s+on)\s*(?:is|:|-|on)?\s*([^\n\.]{4,70})"
    m_cd = re.search(comp_date_pat, text, re.IGNORECASE)
    if m_cd:
        iso, _prec = _parse_date_from_text(m_cd.group(0))
        if iso:
            res.competition_date = ExtractedField(value=iso, evidence_text=m_cd.group(0).strip(), confidence=0.85)

    # Eligibility & education levels
    elig_m = re.search(
        r"(?:eligibility|open\s+to|eligible|target(?:ed\s+at)?)\s*[:\-]?\s*([^\n\.]{5,180})",
        text,
        re.IGNORECASE,
    )
    if elig_m:
        res.eligibility = ExtractedField(
            value=elig_m.group(1).strip(), evidence_text=elig_m.group(0).strip(), confidence=0.84
        )
    levels = []
    if any(k in low for k in ("school student", "grade ", "high-school", "high school", "o/l", "a/l", "පාසල්", "பள்ளி")):
        levels.append("school")
    if "a/l" in low or "advanced level" in low:
        levels.append("al")
    if "o/l" in low or "ordinary level" in low:
        levels.append("ol")
    if any(k in low for k in ("undergraduate", "university student", "inter-university", "විශ්වවිද්‍යාල")):
        levels.append("undergraduate")
    if any(k in low for k in ("postgraduate", "phd", "mphil", "dba", "masters")):
        levels.append("postgraduate")
    if "open to all" in low or "open category" in low or "general public" in low:
        levels.append("open")
    res.education_levels = list(dict.fromkeys(levels))

    # Format
    for fmt_val, fmt_pat in (
        ("hybrid", r"\bhybrid\b"),
        ("online", r"\b(?:online|virtual(?:ly)?|kaggle|hackerrank|itch\.io)\b"),
        ("physical", r"\b(?:in-person|in person|physical(?:ly)?|onsite|on-site|at\s+BMICH|at\s+SLIIT|at\s+University)\b"),
    ):
        fm = re.search(fmt_pat, text, re.IGNORECASE)
        if fm:
            res.format = ExtractedField(value=fmt_val, evidence_text=fm.group(0), confidence=0.82)
            break

    # Prize amount (LKR / Rs. / USD)
    prize_m = re.search(r"(?:Rs\.?|LKR|USD|\$)\s*([0-9][0-9,\.]*(?:\s*(?:million|mn|k))?)", text, re.IGNORECASE)
    if prize_m:
        raw_num = prize_m.group(1).lower().replace(",", "").strip()
        mult = Decimal("1")
        if "million" in raw_num or "mn" in raw_num:
            mult = Decimal("1000000")
            raw_num = re.sub(r"(million|mn)", "", raw_num).strip()
        elif raw_num.endswith("k"):
            mult = Decimal("1000")
            raw_num = raw_num[:-1].strip()
        try:
            amount = Decimal(raw_num) * mult
            curr = "USD" if ("usd" in prize_m.group(0).lower() or "$" in prize_m.group(0)) else "LKR"
            res.prize_amount = ExtractedField(value=float(amount), evidence_text=prize_m.group(0).strip(), confidence=0.88)
            res.prize_currency = curr
            res.prize_summary = ExtractedField(value=prize_m.group(0).strip(), evidence_text=prize_m.group(0).strip(), confidence=0.88)
        except Exception:
            pass

    # Registration URL
    url_m = re.search(r"https?://[^\s\)\]>\"']+", text)
    if url_m:
        found_u = url_m.group(0).rstrip(".,;")
        res.registration_url = ExtractedField(value=found_u, evidence_text=found_u, confidence=0.92)

    res.summary = " ".join(lines[:3])[:360]
    return validate_evidence_spans(text, res)


async def extract_competition_from_text(text: str, source_url: str = "") -> ExtractionResult:
    """
    Main extraction entrypoint. Uses Anthropic Claude if ANTHROPIC_API_KEY is configured,
    otherwise falls back seamlessly to the deterministic Sri Lankan extractor.
    Always enforces strict literal evidence-span validation.
    """
    settings = get_settings()
    if settings.ai_provider == "anthropic" and settings.anthropic_api_key:
        try:
            prompt = (
                "Extract structured Sri Lankan competition information as strict JSON with keys: "
                "is_competition (bool), is_sri_lanka_relevant (bool), title, organiser, category_slug "
                "(one of technology|academic|business|creative|sports), eligibility, education_levels (list), "
                "registration_deadline (ISO UTC or null), registration_deadline_precision (exact|day|month|unknown), "
                "competition_date (ISO UTC or null), format (online|physical|hybrid), location, prize_amount (number or null), "
                "prize_currency, prize_summary, registration_url, summary. "
                "CRITICAL: For every object field, return {\"value\": ..., \"evidence_text\": \"EXACT verbatim substring from source\", \"confidence\": 0..1}. "
                "Never guess or invent any field not backed by exact verbatim evidence.\n\nSOURCE TEXT:\n"
                + text[:8000]
            )
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": settings.anthropic_api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": settings.anthropic_model,
                        "max_tokens": 1200,
                        "temperature": 0,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
            if resp.status_code == 200:
                body = resp.json()
                raw_json = body["content"][0]["text"]
                m = re.search(r"\{.*\}", raw_json, re.DOTALL)
                if m:
                    parsed = json.loads(m.group(0))
                    usage = body.get("usage", {})
                    in_tok = int(usage.get("input_tokens", 0))
                    out_tok = int(usage.get("output_tokens", 0))
                    res = ExtractionResult(
                        **parsed,
                        provider="anthropic",
                        model_name=settings.anthropic_model,
                        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                        input_tokens=in_tok,
                        output_tokens=out_tok,
                        estimated_cost_usd=round((in_tok * 3 + out_tok * 15) / 1_000_000, 6),
                    )
                    return validate_evidence_spans(text, res)
        except Exception:
            pass

    return _heuristic_extract(text, source_url=source_url)


def should_auto_publish(result: ExtractionResult, source_reliability: float = 0.5) -> bool:
    """Route policy (§8.8): High confidence + trusted source + title & organiser present -> source_confirmed; else human review."""
    return (
        result.is_competition
        and result.is_sri_lanka_relevant
        and source_reliability >= 0.85
        and result.overall_confidence >= 0.85
        and result.title.value is not None
        and result.organiser.value is not None
        and len(result.dropped_fields) == 0
    )
