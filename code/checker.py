"""Deterministic validation of the LLM plan against hard constraints."""
import copy

REQUIRED_KEYS = ["allocations_json", "unallocated_budget_usd", "decision_metrics_json",
                 "creative_recommendations_json", "comparisons_json",
                 "evidence_refs_json", "rationale"]
LIST_KEYS = ["allocations_json", "decision_metrics_json", "creative_recommendations_json",
             "comparisons_json", "evidence_refs_json"]


def _caps(pack):
    """Scope caps + current ad-limit cap per (ad, scope).

    Limit rows supersede each other over time: an earlier provisional limit
    is replaced by the current signed clearance, and a next-window limit
    effective after the cutoff does not apply yet. The governing cap is
    therefore the visible limit with the latest effective_on <= as_of
    (ties broken by reported_on), not the minimum of all visible limits.
    """
    scope_cap = {s["scope_id"]: s for s in pack["scopes"]}
    as_of = pack["case"]["as_of"]
    best = {}
    for l in pack["ad_limits"]:
        if not l["visible_at_cutoff"] or l["max_spend_usd"] is None:
            continue
        effective = l.get("effective_on") or ""
        if effective > as_of:
            continue
        key = (l["ad_id"], l["scope_id"])
        rank = (effective, l.get("reported_on") or "")
        if key not in best or rank > best[key][0]:
            best[key] = (rank, l["max_spend_usd"])
    ad_cap = {key: cap for key, (_, cap) in best.items()}
    return scope_cap, ad_cap



def normalize(plan):
    """Map common alias shapes onto the required schema before validation."""
    if not isinstance(plan, dict):
        return plan
    for key in ("allocations_json", "decision_metrics_json", "creative_recommendations_json"):
        for entry in plan.get(key) or []:
            if not isinstance(entry, dict):
                continue
            if "ad_variant_id" not in entry and "ad_id" in entry:
                entry["ad_variant_id"] = entry.pop("ad_id")
            if "scope" not in entry and "scope_id" in entry:
                entry["scope"] = {"scope_id": entry.pop("scope_id")}
            if isinstance(entry.get("scope"), str):
                entry["scope"] = {"scope_id": entry["scope"]}
    return plan

def validate(plan, pack):
    """Return list of violation strings (empty = valid)."""
    problems = []
    if not isinstance(plan, dict):
        return ["output is not a JSON object"]
    for k in REQUIRED_KEYS:
        if k not in plan:
            problems.append(f"missing key {k}")
    for k in LIST_KEYS:
        if k in plan and not isinstance(plan[k], list):
            problems.append(f"{k} must be an array")
    if problems:
        return problems

    budget = float(pack["case"]["budget_usd"])
    scope_cap, ad_cap = _caps(pack)
    known_ads = {a["ad_id"] for a in pack["ads"]}
    total = 0.0
    seen = set()
    for alloc in plan["allocations_json"]:
        if not isinstance(alloc, dict):
            problems.append("allocation entry is not an object")
            continue
        ad = alloc.get("ad_variant_id")
        scope_id = (alloc.get("scope") or {}).get("scope_id")
        amount = alloc.get("allocation_usd")
        if ad not in known_ads:
            problems.append(f"allocation uses unknown ad {ad}")
        if scope_id not in scope_cap:
            problems.append(f"allocation uses scope {scope_id} which is not a case scope")
            continue
        scope = scope_cap[scope_id]
        if not scope["eligible"]:
            problems.append(f"allocation to ineligible scope {scope_id}")
        if not isinstance(amount, (int, float)) or amount <= 0:
            problems.append(f"allocation amount for {ad}/{scope_id} must be positive")
            continue
        if (ad, scope_id) in seen:
            problems.append(f"duplicate allocation for {ad}/{scope_id}")
        seen.add((ad, scope_id))
        cap = scope["max_spend_usd"]
        if cap is not None and amount > cap + 0.01:
            problems.append(f"allocation {amount} to {ad}/{scope_id} exceeds scope max {cap}")
        acap = ad_cap.get((ad, scope_id))
        if acap is not None and amount > acap + 0.01:
            problems.append(f"allocation {amount} to {ad}/{scope_id} exceeds ad limit cap {acap}")
        total += amount
    if total > budget + 0.01:
        problems.append(f"allocations total {round(total,2)} exceeds budget {budget}")
    return problems


def fix_deterministically(plan, pack):
    """Clamp/drop offending allocations; recompute unallocated. Returns (plan, notes)."""
    plan = copy.deepcopy(plan)
    notes = []
    for k in LIST_KEYS:
        if not isinstance(plan.get(k), list):
            plan[k] = []
            notes.append(f"{k} reset to []")
    if not isinstance(plan.get("rationale"), str) or not plan["rationale"].strip():
        plan["rationale"] = "Plan based on the visible evidence at the cutoff."
        notes.append("rationale filled")

    budget = float(pack["case"]["budget_usd"])
    scope_cap, ad_cap = _caps(pack)
    known_ads = {a["ad_id"] for a in pack["ads"]}
    kept, seen, total = [], set(), 0.0
    for alloc in plan["allocations_json"]:
        if not isinstance(alloc, dict):
            notes.append("dropped non-object allocation")
            continue
        ad = alloc.get("ad_variant_id")
        scope_id = (alloc.get("scope") or {}).get("scope_id")
        amount = alloc.get("allocation_usd")
        if ad not in known_ads or scope_id not in scope_cap or not scope_cap[scope_id]["eligible"]:
            notes.append(f"dropped allocation {ad}/{scope_id} (unknown or ineligible)")
            continue
        if not isinstance(amount, (int, float)) or amount <= 0 or (ad, scope_id) in seen:
            notes.append(f"dropped allocation {ad}/{scope_id} (bad amount or duplicate)")
            continue
        cap = scope_cap[scope_id]["max_spend_usd"]
        acap = ad_cap.get((ad, scope_id))
        for c in (cap, acap):
            if c is not None and amount > c:
                notes.append(f"clamped {ad}/{scope_id} from {amount} to cap {c}")
                amount = c
        if amount <= 0:
            notes.append(f"dropped allocation {ad}/{scope_id} (cap is zero)")
            continue
        if total + amount > budget:
            amount = round(budget - total, 2)
            notes.append(f"clamped {ad}/{scope_id} to remaining budget {amount}")
            if amount <= 0:
                continue
        seen.add((ad, scope_id))
        total += amount
        kept.append({"ad_variant_id": ad, "scope": {"scope_id": scope_id},
                     "allocation_usd": round(amount, 2)})
    plan["allocations_json"] = kept
    plan["unallocated_budget_usd"] = round(budget - total, 2)
    return plan, notes
