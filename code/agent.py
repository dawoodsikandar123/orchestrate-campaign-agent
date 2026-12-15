"""Agent: evidence pack -> brain plan -> deterministic checker -> repair loop.

The brain is pluggable (see brain.py): by default GroqBrain, key from the
GROQ_API_KEY environment variable. Architecture is identical for any brain.
"""
import json
import os
import threading
import time

import brain as brain_module
import checker
import metrics

USAGE_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "usage_log.jsonl")
_brain = [None]
_usage_lock = threading.Lock()
_call_lock = threading.Lock()
_last_call = [0.0]

SYSTEM_PROMPT = """You are a marketing budget analyst agent. For one client case you receive the request, the campaign brief, and an evidence pack retrieved by tools (scopes, deliveries, outcome reports, secondary reports, ad limits, ads, A/B comparisons, video segment metrics) plus code-computed aggregates per (ad, scope). Produce ONE JSON object with exactly these keys: allocations_json, unallocated_budget_usd, decision_metrics_json, creative_recommendations_json, comparisons_json, evidence_refs_json, rationale.

HARD RULES
1. Cutoff: only evidence with visible_at_cutoff=true may support numbers. Reports not visible at cutoff, or with a null numerator/count, are PENDING: their values are unknown to you. Never invent or assume them. If a pending result would matter, say so and base today's booking on settled evidence; note when it settles (settles_on) versus the decision deadline.
2. Fund only eligible scopes (eligible=1). Ineligible scopes must get $0 even if their numbers look best; explain why when relevant (wrong age band, wrong market, peer scope, etc.). City/region name alone does not make a scope bookable; check audience, age band, device, language.
3. Never exceed: total budget; a scope's max_spend_usd (per allocation); an ad limit cap (ad_limits visible at cutoff) for that ad+scope. A cap of 0 means do not fund that ad there. Read ad limit reasons; they may also restrict capacity (remaining_capacity).
4. Primary metric by objective: cost_per_outcome = minimize spend per qualifying outcome (success_event, stage=outcome). net_value = maximize contribution: use outcome_value_usd / incentive_cost_usd and any signed contribution terms stated in the question; show net per dollar of observed spend when asked. max_confirmed_outcomes = maximize confirmed qualifying outcomes within caps. Only count the qualifying outcome defined in the question/brief; funnel events (clicks, installs, starts) are not outcomes. Check measurement_definition text: a report measuring something else (wrong cohort, duplicates, unfulfilled) must not be pooled blindly.
5. Secondary limit: an ad/scope that fails the secondary limit (operator/limit_pct) must not be funded on that evidence, even if cheapest. If secondary evidence is pending or missing, meets_limit is null and you must be cautious: prefer options with confirmed passes; if you still fund, justify from the question's instructions. Compute rates from numerator/denominator; small denominators are weak evidence, say so when it matters.
6. Spend where evidence supports it: allocation amounts are NEW money, not the historical spend. For each funded ad+scope allocate the FULL amount it can absorb: min(scope max_spend_usd, ad limit cap if any, remaining budget). Fill the best passing option to its cap first, then the next best, until the budget is used or no passing eligible option remains. Do not allocate small test-sized amounts and do not copy the observed delivery spend as the allocation. Only leave money unallocated when caps bind or no eligible option passes the secondary limit on settled evidence. Funding nothing is correct only when every eligible option fails the limit or has no usable evidence. Example: budget $160, best option cap $74, second cap $95 -> allocate $74 and $86, unallocated $0. Allocating the historical spend ($51/$54) instead would be wrong. Leave money unallocated when no eligible passing option can absorb it or evidence is pending/unsupported, and explain what would change the plan. unallocated_budget_usd = budget - sum(allocations). Proposed test costs do NOT reduce unallocated.
7. A/B comparisons: when a completed comparison (visible at cutoff) is relevant, include it in comparisons_json with status "analyzed", recorded comparison_id and arm IDs, varied/held_fixed as lists of short strings, and a finding with each arm's primary and secondary results (spend and qualifying outcomes, or counts behind rates), which arms met the limit, and anything pending. Read assignment_method carefully: if assignment was contaminated (overlap, refill, non-random, opt-in only, pacing to high-intent), the comparison may not support causal credit; say so. Credit a specific element only when the comparison isolates it; if variants differ in several ways, compare full ads. For language comparisons check both copy language and audience language setting. Pool arm deliveries only when evidence supports pooling.
8. Proposed test: include only when the question asks for a test/next step or evidence is genuinely insufficient. status "proposed", comparison_id null, short arm names, varied, held_fixed, decision_rule stating what primary+secondary result would change the plan. If the question gives test prices/fees, add estimated_cost_usd (both arms + fees), available_for_test_usd (budget left after rollout), fits_budget; add fits_deadline only if the question gives a result deadline, accounting for delivery + reporting/settling time.
9. Creative recommendations: only when the question asks about creative, a video/image/copy detail drives the decision, or a test needs an edit. Cite exact timestamp range (from video_segments, format MM:SS-MM:SS), image detail, or copy line in "reference", with source_id. Peer ads are ideas/benchmarks only when goal, audience and window are comparable; never fund a peer ad. For a new creative request, give a usable brief (scene, headline/copy, CTA) with ad_variant_id null.
10. decision_metrics_json: one entry per ad+scope that affects the decision (funded, rejected for limit failure, pending, or compared). primary {name, value, unit, status}, secondary {name, value, unit, status, operator, limit, meets_limit}. Status: confirmed (settled by cutoff), pending (still expected), unavailable (missing/zero denominator), partial_window, projected. Use null value when unknown, 0 only for measured zero. Round money/rates to 2 decimals.
11. evidence_refs_json: cite the records behind every key claim: case_id for budget/limit, report_ids, limit_ids, comparison_id, segment_report_id, scope/delivery/ad ids where apt. Each entry {source_id, detail} with the concrete number/claim it supports. Be thorough (typically 10-25 refs).
12. rationale: 2-4 short sentences: what is funded and why, what was rejected and why, what is left unallocated/pending and what would change the plan. Answer every explicit sub-question in the request (counts, tolerances, order of booking, dollar impacts) inside rationale, comparisons finding, or evidence details as fits.
13. Use the computed aggregates for arithmetic but verify against raw reports; if aggregates pool deliveries that should not be pooled (different cohorts/definitions), recompute from the raw reports and say so.


EXACT SCHEMA (field names are mandatory, do not rename or invent fields):
allocations_json: [{"ad_variant_id":"ad_12","scope":{"scope_id":"scope_110"},"allocation_usd":55}]
decision_metrics_json: [{"ad_variant_id":"ad_12","scope":{"scope_id":"scope_110"},"primary":{"name":"cost_per_outcome","value":9,"unit":"USD","status":"confirmed"},"secondary":{"name":"seven_day_uninstall_rate","value":4,"unit":"percent","status":"confirmed","operator":"<=","limit":10,"meets_limit":true}}]
  primary.name is the objective metric (e.g. "cost_per_outcome", "net_value_per_dollar", "confirmed_outcomes"); secondary.name is exactly the case secondary_metric; unit "percent" for rates.
creative_recommendations_json: [{"ad_variant_id":"ad_13","element":"video opening","proposed_change":"Open with the phone shot.","reference":"00:03-00:04","reason":"why, tied to evidence","source_id":"video-segment_02"}]
comparisons_json analyzed: [{"status":"analyzed","comparison_id":"ab-test_01","arms":["arm_01","arm_02"],"varied":["video attached versus text only"],"held_fixed":["copy","CTA","offer","audience","placement","spend"],"finding":"..."}]
comparisons_json proposed: [{"status":"proposed","comparison_id":null,"arms":["current opening","order ahead shown first"],"varied":["opening scene"],"held_fixed":["Seattle audience","copy","CTA","offer","placement"],"decision_rule":"Switch if ..."}]
  arms/varied/held_fixed are arrays of STRINGS only. Add estimated_cost_usd, available_for_test_usd, fits_budget, fits_deadline to a proposed comparison only when rule 8 applies.
evidence_refs_json: [{"source_id":"secondary-report_02","detail":"Boston text had 1 uninstall across 25 reviewed installs."}]
unallocated_budget_usd: number. rationale: string.

Output ONLY the JSON object. No markdown, no commentary."""


def _get_brain():
    if _brain[0] is None:
        _brain[0] = brain_module.GroqBrain()
    return _brain[0]


def call_llm(messages, case_id, purpose, brain=None):
    brain = brain or _get_brain()
    est_prompt = int(sum(len(m["content"]) for m in messages) / 4.2)
    max_tokens = max(1200, min(2600, 7500 - est_prompt))
    last_err = None
    for attempt in range(6):
        with _call_lock:
            gap = 45.0 - (time.time() - _last_call[0])
            if gap > 0:
                time.sleep(gap)
            _last_call[0] = time.time()
        try:
            text, usage = brain.complete(messages, max_tokens=max_tokens)
        except brain_module.BrainError as e:
            last_err = e
            print(f"LLM error {case_id} attempt {attempt}: {e}", flush=True)
            if e.status == 429 and "per day" in str(e.body):
                print(f"daily cap hit, rotating to {brain.rotate_model()}", flush=True)
                wait = 5
            elif e.status == 413:
                max_tokens = max(900, max_tokens - 500)
                wait = 45
            elif e.status == 429:
                wait = 30 * (attempt + 1)
            else:
                wait = 5 * (attempt + 1)
            time.sleep(wait)
            continue
        record = {"case_id": case_id, "purpose": purpose, **usage, "ts": time.time()}
        with _usage_lock:
            with open(USAGE_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
        return text, record
    raise RuntimeError(f"LLM call failed for {case_id}: {last_err}")


_DROP_KEYS = {"impressions", "clicks", "interactions", "video_starts",
              "peer_ads_for_ideas_only"}


def _compact(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if v is None or k in _DROP_KEYS:
                continue
            if k == "visible_at_cutoff" and v is True:
                continue
            out[k] = _compact(v)
        return out
    if isinstance(obj, list):
        return [_compact(x) for x in obj]
    return obj



def _slim(pack):
    """For large cases: keep aggregates + decision-critical raw records only."""
    pack = dict(pack)
    pack["outcome_reports"] = [o for o in pack["outcome_reports"]
                               if not o["visible_at_cutoff"] or o.get("measurement_definition")
                               or o["count"] is None]
    pack["secondary_reports"] = [s for s in pack["secondary_reports"]
                                 if s["metric"] == pack["case"]["secondary_metric"]]
    pack["deliveries"] = [{"delivery_id": d["delivery_id"], "scope_id": d["scope_id"],
                           "ad_id": d["ad_id"], "delivery_date": d["delivery_date"],
                           "spend_usd": d["spend_usd"]} for d in pack["deliveries"]]
    pack["ads"] = [{**a, "ad_copy": (a["ad_copy"] or "")[:220]} for a in pack["ads"]]
    if len(json.dumps(pack)) > 24000:
        segs = sorted(pack["video_segments"], key=lambda s: -(s.get("cta_clicks") or 0))[:16]
        pack["video_segments"] = sorted(segs, key=lambda s: (s["delivery_id"], s["segment"]))
        pack["secondary_reports"] = [s for s in pack["secondary_reports"]
                                     if not s["visible_at_cutoff"] or s.get("numerator_pending")]
        pack["campaign_brief"] = pack["campaign_brief"][:900]
        for a in pack["computed_aggregates_per_ad_scope"]:
            a.pop("delivery_ids", None)
            a.pop("outcome_reports_visible", None)
            a.pop("secondary_reports_visible", None)
    return pack

def _parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text)


def run_case(case, brain=None):
    pack = metrics.build_evidence_pack(case)
    if len(json.dumps(pack)) > 17000:
        pack = _slim(pack)
    user_msg = ("CASE EVIDENCE PACK (JSON; null fields omitted; "
                "visible_at_cutoff omitted means true):\n"
                + json.dumps(_compact(pack), ensure_ascii=False, separators=(",", ":"))
                + "\n\nProduce the plan JSON now.")
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg}]
    trace = {"case_id": case["case_id"], "calls": []}

    raw, usage = call_llm(messages, case["case_id"], "plan", brain=brain)
    trace["calls"].append({"purpose": "plan", "usage": usage, "raw_response": raw})
    try:
        plan = _parse_json(raw)
    except json.JSONDecodeError as e:
        messages += [{"role": "assistant", "content": raw},
                     {"role": "user", "content": f"That was not valid JSON ({e}). Reply with ONLY the corrected JSON object."}]
        raw, usage = call_llm(messages, case["case_id"], "json_repair", brain=brain)
        trace["calls"].append({"purpose": "json_repair", "usage": usage, "raw_response": raw})
        plan = _parse_json(raw)

    plan = checker.normalize(plan)
    problems = checker.validate(plan, pack)
    trace["checker_problems_initial"] = problems
    if problems:
        messages += [{"role": "assistant", "content": json.dumps(plan)},
                     {"role": "user", "content": "Your plan violates hard constraints:\n- "
                      + "\n- ".join(problems)
                      + "\nFix these and reply with ONLY the corrected full JSON object. Keep everything else the same."}]
        raw, usage = call_llm(messages, case["case_id"], "constraint_repair", brain=brain)
        trace["calls"].append({"purpose": "constraint_repair", "usage": usage, "raw_response": raw})
        try:
            plan = _parse_json(raw)
        except json.JSONDecodeError:
            pass
        plan = checker.normalize(plan)
        problems = checker.validate(plan, pack)
        trace["checker_problems_after_repair"] = problems

    plan, notes = checker.fix_deterministically(plan, pack)
    trace["deterministic_fix_notes"] = notes
    trace["final_problems"] = checker.validate(plan, pack)
    trace["prompt_chars"] = len(SYSTEM_PROMPT) + len(user_msg)
    return plan, trace
