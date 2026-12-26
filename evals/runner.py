import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Allow running from repo root or apps/api
REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
for p in (str(REPO_ROOT), str(API_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.services.status_engine import COLOMBO_TZ  # noqa: E402

from workers.extraction.extractor import extract_competition_from_text  # noqa: E402


def _prf(tp: int, fp: int, fn: int) -> dict[str, float]:
    prec = tp / (tp + fp) if (tp + fp) else 1.0
    rec = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "tp": tp, "fp": fp, "fn": fn}


async def run_evaluation() -> dict:
    golden_path = Path(__file__).resolve().parent / "golden_set.json"
    cases = json.loads(golden_path.read_text(encoding="utf-8"))

    metrics = {
        "is_competition": {"tp": 0, "fp": 0, "fn": 0},
        "is_sri_lanka_relevant": {"tp": 0, "fp": 0, "fn": 0},
        "category_slug": {"tp": 0, "fp": 0, "fn": 0},
        "registration_deadline": {"tp": 0, "fp": 0, "fn": 0},
        "registration_url": {"tp": 0, "fp": 0, "fn": 0},
        "prize_amount": {"tp": 0, "fp": 0, "fn": 0},
    }
    failures: list[dict] = []

    for case in cases:
        res = await extract_competition_from_text(case["text"], source_url=case.get("source_url", ""))
        exp = case["expected"]

        # 1. is_competition
        if exp["is_competition"] and res.is_competition:
            metrics["is_competition"]["tp"] += 1
        elif not exp["is_competition"] and res.is_competition:
            metrics["is_competition"]["fp"] += 1
            failures.append({"id": case["id"], "field": "is_competition", "expected": False, "got": True})
        elif exp["is_competition"] and not res.is_competition:
            metrics["is_competition"]["fn"] += 1
            failures.append({"id": case["id"], "field": "is_competition", "expected": True, "got": False})

        # 2. is_sri_lanka_relevant
        if exp["is_sri_lanka_relevant"] and res.is_sri_lanka_relevant:
            metrics["is_sri_lanka_relevant"]["tp"] += 1
        elif not exp["is_sri_lanka_relevant"] and res.is_sri_lanka_relevant:
            metrics["is_sri_lanka_relevant"]["fp"] += 1
            failures.append({"id": case["id"], "field": "is_sri_lanka_relevant", "expected": False, "got": True})
        elif exp["is_sri_lanka_relevant"] and not res.is_sri_lanka_relevant:
            metrics["is_sri_lanka_relevant"]["fn"] += 1
            failures.append({"id": case["id"], "field": "is_sri_lanka_relevant", "expected": True, "got": False})

        if not (exp["is_competition"] and exp["is_sri_lanka_relevant"]):
            continue

        # 3. category_slug
        exp_cat = exp.get("category_slug")
        got_cat = res.category_slug.value
        if exp_cat == got_cat and exp_cat is not None:
            metrics["category_slug"]["tp"] += 1
        else:
            if got_cat is not None:
                metrics["category_slug"]["fp"] += 1
            if exp_cat is not None:
                metrics["category_slug"]["fn"] += 1
            failures.append({"id": case["id"], "field": "category_slug", "expected": exp_cat, "got": got_cat})

        # 4. registration_deadline (date in Colombo TZ)
        exp_dl = exp.get("deadline_date")
        got_dl = None
        if res.registration_deadline.value:
            dt = datetime.fromisoformat(str(res.registration_deadline.value))
            got_dl = dt.astimezone(COLOMBO_TZ).date().isoformat()
        if exp_dl is None and got_dl is None:
            pass
        elif exp_dl == got_dl:
            metrics["registration_deadline"]["tp"] += 1
        else:
            if got_dl is not None:
                metrics["registration_deadline"]["fp"] += 1
            if exp_dl is not None:
                metrics["registration_deadline"]["fn"] += 1
            failures.append({"id": case["id"], "field": "registration_deadline", "expected": exp_dl, "got": got_dl})

        # 5. registration_url
        exp_u = bool(exp.get("has_url"))
        got_u = res.registration_url.value is not None
        if exp_u and got_u:
            metrics["registration_url"]["tp"] += 1
        elif got_u and not exp_u:
            metrics["registration_url"]["fp"] += 1
        elif exp_u and not got_u:
            metrics["registration_url"]["fn"] += 1
            failures.append({"id": case["id"], "field": "registration_url", "expected": True, "got": False})

        # 6. prize_amount
        if "prize_amount" in exp:
            exp_p = float(exp["prize_amount"])
            got_p = float(res.prize_amount.value) if res.prize_amount.value is not None else None
            if got_p == exp_p:
                metrics["prize_amount"]["tp"] += 1
            else:
                if got_p is not None:
                    metrics["prize_amount"]["fp"] += 1
                metrics["prize_amount"]["fn"] += 1
                failures.append({"id": case["id"], "field": "prize_amount", "expected": exp_p, "got": got_p})

    field_scores = {k: _prf(v["tp"], v["fp"], v["fn"]) for k, v in metrics.items()}
    macro_f1 = round(sum(s["f1"] for s in field_scores.values()) / len(field_scores), 4)

    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(cases),
        "real_cases": sum(1 for c in cases if c["origin"] == "real_research"),
        "synthetic_cases": sum(1 for c in cases if c["origin"] == "synthetic_eval"),
        "macro_f1": macro_f1,
        "fields": field_scores,
        "failure_count": len(failures),
        "failures": failures,
    }
    report_path = Path(__file__).resolve().parent / "latest_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run COMPETEX extraction golden-set evaluation")
    parser.add_argument("--fail-under-f1", type=float, default=0.80)
    args = parser.parse_args()

    report = asyncio.run(run_evaluation())
    print(json.dumps(report, indent=2))
    if report["macro_f1"] < args.fail_under_f1:
        print(f"FAIL: macro_f1={report['macro_f1']} < {args.fail_under_f1}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
