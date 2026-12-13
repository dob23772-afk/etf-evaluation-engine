"""Evidence-first ETF research. No brokerage or personal account integrations."""
import argparse
import csv
import json
import math
import statistics
from datetime import date
from pathlib import Path

WEIGHTS = {
    "selection_quality": 8, "profitability": 6, "financial_resilience": 6,
    "pe": 12, "historical_valuation": 8, "volatility": 5, "sharpe": 5,
    "drawdown": 5, "breadth": 4, "top10": 4, "overlap": 2,
    "historical_earnings_growth": 5, "projected_earnings_growth": 5,
    "tax_1": 5, "tax_2": 5, "expense": 3, "tracking_difference": 2,
    "payout_coverage": 2, "dividend_growth": 3, "macro_exposure": 5,
}
# The legacy checklist is labelled 20 criteria but contains 19 weighted rows.
assert sum(WEIGHTS.values()) == 100

def score(rows, hurdle=80, as_of=None, max_age_days=365):
    """Accept reviewer-awarded points; do not infer a score from missing evidence."""
    as_of = as_of or date.today()
    if not 0 <= hurdle <= 100 or max_age_days < 0:
        raise ValueError("Invalid hurdle or evidence age")
    earned = assessed = verified_points = verified_weight = 0
    seen, pending = set(), {}
    for row in rows:
        key = row["criterion"]
        if key not in WEIGHTS or key in seen:
            raise ValueError(f"Unknown or duplicate criterion: {key}")
        seen.add(key)
        max_points = WEIGHTS[key]
        state = row.get("state", "missing")
        if state not in {"missing", "provisional", "verified", "approved_policy"}:
            raise ValueError("Invalid evidence state")
        if state == "approved_policy" and key not in {"tax_1", "tax_2"}:
            raise ValueError("Policy approval only applies to tax assumptions")
        points = row.get("points")
        if state == "missing":
            if points not in (None, ""):
                raise ValueError("Missing evidence cannot award points")
            pending[key] = "missing"
            continue
        if isinstance(points, bool) or not isinstance(points, (int, float)) or not math.isfinite(points) or not 0 <= points <= max_points:
            raise ValueError(f"Points out of bounds: {key}")
        source, observed = row.get("source"), row.get("as_of")
        if not isinstance(source, str) or not source.strip() or not observed:
            raise ValueError(f"Source and date required: {key}")
        age = (as_of - date.fromisoformat(observed)).days
        if age < 0:
            raise ValueError("Future evidence date")
        if age > max_age_days:
            pending[key] = "stale"
            continue
        earned += points
        assessed += max_points
        if state in {"verified", "approved_policy"}:
            verified_points += points
            verified_weight += max_points
        else:
            pending[key] = "review required"
    for key in WEIGHTS.keys() - seen:
        pending[key] = "missing"
    final = verified_points if verified_weight == 100 else None
    return {"earned_points": earned, "assessed_weight": assessed,
            "verified_weight": verified_weight, "verified_points": verified_points,
            "provisional_ceiling": earned + 100 - assessed,
            "verified_ceiling": verified_points + 100 - verified_weight,
            "final_score": final,
            "status": "INCOMPLETE" if final is None else ("QUALIFIES" if final >= hurdle else "BELOW_HURDLE"),
            "pending": dict(sorted(pending.items())), "trade_authorized": False}

def holdings(path):
    """Require normalized full holdings CSV: security_id,weight (fraction)."""
    result = {}
    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            key = row["security_id"].strip()
            w = float(row["weight"])
            if not key or key in result or not math.isfinite(w) or not 0 <= w <= 1:
                raise ValueError("Invalid or duplicate security/weight")
            result[key] = w
    if not math.isclose(sum(result.values()), 1, abs_tol=0.005):
        raise ValueError("Full holdings weights must total 100% within 0.5 percentage points")
    return result

def overlap(a, b):
    return sum(min(w, b.get(k, 0)) for k, w in a.items())

def performance(path, risk_free=0.0, periods_per_year=252):
    """Calculate periodic risk and cumulative returns from total-return NAV series."""
    if periods_per_year <= 0 or not math.isfinite(risk_free) or risk_free <= -1:
        raise ValueError("Invalid assumptions")
    with open(path, newline="", encoding="utf-8") as file:
        rows = [(date.fromisoformat(r["date"]), float(r["total_return_nav"])) for r in csv.DictReader(file)]
    if len(rows) < 3 or any(not math.isfinite(v) or v <= 0 for _, v in rows):
        raise ValueError("At least three positive NAV observations required")
    if any(a[0] >= b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("Dates must be strictly increasing")
    values = [v for _, v in rows]
    returns = [b/a-1 for a,b in zip(values, values[1:])]
    vol = statistics.stdev(returns)
    period_rf = (1+risk_free)**(1/periods_per_year)-1
    peak, dd = values[0], 0
    for value in values:
        peak = max(peak, value)
        dd = min(dd, value/peak-1)
    return {"observations":len(values), "start":str(rows[0][0]), "end":str(rows[-1][0]),
            "cumulative_total_return":values[-1]/values[0]-1,
            "annualized_volatility":vol*math.sqrt(periods_per_year),
            "annualized_sharpe":(statistics.mean(returns)-period_rf)/vol*math.sqrt(periods_per_year) if vol else None,
            "max_drawdown":dd, "periods_per_year":periods_per_year}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("score"); s.add_argument("file"); s.add_argument("--as-of", type=date.fromisoformat); s.add_argument("--hurdle", type=float, default=80); s.add_argument("--max-age-days", type=int, default=365)
    o = sub.add_parser("overlap"); o.add_argument("first"); o.add_argument("second")
    p = sub.add_parser("performance"); p.add_argument("file"); p.add_argument("--risk-free",type=float,default=0); p.add_argument("--periods-per-year",type=int,default=252)
    args = parser.parse_args()
    if args.command == "score":
        result = score(json.loads(Path(args.file).read_text()), args.hurdle, args.as_of, args.max_age_days)
    elif args.command == "overlap":
        result = {"weighted_overlap": overlap(holdings(args.first), holdings(args.second))}
    else:
        result = performance(args.file, args.risk_free, args.periods_per_year)
    print(json.dumps(result, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
