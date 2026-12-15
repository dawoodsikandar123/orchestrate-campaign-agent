"""Run agent on the 37 sample cases and compare with sample_output.csv."""
import csv
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import agent
import tools

HERE = os.path.dirname(os.path.abspath(__file__))
COLUMNS = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
           "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]


def alloc_map(cell):
    try:
        return {(a["ad_variant_id"], a["scope"]["scope_id"]): float(a["allocation_usd"])
                for a in json.loads(cell)}
    except Exception:
        return {}


def compare(mine, gold):
    m, g = alloc_map(mine["allocations_json"]), alloc_map(gold["allocations_json"])
    same_set = set(m) == set(g)
    amounts_ok = same_set and all(
        abs(m[k] - g[k]) <= max(1.0, 0.2 * g[k]) for k in g)
    return {
        "same_ad_scope_set": same_set,
        "amounts_within_20pct": amounts_ok,
        "mine": {f"{k[0]}/{k[1]}": v for k, v in m.items()},
        "gold": {f"{k[0]}/{k[1]}": v for k, v in g.items()},
        "unallocated_mine": mine["unallocated_budget_usd"],
        "unallocated_gold": float(gold["unallocated_budget_usd"]),
    }


def main():
    cases = tools.load_requests("sample_marketing_requests.csv")
    gold = {r["case_id"]: r for r in tools.load_requests("sample_output.csv")}
    results, traces = {}, {}

    def work(case):
        cache = os.path.join(HERE, "traces", f"plan_{case['case_id']}.json")
        if os.path.exists(cache):
            with open(cache, encoding="utf-8") as f:
                saved = json.load(f)
            return case["case_id"], saved["plan"], saved["trace"]
        plan, trace = agent.run_case(case)
        with open(cache, "w", encoding="utf-8") as f:
            json.dump({"plan": plan, "trace": trace}, f, ensure_ascii=False)
        return case["case_id"], plan, trace

    with ThreadPoolExecutor(max_workers=3) as ex:
        futures = {ex.submit(work, c): c["case_id"] for c in cases}
        for fut in as_completed(futures):
            case_id = futures[fut]
            try:
                cid, plan, trace = fut.result()
                results[cid] = plan
                traces[cid] = trace
                print(f"done {cid}", flush=True)
            except Exception as e:
                print(f"FAILED {case_id}: {e}", flush=True)
                results[case_id] = None
                traces[case_id] = {"case_id": case_id, "error": str(e)}

    rows, report = [], {}
    for case in cases:
        cid = case["case_id"]
        plan = results.get(cid)
        if plan is None:
            plan = {"allocations_json": [], "unallocated_budget_usd": float(case["budget_usd"]),
                    "decision_metrics_json": [], "creative_recommendations_json": [],
                    "comparisons_json": [], "evidence_refs_json": [],
                    "rationale": "Agent run failed for this case."}
        row = {"case_id": cid}
        for k in COLUMNS[1:]:
            v = plan.get(k)
            row[k] = v if isinstance(v, (int, float, str)) and k in (
                "unallocated_budget_usd", "rationale") else json.dumps(v, ensure_ascii=False)
        rows.append(row)
        report[cid] = compare(row, gold[cid])
        with open(os.path.join(HERE, "traces", f"{cid}.json"), "w", encoding="utf-8") as f:
            json.dump(traces[cid], f, ensure_ascii=False, indent=1)

    with open(os.path.join(HERE, "sample_agent_output.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(HERE, "sample_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)

    n = len(report)
    same = sum(1 for r in report.values() if r["same_ad_scope_set"])
    amt = sum(1 for r in report.values() if r["amounts_within_20pct"])
    print(f"\nSample match: same ad/scope set {same}/{n}, amounts within 20% {amt}/{n}")
    for cid, r in report.items():
        if not r["amounts_within_20pct"]:
            print(cid, "mine", r["mine"], "unalloc", r["unallocated_mine"],
                  "| gold", r["gold"], "unalloc", r["unallocated_gold"])


if __name__ == "__main__":
    main()
