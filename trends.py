"""
Trend monitoring (Google Trends, free/no-auth).

Each seed in config.TREND_SEEDS has its own region (e.g. "US" for nationwide
saree, wedding-wear and garment-care searches, "US-TX" for Texas and Collin County).
"Rising" queries are what's newly growing (post ideas); "top" are the most
searched related terms (keywords and hashtags).

Two entry points:
- collect(run_id): local pipeline — pull trends into the SQLite `trends` table.
- live_trends():  HOSTED — compute trends live server-side with a weekly cache so
  the dashboard is NEVER stale. On every read it serves cached results if younger
  than TREND_REFRESH_SECONDS (1 week); otherwise it recomputes fresh. Cold
  serverless containers recompute on first read, so hosted data is always ≤ a
  week old. If the live fetch is blocked, it falls back to a committed
  data/trends_fallback.json and flags the result as stale, with an "updated_at"
  the UI shows so freshness is always visible.

Standalone:  python -m trends [run_id]   |   python -m trends --fallback
"""

import datetime as dt
import json
import os
import time

import config
import db

FALLBACK_PATH = os.path.join(os.path.dirname(__file__), "data",
                             "trends_fallback.json")

# In-memory weekly cache (per warm container).
_CACHE = {"items": [], "updated_at": None, "ts": 0.0, "source": None}


def _seeds() -> list[dict]:
    """[{term, geo}] from config.TREND_SEEDS, or the older TREND_SEED_TERMS + TREND_GEO."""
    seeds = getattr(config, "TREND_SEEDS", None)
    if seeds:
        return [{"term": x["term"], "geo": x.get("geo") or config.TREND_GEO} for x in seeds]
    return [{"term": t, "geo": config.TREND_GEO} for t in config.TREND_SEED_TERMS]


def _related(pytrends, term, geo, attempts=3):
    """related_queries() with backoff: Google answers bursts with HTTP 429."""
    for i in range(attempts):
        try:
            pytrends.build_payload([term], geo=geo, timeframe=config.TREND_TIMEFRAME)
            return pytrends.related_queries().get(term, {})
        except Exception as e:
            if "429" in str(e) and i < attempts - 1:
                time.sleep(15 * (i + 1))
                continue
            raise


def _compute() -> list[dict]:
    """Fetch rising + top related queries for each seed term in its own region."""
    from pytrends.request import TrendReq

    pytrends = TrendReq(hl="en-US", tz=360)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    rows = []
    for seed in _seeds():
        term, geo = seed["term"], seed["geo"]
        try:
            related = _related(pytrends, term, geo)
        except Exception as e:
            print(f"[trends] failed for '{term}' ({geo}): {str(e)[:100]}")
            continue
        for kind in ("rising", "top"):
            df = related.get(kind)
            if df is None:
                continue
            for rec in df.head(config.TREND_MAX_PER_KIND).to_dict("records"):
                rows.append({
                    "source": "google_trends", "seed_term": term, "kind": kind,
                    "query": str(rec.get("query", ""))[:200],
                    "value": int(rec.get("value", 0) or 0), "geo": geo,
                    "collected_at": now,
                })
        time.sleep(2)
    return rows


def _load_fallback() -> dict:
    try:
        with open(FALLBACK_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"items": [], "updated_at": None}


def save_fallback(path: str = FALLBACK_PATH) -> str:
    """Compute once and commit as the resilient fallback."""
    items = _compute()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    payload = {"items": items,
               "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


def live_trends(force: bool = False) -> dict:
    """Weekly-cached live trends. Returns {items, updated_at, source, stale, age_days}."""
    now = time.time()
    fresh_enough = (_CACHE["items"] and not force and
                    now - _CACHE["ts"] < config.TREND_REFRESH_SECONDS)
    if not fresh_enough:
        items = []
        try:
            items = _compute()
        except Exception as e:
            print(f"[trends] live compute error: {str(e)[:120]}")
        if items:
            _CACHE.update(items=items, ts=now, source="google_trends",
                          updated_at=dt.datetime.now(dt.timezone.utc)
                          .isoformat(timespec="seconds"))
        elif not _CACHE["items"]:
            fb = _load_fallback()
            _CACHE.update(items=fb.get("items", []), ts=now, source="fallback",
                          updated_at=fb.get("updated_at"))

    updated_at = _CACHE["updated_at"]
    age_days, stale = None, True
    if updated_at:
        try:
            dtu = dt.datetime.fromisoformat(updated_at)
            age = dt.datetime.now(dt.timezone.utc) - dtu
            age_days = round(age.total_seconds() / 86400, 1)
            stale = age.total_seconds() > config.TREND_REFRESH_SECONDS
        except ValueError:
            pass
    return {"items": _CACHE["items"], "updated_at": updated_at,
            "source": _CACHE["source"], "stale": stale, "age_days": age_days}


def quick_trends() -> dict:
    """Same shape as live_trends() but never fetches: warm cache, else committed fallback.
    Lets the dashboard paint instantly on a cold serverless start."""
    if _CACHE["items"]:
        src, items, updated = _CACHE["source"], _CACHE["items"], _CACHE["updated_at"]
    else:
        fb = _load_fallback()
        src, items, updated = "fallback", fb.get("items", []), fb.get("updated_at")
    age_days, stale = None, True
    if updated:
        try:
            age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(updated)
            age_days = round(age.total_seconds() / 86400, 1)
            stale = age.total_seconds() > config.TREND_REFRESH_SECONDS
        except ValueError:
            pass
    return {"items": items, "updated_at": updated, "source": src, "stale": stale,
            "age_days": age_days}


def prompt_trends(limit: int = None) -> list[str]:
    """Rising local searches for the post writer, without triggering a live fetch.

    Uses the warm in-memory cache if present, else the committed fallback, so a
    Generate click never waits on Google Trends. Takes the fastest-rising searches
    from each seed topic in turn (config order) so one noisy topic can't crowd out the rest. Rising before top.
    """
    limit = limit or config.TRENDS_IN_PROMPT
    items = _CACHE["items"] or _load_fallback().get("items", [])
    banned = [w.lower() for w in getattr(config, "TREND_EXCLUDE_WORDS", [])]

    def ok(r):
        q = (r.get("query") or "").strip().lower()
        return q and not any(w in q.split() for w in banned)

    queues = []
    for seed in config.TREND_SEED_TERMS:
        mine = [r for r in items if r.get("seed_term") == seed and ok(r)]
        mine.sort(key=lambda r: (r.get("kind") != "rising", -int(r.get("value") or 0)))
        queues.append(mine)
    out, seen = [], set()
    while len(out) < limit and any(queues):
        for q in queues:
            while q:
                r = q.pop(0)
                key = r["query"].strip().lower()
                if key not in seen:
                    seen.add(key)
                    out.append(f"{r['query'].strip()} (related to '{r.get('seed_term')}', {r.get('kind')})")
                    break
            if len(out) >= limit:
                break
    return out


# --- Local pipeline path (writes to SQLite) --------------------------------
def collect_google_trends(run_id: str) -> int:
    try:
        rows = _compute()
    except ImportError:
        print("[1b] pytrends not installed — skipping Google Trends.")
        return 0
    inserted = 0
    with db.get_conn() as conn:
        for r in rows:
            r = {**r, "run_id": run_id}
            cur = conn.execute(
                "INSERT OR IGNORE INTO trends(run_id, collected_at, source, "
                "seed_term, kind, query, value, geo) VALUES "
                "(:run_id,:collected_at,:source,:seed_term,:kind,:query,:value,:geo)",
                r)
            inserted += cur.rowcount
    print(f"[1b] Google Trends: {inserted} trending queries stored")
    return inserted


def collect(run_id: str) -> int:
    db.init_db()
    return collect_google_trends(run_id)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--fallback":
        print("fallback ->", save_fallback())
    else:
        rid = sys.argv[1] if len(sys.argv) > 1 else f"trends-{dt.date.today()}"
        db.init_db()
        with db.get_conn() as conn:
            conn.execute("INSERT OR IGNORE INTO runs(run_id, started_at) VALUES (?,?)",
                         (rid, dt.datetime.now().isoformat(timespec="seconds")))
        collect(rid)
