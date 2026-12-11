"""
Phase 3 — Apply (generate posts).

For each campaign in config.CAMPAIGNS, call Claude (config.GENERATION_MODEL) with the run's
pattern report + the campaign + config.BRAND_BRIEF, and produce a full,
ready-to-post piece per platform: hook, caption, hashtags, suggested format, and
a short-video outline. Stored in the `drafts` table (the `listing_address`
column holds the campaign title — kept for schema compatibility).

Standalone debug:  python -m phases.p3_apply [run_id] [pattern_report_id]
"""

import datetime as dt
import json
import os

from dotenv import load_dotenv

import config
import db
from costs import estimate_cost, log_spend

load_dotenv()


def _campaign_key(c):
    return c["title"]


def _load_pattern_report(run_id, pattern_report_id):
    with db.get_conn() as conn:
        if pattern_report_id:
            row = conn.execute(
                "SELECT id, report_json, summary FROM pattern_reports WHERE id = ?",
                (pattern_report_id,),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT id, report_json, summary FROM pattern_reports "
                "WHERE run_id = ? ORDER BY id DESC LIMIT 1",
                (run_id,),
            ).fetchone()
    return row


def _rules():
    return (
        f"BRAND VOICE AND RULES (follow exactly): {config.BRAND_BRIEF}\n\n"
        f"MARKET: {config.MARKET_LABEL}\n\n"
        "Use ONLY facts present in the campaign object: never invent features, "
        "prices, or statistics. If a detail isn't given, speak generally or omit "
        "it. Include the campaign's call-to-action and URL naturally."
    )


def _local_trends_block():
    """Current rising Google searches (config.TREND_SEEDS regions), as post ideas."""
    import trends
    items = trends.prompt_trends()
    if not items:
        return ""
    return (
        f"WHAT PEOPLE ARE SEARCHING FOR NOW ({config.TREND_GEO_LABEL}, Google Trends, "
        "rising first). Where one fits the campaign naturally, use it "
        "as the angle or hook and its wording as keywords/hashtags. Don't force it, "
        "don't claim facts about it you weren't given. "
        + getattr(config, "TREND_TOPIC_RULE", "") + " Never mention private individuals or "
        "celebrities by name, and never reference accidents, crime, tragedies or "
        "news events. " + getattr(config, "TREND_PLACE_RULE", "") + "\n- " + "\n- ".join(items) + "\n\n"
    )


def _create(client, prompt):
    """One Claude call. Opus thinks before answering, so leave room in max_tokens;
    server-side fallback re-runs a declined request on a fallback model."""
    kwargs = dict(model=config.GENERATION_MODEL, max_tokens=16000,
                  output_config={"effort": "medium"},
                  messages=[{"role": "user", "content": prompt}],
                  betas=["server-side-fallback-2026-07-01"])
    try:
        msg = client.beta.messages.create(fallbacks="default", **kwargs)
    except TypeError:  # older SDK without the typed parameter
        msg = client.beta.messages.create(extra_body={"fallbacks": "default"}, **kwargs)
    if msg.stop_reason == "refusal":
        print("[p3] request declined by the model and its fallback.")
    return msg


def _build_prompt(campaign, patterns_summary, patterns_json):
    platforms = ", ".join(config.TARGET_PLATFORMS)
    return (
        f"You are {config.BRAND_NAME}'s social-media marketer writing "
        "ready-to-post content.\n\n"
        f"{_rules()}\n\n"
        f"{_local_trends_block()}"
        "WHAT'S TRENDING / WHAT TOP POSTS DO (apply, don't copy):\n"
        f"{patterns_summary}\n\nPattern data:\n"
        f"{json.dumps(patterns_json, ensure_ascii=False)}\n\n"
        f"CAMPAIGN TO PROMOTE:\n{json.dumps(campaign, ensure_ascii=False)}\n\n"
        f"For EACH of these platforms [{platforms}], produce: hook, caption, "
        "hashtags (array), suggested_format, video_outline (3-5 short lines).\n"
        "Return ONLY a JSON object mapping each platform to an object with keys: "
        "hook, caption, hashtags, suggested_format, video_outline."
    )


def _build_single_prompt(campaign, platform, summary, patterns_json):
    return (
        f"You are {config.BRAND_NAME}'s social-media marketer writing ONE "
        "ready-to-post piece.\n\n"
        f"{_rules()}\n\n"
        f"{_local_trends_block()}"
        "WHAT'S TRENDING / WHAT TOP POSTS DO (apply, don't copy):\n"
        f"{summary}\n\nPattern data:\n"
        f"{json.dumps(patterns_json, ensure_ascii=False)}\n\n"
        f"CAMPAIGN:\n{json.dumps(campaign, ensure_ascii=False)}\n\n"
        f"Write ONE complete post specifically for {platform.upper()} — the exact "
        f"caption the owner can paste, in {config.BRAND_NAME}'s voice. Return ONLY a JSON object "
        "with keys: hook, caption, hashtags (array), suggested_format, "
        "video_outline (3-5 short lines)."
    )


def _generate_for_campaign(client, campaign, summary, patterns_json):
    prompt = _build_prompt(campaign, summary, patterns_json)
    msg = _create(client, prompt)
    text = "".join(b.text for b in msg.content if b.type == "text")
    return _safe_json_object(text), {
        "input_tokens": msg.usage.input_tokens,
        "output_tokens": msg.usage.output_tokens,
    }


def _safe_json_object(text):
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1:
        try:
            obj = json.loads(text[start:end + 1])
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
    print("[p3] could not parse model JSON.")
    return {}


def _store_drafts(run_id, report_id, campaign, platform_map):
    now = dt.datetime.now().isoformat(timespec="seconds")
    written = 0
    with db.get_conn() as conn:
        for platform, d in platform_map.items():
            if not isinstance(d, dict):
                continue
            conn.execute(
                "INSERT INTO drafts(run_id, created_at, listing_address, platform,"
                " hook, caption, hashtags, suggested_format, video_outline,"
                " pattern_report_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (run_id, now, _campaign_key(campaign), platform,
                 d.get("hook", ""), d.get("caption", ""), _join(d.get("hashtags")),
                 d.get("suggested_format", ""), _join(d.get("video_outline"), sep="\n"),
                 report_id),
            )
            written += 1
    return written


def _join(val, sep=" "):
    if isinstance(val, list):
        return sep.join(str(x) for x in val)
    return str(val or "")


def generate_draft(campaign_title, platform, summary, patterns_json):
    """Pure generation: one Claude call, no DB. Returns (draft_dict, err)."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key.startswith("your-"):
        return None, "ANTHROPIC_API_KEY not set."
    try:
        import anthropic
    except ImportError:
        return None, "anthropic library not installed."

    campaign = next(
        (c for c in config.CAMPAIGNS if c["title"] == campaign_title), None)
    if not campaign:
        return None, f"Unknown campaign: {campaign_title}"

    client = anthropic.Anthropic(api_key=api_key)
    msg = _create(client, _build_single_prompt(campaign, platform,
                                               summary or "", patterns_json or {}))
    text = "".join(b.text for b in msg.content if b.type == "text")
    d = _safe_json_object(text)
    if not d:
        return None, "Could not parse model output. Try again."

    cost = estimate_cost(config.GENERATION_MODEL, msg.usage.input_tokens,
                         msg.usage.output_tokens)
    draft = {
        "listing_address": campaign_title, "platform": platform,
        "hook": d.get("hook", ""), "caption": d.get("caption", ""),
        "hashtags": _join(d.get("hashtags")),
        "suggested_format": d.get("suggested_format", ""),
        "video_outline": _join(d.get("video_outline"), sep="\n"),
        "est_cost": round(cost, 4),
        "_raw": d, "_in": msg.usage.input_tokens, "_out": msg.usage.output_tokens,
        "_cost": cost,
    }
    return draft, None


def generate_one(campaign_title: str, platform: str, pattern_report_id: int = None):
    """Local path: load patterns from SQLite, generate, store + log."""
    db.init_db()
    with db.get_conn() as conn:
        if pattern_report_id:
            report = conn.execute(
                "SELECT id, run_id, report_json, summary FROM pattern_reports "
                "WHERE id = ?", (pattern_report_id,)).fetchone()
        else:
            report = conn.execute(
                "SELECT id, run_id, report_json, summary FROM pattern_reports "
                "ORDER BY id DESC LIMIT 1").fetchone()
    if not report:
        # No studied posts yet: generate from local trends + campaign facts and
        # file the draft under the latest run.
        with db.get_conn() as conn:
            run = conn.execute("SELECT run_id FROM runs ORDER BY started_at DESC LIMIT 1").fetchone()
        if not run:
            return None, "No runs yet. Run the pipeline (python main.py) first."
        report = {"id": None, "run_id": run["run_id"], "report_json": "{}", "summary": ""}

    summary = report["summary"] or ""
    patterns_json = json.loads(report["report_json"]).get("patterns", {})
    draft, err = generate_draft(campaign_title, platform, summary, patterns_json)
    if err:
        return None, err

    campaign = next(c for c in config.CAMPAIGNS if c["title"] == campaign_title)
    _store_drafts(report["run_id"], report["id"], campaign, {platform: draft["_raw"]})
    log_spend(report["run_id"], draft["_in"], draft["_out"], draft["_cost"])
    return draft, None


def apply(run_id: str, pattern_report_id: int = None) -> int:
    db.init_db()
    report = _load_pattern_report(run_id, pattern_report_id) if (
        pattern_report_id is None or pattern_report_id > 0) else None
    if report:
        report_id = report["id"]
        summary = report["summary"] or ""
        patterns_json = json.loads(report["report_json"]).get("patterns", {})
    else:
        # No collected posts to study (e.g. no YouTube key): generate from the
        # local Google Trends signal + campaign facts alone.
        print("[p3] no pattern report; generating from local trends + campaign facts.")
        report_id, summary, patterns_json = None, "", {}

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key.startswith("your-"):
        print("[p3] ANTHROPIC_API_KEY not set — cannot generate. Set it in .env.")
        return 0
    try:
        import anthropic
    except ImportError:
        print("[p3] anthropic lib missing.")
        return 0

    client = anthropic.Anthropic(api_key=api_key)
    total = 0
    for campaign in config.CAMPAIGNS:
        platform_map, usage = _generate_for_campaign(
            client, campaign, summary, patterns_json)
        written = _store_drafts(run_id, report_id, campaign, platform_map)
        total += written
        cost = estimate_cost(config.GENERATION_MODEL, usage["input_tokens"],
                             usage["output_tokens"])
        log_spend(run_id, usage["input_tokens"], usage["output_tokens"], cost)
        print(f"[p3] {campaign['title']}: {written} posts, est ${cost:.4f}")

    print(f"[p3] generated {total} posts across {len(config.CAMPAIGNS)} campaign(s)")
    return total


if __name__ == "__main__":
    import sys
    rid = sys.argv[1] if len(sys.argv) > 1 else f"debug-{dt.date.today()}"
    rpt = int(sys.argv[2]) if len(sys.argv) > 2 else None
    apply(rid, rpt)
