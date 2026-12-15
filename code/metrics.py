"""Code-computed evidence pack per case.

Cutoff rule: a report with reported_on > as_of is not visible evidence.
Its existence and settle date are shown (so pending status can be judged)
but its values are masked. Same for ad limits and A/B comparisons.
"""
import tools


def _visible(reported_on, as_of):
    return reported_on is not None and reported_on <= as_of


def _r2(x):
    return None if x is None else round(x, 2)


def build_evidence_pack(case):
    case_id = case["case_id"]
    as_of = case["as_of"]
    success_event = case["success_event"]
    secondary_metric = case["secondary_metric"]

    scopes = tools.get_scopes(case_id)
    scope_ids = [s["scope_id"] for s in scopes]
    deliveries = tools.get_deliveries(scope_ids)
    delivery_ids = [d["delivery_id"] for d in deliveries]
    outcomes = tools.get_outcome_reports(delivery_ids)
    secondaries = tools.get_secondary_reports(delivery_ids)
    limits = tools.get_ad_limits(scope_ids)
    ab_rows = tools.get_ab_tests(delivery_ids)
    segments = tools.get_video_segments(delivery_ids)

    # Ads involved in deliveries/limits, plus campaign peers for creative ideas.
    ad_ids = sorted({d["ad_id"] for d in deliveries} | {l["ad_id"] for l in limits})
    ads = {a["ad_id"]: a for a in tools.get_ads(ad_ids)}
    campaign_ads = tools.get_campaign_ads(case["campaign_id"])
    peer_ads = [a for a in campaign_ads if a["ad_source"] == "peer" and a["ad_id"] not in ads]

    delivery_by_id = {d["delivery_id"]: d for d in deliveries}

    # --- masked report views -------------------------------------------------
    outcome_view = []
    for o in outcomes:
        vis = _visible(o["reported_on"], as_of)
        outcome_view.append({
            "report_id": o["report_id"], "delivery_id": o["delivery_id"],
            "event": o["event"], "stage": o["stage"],
            "count": o["count"] if vis else None,
            "reported_on": o["reported_on"], "settles_on": o["settles_on"],
            "visible_at_cutoff": vis,
            "measurement_definition": o["measurement_definition"] if vis else None,
        })

    secondary_view = []
    for s in secondaries:
        vis = _visible(s["reported_on"], as_of)
        rate = None
        if vis and s["numerator"] is not None and s["denominator"]:
            rate = _r2(100.0 * s["numerator"] / s["denominator"])
        secondary_view.append({
            "report_id": s["report_id"], "delivery_id": s["delivery_id"],
            "metric": s["metric"],
            "numerator": s["numerator"] if vis else None,
            "denominator": s["denominator"] if vis else None,
            "rate_pct": rate, "window_days": s["window_days"],
            "reported_on": s["reported_on"], "settles_on": s["settles_on"],
            "visible_at_cutoff": vis,
            "numerator_pending": bool(vis and s["numerator"] is None),
        })

    limit_view = []
    for l in limits:
        vis = _visible(l["reported_on"], as_of)
        limit_view.append({
            "limit_id": l["limit_id"], "scope_id": l["scope_id"], "ad_id": l["ad_id"],
            "max_spend_usd": l["max_spend_usd"] if vis else None,
            "remaining_capacity": l["remaining_capacity"] if vis else None,
            "effective_on": l["effective_on"], "reported_on": l["reported_on"],
            "visible_at_cutoff": vis,
            "reason": l["reason"] if vis else None,
        })

    ab_view = []
    for r in ab_rows:
        vis = _visible(r["reported_on"], as_of)
        ab_view.append({
            "comparison_id": r["comparison_id"], "arm_id": r["arm_id"],
            "delivery_id": r["delivery_id"],
            "delivery_in_case_scopes": r["delivery_id"] in delivery_by_id,
            "assignment_method": r["assignment_method"] if vis else None,
            "changed_element": r["changed_element"] if vis else None,
            "held_fixed": r["held_fixed"] if vis else None,
            "reported_on": r["reported_on"], "visible_at_cutoff": vis,
        })

    segment_view = []
    for s in segments:
        vis = _visible(s["reported_on"], as_of)
        segment_view.append({
            "segment_report_id": s["segment_report_id"], "delivery_id": s["delivery_id"],
            "segment": f"{s['segment_start_ms']/1000:.1f}s-{s['segment_end_ms']/1000:.1f}s",
            "playbacks_at_start": s["playbacks_at_start"] if vis else None,
            "playbacks_at_end": s["playbacks_at_end"] if vis else None,
            "cta_clicks": s["cta_clicks"] if vis else None,
            "reported_on": s["reported_on"], "visible_at_cutoff": vis,
        })

    # --- aggregates per (ad, scope) from visible evidence only ---------------
    agg = {}
    for d in deliveries:
        key = (d["ad_id"], d["scope_id"])
        a = agg.setdefault(key, {
            "ad_id": d["ad_id"], "scope_id": d["scope_id"], "delivery_ids": [],
            "spend_usd": 0.0, "impressions": 0, "clicks": 0,
            "qualifying_outcomes_visible": None, "outcome_reports_visible": [],
            "outcome_pending": False,
            "secondary_numerator": None, "secondary_denominator": None,
            "secondary_reports_visible": [], "secondary_pending": False,
        })
        a["delivery_ids"].append(d["delivery_id"])
        a["spend_usd"] += d["spend_usd"] or 0
        a["impressions"] += d["impressions"] or 0
        a["clicks"] += d["clicks"] or 0

    for o in outcome_view:
        d = delivery_by_id.get(o["delivery_id"])
        if not d:
            continue
        a = agg[(d["ad_id"], d["scope_id"])]
        if o["event"] == success_event and o["stage"] == "outcome":
            if o["visible_at_cutoff"] and o["count"] is not None:
                a["qualifying_outcomes_visible"] = (a["qualifying_outcomes_visible"] or 0) + o["count"]
                a["outcome_reports_visible"].append(o["report_id"])
            elif not o["visible_at_cutoff"] or o["count"] is None:
                a["outcome_pending"] = True

    for s in secondary_view:
        d = delivery_by_id.get(s["delivery_id"])
        if not d or s["metric"] != secondary_metric:
            continue
        a = agg[(d["ad_id"], d["scope_id"])]
        if s["visible_at_cutoff"] and s["numerator"] is not None and s["denominator"]:
            a["secondary_numerator"] = (a["secondary_numerator"] or 0) + s["numerator"]
            a["secondary_denominator"] = (a["secondary_denominator"] or 0) + s["denominator"]
            a["secondary_reports_visible"].append(s["report_id"])
        elif not s["visible_at_cutoff"] or s["numerator_pending"]:
            a["secondary_pending"] = True

    scope_by_id = {s["scope_id"]: s for s in scopes}
    # Current cap per (ad, scope): latest effective_on <= as_of among
    # visible limits (provisional limits are superseded by the current
    # signed clearance; next-window limits do not apply yet).
    limit_cap = {}
    _best = {}
    for l in limit_view:
        if not l["visible_at_cutoff"] or l["max_spend_usd"] is None:
            continue
        effective = l.get("effective_on") or ""
        if effective > as_of:
            continue
        key = (l["ad_id"], l["scope_id"])
        rank = (effective, l.get("reported_on") or "")
        if key not in _best or rank > _best[key][0]:
            _best[key] = (rank, l["max_spend_usd"])
    limit_cap = {key: cap for key, (_, cap) in _best.items()}

    aggregates = []
    for (ad_id, scope_id), a in sorted(agg.items()):
        scope = scope_by_id[scope_id]
        outcomes_n = a["qualifying_outcomes_visible"]
        cpo = _r2(a["spend_usd"] / outcomes_n) if outcomes_n else None
        sec_rate = None
        if a["secondary_numerator"] is not None and a["secondary_denominator"]:
            sec_rate = _r2(100.0 * a["secondary_numerator"] / a["secondary_denominator"])
        a.pop("impressions"); a.pop("clicks")
        aggregates.append({
            **a,
            "spend_usd": _r2(a["spend_usd"]),
            "cost_per_outcome_usd": cpo,
            "secondary_rate_pct": sec_rate,
            "scope_eligible": bool(scope["eligible"]),
            "scope_max_spend_usd": scope["max_spend_usd"],
            "ad_limit_cap_usd": limit_cap.get((ad_id, scope_id)),
            "ad_source": ads.get(ad_id, {}).get("ad_source"),
        })

    def ad_view(a):
        return {"ad_id": a["ad_id"], "ad_source": a["ad_source"], "brand": a["brand"],
                "cta": a["cta"], "media_path": a["media_path"] or None,
                "ad_copy": a["ad_copy"]}

    pack = {
        "case": {k: case[k] for k in
                 ["case_id", "campaign_id", "question", "as_of", "decision_deadline",
                  "budget_usd", "objective", "success_event", "outcome_value_usd",
                  "incentive_cost_usd", "secondary_metric", "secondary_operator",
                  "secondary_limit_pct"]},
        "campaign_brief": tools.get_brief(case["campaign_id"]),
        "scopes": scopes,
        "deliveries": deliveries,
        "ads": [ad_view(ads[i]) for i in sorted(ads)],
        "peer_ads_for_ideas_only": [ad_view(a) for a in peer_ads[:4]],
        "outcome_reports": outcome_view,
        "secondary_reports": secondary_view,
        "ad_limits": limit_view,
        "ab_comparisons": ab_view,
        "video_segments": segment_view,
        "computed_aggregates_per_ad_scope": aggregates,
    }
    return pack
