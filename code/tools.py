"""Data tools: read-only access to the hackathon dataset (data files only)."""
import csv
import glob
import os
import sqlite3

# Point this at the hackathon dataset folder. The dataset is not included
# in this repo, so set ORCHESTRATE_DATASET to where you keep it.
DATASET = os.environ.get(
    "ORCHESTRATE_DATASET",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dataset"),
)

_brief_cache = {}


def _query(db, sql, args=()):
    path = os.path.join(DATASET, db)
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, args)]
    finally:
        con.close()


def _in(ids):
    return ",".join("?" * len(ids))


def load_requests(filename):
    with open(os.path.join(DATASET, filename), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_scopes(case_id):
    return _query("case_scopes.sqlite",
                  "SELECT * FROM case_scopes WHERE case_id=? ORDER BY scope_id", (case_id,))


def get_deliveries(scope_ids):
    if not scope_ids:
        return []
    return _query("delivery_report.sqlite",
                  f"SELECT * FROM delivery_report WHERE scope_id IN ({_in(scope_ids)}) ORDER BY delivery_id",
                  scope_ids)


def get_outcome_reports(delivery_ids):
    if not delivery_ids:
        return []
    return _query("outcome_reports.sqlite",
                  f"SELECT * FROM outcome_reports WHERE delivery_id IN ({_in(delivery_ids)}) ORDER BY report_id",
                  delivery_ids)


def get_secondary_reports(delivery_ids):
    if not delivery_ids:
        return []
    return _query("secondary_reports.sqlite",
                  f"SELECT * FROM secondary_reports WHERE delivery_id IN ({_in(delivery_ids)}) ORDER BY report_id",
                  delivery_ids)


def get_ad_limits(scope_ids):
    if not scope_ids:
        return []
    return _query("ad_limits.sqlite",
                  f"SELECT * FROM ad_limits WHERE scope_id IN ({_in(scope_ids)}) ORDER BY limit_id",
                  scope_ids)


def get_ads(ad_ids):
    if not ad_ids:
        return []
    return _query("ads.sqlite",
                  f"SELECT * FROM ads WHERE ad_id IN ({_in(ad_ids)}) ORDER BY ad_id", ad_ids)


def get_campaign_ads(campaign_id):
    return _query("ads.sqlite",
                  "SELECT * FROM ads WHERE campaign_id=? ORDER BY ad_id", (campaign_id,))


def get_ab_tests(delivery_ids):
    """Completed comparisons touching any of these deliveries (all arms)."""
    if not delivery_ids:
        return []
    hits = _query("ab_tests.sqlite",
                  f"SELECT DISTINCT comparison_id FROM ab_tests WHERE delivery_id IN ({_in(delivery_ids)})",
                  delivery_ids)
    comp_ids = [h["comparison_id"] for h in hits]
    if not comp_ids:
        return []
    return _query("ab_tests.sqlite",
                  f"SELECT * FROM ab_tests WHERE comparison_id IN ({_in(comp_ids)}) ORDER BY comparison_id, arm_id",
                  comp_ids)


def get_video_segments(delivery_ids):
    if not delivery_ids:
        return []
    return _query("video_segment_metrics.sqlite",
                  f"SELECT * FROM video_segment_metrics WHERE delivery_id IN ({_in(delivery_ids)}) ORDER BY delivery_id, segment_start_ms",
                  delivery_ids)


def get_brief(campaign_id):
    if campaign_id in _brief_cache:
        return _brief_cache[campaign_id]
    for path in sorted(glob.glob(os.path.join(DATASET, "campaign_briefs", "*.md"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if f"`{campaign_id}`" in text:
            _brief_cache[campaign_id] = text.strip()
            return _brief_cache[campaign_id]
    _brief_cache[campaign_id] = ""
    return ""
