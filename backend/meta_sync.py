"""Five-minute Facebook Page + Instagram hashtag snapshot synchronizer.

Coverage is intentionally explicit: Facebook scans the connected Page's recent posts;
Instagram uses Meta's authorised hashtag-search endpoints for the connected professional
Instagram account. Neither source represents every public post on either platform.
"""
import json, os, re, sys, time
from datetime import datetime, timezone
import requests
import psycopg

API_VERSION = os.getenv("META_GRAPH_API_VERSION", "v27.0")
PAGE_ID = os.getenv("META_PAGE_ID", "").strip()
IG_USER_ID = os.getenv("META_IG_USER_ID", "").strip()
TOKEN = os.getenv("META_PAGE_ACCESS_TOKEN", "").strip()
# Supabase Postgres connection string; DATABASE_URL is retained as a fallback.
DATABASE_URL = (os.getenv("SUPABASE_DB_URL", "").strip() or os.getenv("DATABASE_URL", "").strip())
TAGS = ("#OyoYouthforContinuity", "#OyoYouthAppreciationWalk")
PAGE_LIMIT = max(10, min(int(os.getenv("META_POST_LIMIT", "100")), 100))
IG_LIMIT = max(10, min(int(os.getenv("META_IG_MEDIA_LIMIT", "50")), 50))
HASHTAG_RE = re.compile(r"(?<![\w#])#([A-Za-z][A-Za-z0-9_]{1,49})")
GRAPH = f"https://graph.facebook.com/{API_VERSION}/"

def graph_get(path, params):
    query = dict(params)
    query["access_token"] = TOKEN
    for attempt in range(3):
        try:
            response = requests.get(GRAPH + path.lstrip("/"), params=query, timeout=(5, 25))
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(2 ** attempt)
                continue
            response.raise_for_status()
            payload = response.json()
            if "error" in payload:
                err = payload["error"]
                raise RuntimeError("Meta Graph API rejected request: " + str(err.get("message", "unknown error")))
            return payload
        except requests.RequestException as exc:
            if attempt >= 2:
                raise RuntimeError(f"Meta Graph API request failed: {type(exc).__name__}") from exc
            time.sleep(2 ** attempt)
    return {}

def count(post, key):
    return int((post.get(key) or {}).get("summary", {}).get("total_count", 0) or 0)

def related_hashtag_counts(posts, platform):
    """Count hashtags co-occurring with either official march hashtag; aggregate only."""
    counts = {}
    seen_ids = set()
    official = {tag.casefold() for tag in TAGS}
    for post in posts:
        post_id = str(post.get("id") or "")
        if post_id and post_id in seen_ids:
            continue
        if post_id:
            seen_ids.add(post_id)
        caption = str(post.get("message") or post.get("caption") or "")
        caption_tags = {"#" + value.casefold() for value in HASHTAG_RE.findall(caption)}
        if not official.intersection(caption_tags):
            continue
        for match in sorted({value.casefold() for value in HASHTAG_RE.findall(caption)}):
            tag = "#" + match
            if tag.casefold() in official:
                continue
            bucket = counts.setdefault(tag, {"matched_posts": 0, "facebook_posts": 0,
                "instagram_posts": 0, "last_seen": None})
            bucket["matched_posts"] += 1
            bucket["facebook_posts" if platform == "facebook" else "instagram_posts"] += 1
            created = post.get("created_time") or post.get("timestamp")
            if created and (bucket["last_seen"] is None or str(created) > str(bucket["last_seen"])):
                bucket["last_seen"] = created
    return counts


def merge_related_hashtags(*sources):
    merged = {}
    for source in sources:
        for tag, values in source.items():
            bucket = merged.setdefault(tag, {"matched_posts": 0, "facebook_posts": 0,
                "instagram_posts": 0, "last_seen": None})
            for key in ("matched_posts", "facebook_posts", "instagram_posts"):
                bucket[key] += int(values.get(key) or 0)
            if values.get("last_seen") and (bucket["last_seen"] is None or str(values["last_seen"]) > str(bucket["last_seen"])):
                bucket["last_seen"] = values["last_seen"]
    return dict(sorted(merged.items(), key=lambda item: (-item[1]["matched_posts"], item[0].casefold()))[:40])


def facebook_snapshot():
    fields = "id,message,created_time,permalink_url,shares,reactions.limit(0).summary(true),comments.limit(0).summary(true)"
    posts = graph_get(f"{PAGE_ID}/posts", {"fields": fields, "limit": PAGE_LIMIT}).get("data", [])
    result = {tag: {"matched_posts": 0, "reactions": 0, "comments": 0, "shares": 0, "posts": []} for tag in TAGS}
    newest = None
    for post in posts:
        message = (post.get("message") or "").casefold()
        created = post.get("created_time")
        if created and (newest is None or created > newest):
            newest = created
        for tag in TAGS:
            if tag.casefold() not in message:
                continue
            bucket = result[tag]
            reactions, comments = count(post, "reactions"), count(post, "comments")
            shares = int((post.get("shares") or {}).get("count", 0) or 0)
            bucket["matched_posts"] += 1
            bucket["reactions"] += reactions
            bucket["comments"] += comments
            bucket["shares"] += shares
            bucket["posts"].append({"id": post.get("id"), "created_time": created,
                "permalink_url": post.get("permalink_url"), "reactions": reactions,
                "comments": comments, "shares": shares})
    return {"status": "connected", "page_posts_scanned": len(posts), "hashtags": result,
            "related_hashtags": related_hashtag_counts(posts, "facebook"), "data_as_of": newest}

def instagram_snapshot():
    if not IG_USER_ID:
        return {"status": "not_configured", "reason": "META_IG_USER_ID is not configured.",
                "hashtags": {tag: {"matched_posts": 0, "likes": 0, "comments": 0, "posts": []} for tag in TAGS}}
    result = {tag: {"matched_posts": 0, "likes": 0, "comments": 0, "posts": []} for tag in TAGS}
    newest = None
    related_media = []
    seen_related_ids = set()
    for tag in TAGS:
        hashtag = tag.lstrip("#")
        found = graph_get("ig_hashtag_search", {"user_id": IG_USER_ID, "q": hashtag}).get("data", [])
        if not found:
            result[tag]["status"] = "no_hashtag_id"
            continue
        hashtag_id = found[0]["id"]
        media = graph_get(f"{hashtag_id}/recent_media", {
            "user_id": IG_USER_ID,
            "fields": "id,caption,media_type,permalink,timestamp,like_count,comments_count",
            "limit": IG_LIMIT
        }).get("data", [])
        for item in media:
            caption_raw = item.get("caption") or ""
            caption = caption_raw.casefold()
            if hashtag.casefold() not in caption:
                continue
            if str(item.get("id") or "") not in seen_related_ids:
                related_media.append({"id": item.get("id"), "caption": caption_raw, "timestamp": item.get("timestamp")})
                seen_related_ids.add(str(item.get("id") or ""))
            timestamp = item.get("timestamp")
            if timestamp and (newest is None or timestamp > newest):
                newest = timestamp
            likes = int(item.get("like_count") or 0)
            comments = int(item.get("comments_count") or 0)
            result[tag]["matched_posts"] += 1
            result[tag]["likes"] += likes
            result[tag]["comments"] += comments
            result[tag]["posts"].append({"id": item.get("id"), "created_time": timestamp,
                "permalink_url": item.get("permalink"), "likes": likes, "comments": comments,
                "media_type": item.get("media_type")})
        result[tag]["status"] = "connected"
    return {"status": "connected", "hashtags": result,
            "related_hashtags": related_hashtag_counts(related_media, "instagram"), "data_as_of": newest}

def calculate_delta(current, previous):
    """Compute new-post and engagement deltas using post IDs from adjacent snapshots."""
    output = {}
    for tag in TAGS:
        now = current.get(tag, {})
        before = previous.get(tag, {})
        old = {str(p.get("id")): p for p in before.get("posts", []) if p.get("id")}
        new_posts = [p for p in now.get("posts", []) if str(p.get("id")) not in old]
        changes = {key: 0 for key in ("reactions", "comments", "shares", "likes")}
        for post in now.get("posts", []):
            prior = old.get(str(post.get("id")), {})
            for key in changes:
                changes[key] += int(post.get(key) or 0) - int(prior.get(key) or 0)
        output[tag] = {"new_posts": len(new_posts), "engagement_changes": changes}
    return output

def main():
    if not (PAGE_ID and TOKEN and DATABASE_URL):
        raise SystemExit("META_PAGE_ID, META_PAGE_ACCESS_TOKEN and DATABASE_URL must be configured as encrypted service secrets.")
    fb = facebook_snapshot()
    try:
        ig = instagram_snapshot()
    except Exception as exc:
        ig = {"status": "unavailable", "reason": f"Instagram sync unavailable: {type(exc).__name__}",
              "hashtags": {tag: {"matched_posts": 0, "likes": 0, "comments": 0, "posts": []} for tag in TAGS}}
    checked = datetime.now(timezone.utc).isoformat()
    snap = {
        "schema_version": 3, "source": "meta_graph_api", "checked_at": checked,
        "related_hashtags": merge_related_hashtags(fb.get("related_hashtags", {}), ig.get("related_hashtags", {})),
        "data_as_of": fb.get("data_as_of"), "facebook": fb, "instagram": ig,
        "hashtags": fb["hashtags"],
        "notes": [
            "Facebook figures cover the connected Page's recent posts only, up to the configured scan limit; they do not count all public Facebook hashtag posts.",
            "Instagram figures cover recent public media returned by Meta hashtag search for the connected professional account; they do not count all Instagram posts.",
            "Related hashtags are discovered only when they co-occur in captions containing either official march hashtag; they are suggestions, not official campaign tags.",
            "The five-minute schedule controls polling frequency. Meta may refresh underlying insights or expose hashtag results less frequently.",
            "Reach and impressions are not inferred from likes, comments, shares or post counts; they are shown only when an eligible Page Insights metric is authorised and returned."
        ]
    }
    with psycopg.connect(DATABASE_URL, connect_timeout=10) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS meta_social_snapshots (
            id BIGSERIAL PRIMARY KEY, payload JSONB NOT NULL,
            checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), data_as_of TIMESTAMPTZ)""")
        prior_row = conn.execute("SELECT payload, checked_at FROM meta_social_snapshots ORDER BY checked_at DESC LIMIT 1").fetchone()
        prior = prior_row[0] if prior_row else {}
        prior_checked_at = prior_row[1] if prior_row else None
        if isinstance(prior, str):
            prior = json.loads(prior)
        prior_fb = prior.get("facebook", {}).get("hashtags", prior.get("hashtags", {}))
        prior_ig = prior.get("instagram", {}).get("hashtags", {})
        prior_related = {str(tag).casefold() for tag in prior.get("related_hashtags", {})}
        snap["related_hashtags_new"] = [tag for tag in snap["related_hashtags"] if tag.casefold() not in prior_related]
        snap["incremental"] = {
            "facebook": calculate_delta(fb["hashtags"], prior_fb),
            "instagram": calculate_delta(ig["hashtags"], prior_ig),
            "baseline_available": bool(prior),
            "interval_seconds": max(1, int((datetime.fromisoformat(checked.replace("Z", "+00:00")) - prior_checked_at).total_seconds())) if prior_checked_at else None
        }
        as_of = datetime.fromisoformat(fb["data_as_of"].replace("Z", "+00:00")) if fb.get("data_as_of") else None
        conn.execute("INSERT INTO meta_social_snapshots(payload,data_as_of) VALUES (%s::jsonb,%s)",
                     (json.dumps(snap), as_of))
        conn.execute("""DELETE FROM meta_social_snapshots WHERE id NOT IN
            (SELECT id FROM meta_social_snapshots ORDER BY checked_at DESC LIMIT 500)""")
    print(json.dumps({"status": "success", "checked_at": checked,
        "facebook_posts_scanned": fb["page_posts_scanned"],
        "instagram_status": ig["status"], "incremental": snap["incremental"]}))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Meta sync failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
