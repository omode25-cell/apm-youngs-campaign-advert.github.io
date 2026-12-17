"""Five-minute Meta Page feed synchronizer; scans only the connected Page's own posts."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
import psycopg
API_VERSION=os.getenv("META_GRAPH_API_VERSION","v27.0")
PAGE_ID=os.getenv("META_PAGE_ID","").strip()
TOKEN=os.getenv("META_PAGE_ACCESS_TOKEN","").strip()
DATABASE_URL=os.getenv("DATABASE_URL","").strip()
TAGS=("#OyoYouthforContinuity","#OyoYouthAppreciationWalk")
PAGE_LIMIT=max(10,min(int(os.getenv("META_POST_LIMIT","100")),100))
def graph_get(path,params):
    query=dict(params); query["access_token"]=TOKEN
    url=f"https://graph.facebook.com/{API_VERSION}/{path.lstrip('/')}?{urllib.parse.urlencode(query)}"
    request=urllib.request.Request(url,headers={"User-Agent":"OyoYouthSocialMonitor/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request,timeout=25) as response: payload=json.loads(response.read().decode("utf-8"))
            if "error" in payload: raise RuntimeError("Meta Graph API rejected request: "+str(payload["error"].get("message","unknown error")))
            return payload
        except urllib.error.HTTPError as exc:
            body=exc.read().decode("utf-8",errors="replace")
            if exc.code in (429,500,502,503,504) and attempt<2: time.sleep(2**attempt); continue
            raise RuntimeError(f"Meta Graph API HTTP {exc.code}: {body[:400]}") from exc
        except urllib.error.URLError:
            if attempt>=2: raise
            time.sleep(2**attempt)
def total(post,key): return int((post.get(key) or {}).get("summary",{}).get("total_count",0) or 0)
def main():
    if not (PAGE_ID and TOKEN and DATABASE_URL):
        raise SystemExit("META_PAGE_ID, META_PAGE_ACCESS_TOKEN and DATABASE_URL must be configured as encrypted service secrets.")
    fields="id,message,created_time,permalink_url,shares,reactions.limit(0).summary(true),comments.limit(0).summary(true)"
    posts=graph_get(f"{PAGE_ID}/posts",{"fields":fields,"limit":PAGE_LIMIT}).get("data",[])
    snap={"schema_version":1,"source":"meta_graph_api","page_id":PAGE_ID,
          "checked_at":datetime.now(timezone.utc).isoformat(),"data_as_of":None,
          "hashtags":{},"page":{"posts_scanned":len(posts)},
          "notes":["Counts cover posts published by the connected Facebook Page only.",
                   "This does not count every public Facebook post using either hashtag.",
                   "Meta Page Insights may refresh less frequently than this five-minute polling schedule."]}
    for tag in TAGS: snap["hashtags"][tag]={"matched_posts":0,"reactions":0,"comments":0,"shares":0,"posts":[]}
    newest=None
    for post in posts:
        msg=(post.get("message") or "").casefold(); created=post.get("created_time")
        if created and (newest is None or created>newest): newest=created
        for tag in TAGS:
            if tag.casefold() not in msg: continue
            bucket=snap["hashtags"][tag]; bucket["matched_posts"]+=1
            bucket["reactions"]+=total(post,"reactions"); bucket["comments"]+=total(post,"comments")
            bucket["shares"]+=int((post.get("shares") or {}).get("count",0) or 0)
            bucket["posts"].append({"id":post.get("id"),"created_time":created,"permalink_url":post.get("permalink_url"),
                "reactions":total(post,"reactions"),"comments":total(post,"comments"),
                "shares":int((post.get("shares") or {}).get("count",0) or 0)})
    snap["data_as_of"]=newest
    as_of=datetime.fromisoformat(newest.replace("Z","+00:00")) if newest else None
    with psycopg.connect(DATABASE_URL,connect_timeout=10) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS meta_social_snapshots (
            id BIGSERIAL PRIMARY KEY,payload JSONB NOT NULL,
            checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),data_as_of TIMESTAMPTZ)""")
        conn.execute("INSERT INTO meta_social_snapshots(payload,data_as_of) VALUES (%s::jsonb,%s)",(json.dumps(snap),as_of))
        conn.execute("""DELETE FROM meta_social_snapshots WHERE id NOT IN
            (SELECT id FROM meta_social_snapshots ORDER BY checked_at DESC LIMIT 500)""")
    print(json.dumps({"status":"success","checked_at":snap["checked_at"],"posts_scanned":len(posts),
        "hashtag_counts":{tag:item["matched_posts"] for tag,item in snap["hashtags"].items()}}))
if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(f"Meta sync failed: {type(exc).__name__}: {exc}",file=sys.stderr); raise
