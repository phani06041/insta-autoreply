"""Auto-reply to comments on Instagram reels / Facebook posts via Meta Graph API.
Runs once per invocation (GitHub Actions calls it on a schedule).
Env: META_TOKEN (Instagram token from the Meta app's "Generate token" button). Stdlib only."""
import json, os, random, re, sys, urllib.parse, urllib.request

API = "https://graph.instagram.com/v21.0"  # Instagram API with Instagram Login (no FB Page needed)
TOKEN = os.environ["META_TOKEN"]
IG_USER_ID = os.environ.get("IG_USER_ID") or "me"
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() == "true"


def call(path, params=None, method="GET"):
    params = dict(params or {}, access_token=TOKEN)
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}")
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print(f"API error {e.code} on {path}: {e.read().decode()[:300]}")
        return {}


ANSWER_RE = re.compile(r"(?<![a-z0-9])(?:(\d{1,3})\s*[-_.]?\s*([a-z])|([a-z])\s*[-_.]?\s*(\d{1,3}))(?![a-z0-9])")


def puzzle_reply(text, puzzle):
    """Find answer-like tokens (10f, F10, 10 F, f-10) and judge them."""
    answers = []
    for m in ANSWER_RE.finditer(text.lower()):
        answers.append("".join(g for g in m.groups() if g))
        if m.group(3):  # also store the number-first form, e.g. f10 -> 10f
            answers.append(m.group(4) + m.group(3))
    if not answers:
        return None  # not an answer; fall back to normal rules
    correct = {a.lower().replace(" ", "") for a in puzzle["correct_answers"]}
    if any(a in correct for a in answers):
        return random.choice(puzzle["correct_replies"])
    return random.choice(puzzle["wrong_replies"])


def pick_reply(text, cfg, puzzle=None):
    t = text.lower()
    if any(w in t for w in cfg["skip_words"]):
        return None
    if puzzle:
        r = puzzle_reply(text, puzzle)
        if r:
            return r
    # Rules are checked top to bottom; the first match wins.
    for rule in cfg["rules"]:
        if any(w.lower() in t for w in rule["if_comment_has"]):
            return random.choice(rule["reply_with"])
    return random.choice(cfg["default_replies"])


def main():
    cfg = json.load(open("config.json"))
    replied = json.load(open("replied.json"))
    budget = cfg["max_replies_per_run"]
    me = call(IG_USER_ID, {"fields": "username"}).get("username", "") if IG_USER_ID else ""

    # Instagram: latest reels + any extra media ids
    targets = []
    if IG_USER_ID and cfg["watch_latest_reels"] > 0:
        media = call(f"{IG_USER_ID}/media", {"fields": "id,media_product_type", "limit": 25}).get("data", [])
        reels = [m["id"] for m in media if m.get("media_product_type") == "REELS"]
        targets += [("ig", mid) for mid in reels[: cfg["watch_latest_reels"]]]
    targets += [("ig", mid) for mid in cfg["extra_media_ids"]]

    # Specific reels by link: match the code in the URL against your posts' permalinks
    def code_of(l): return l.rstrip("/").split("/")[-1].split("?")[0]
    puzzles = {code_of(p["link"]): p for p in cfg.get("puzzle_reels", []) if "PASTE_" not in p["link"]}
    codes = [code_of(l) for l in cfg.get("reel_links", []) if "PASTE_" not in l] + list(puzzles)
    puzzle_by_id = {}
    if codes and IG_USER_ID:
        found, after = {}, None
        for _ in range(10):  # look through up to ~500 recent posts
            p = {"fields": "id,permalink", "limit": 50}
            if after: p["after"] = after
            page = call(f"{IG_USER_ID}/media", p)
            for m in page.get("data", []):
                code = m.get("permalink", "").rstrip("/").split("/")[-1]
                if code in codes: found[code] = m["id"]
            after = page.get("paging", {}).get("cursors", {}).get("after")
            if len(found) == len(codes) or not page.get("paging", {}).get("next"): break
        for c in codes:
            if c in found:
                targets.append(("ig", found[c]))
                if c in puzzles: puzzle_by_id[found[c]] = puzzles[c]
            else: print(f"Reel {c} not found on this account, skipping")
    targets = list(dict.fromkeys(targets))
    targets += [("fb", pid) for pid in cfg["facebook_post_ids"]]

    new = 0
    for kind, mid in targets:
        fields = "id,text,username" if kind == "ig" else "id,message,from"
        comments = call(f"{mid}/comments", {"fields": fields, "limit": 50}).get("data", [])
        for c in comments:
            cid = c["id"]
            text = c.get("text") or c.get("message") or ""
            author = c.get("username") or c.get("from", {}).get("name", "")
            if cid in replied or (me and author == me):
                continue
            reply = pick_reply(text, cfg, puzzle_by_id.get(mid))
            if reply is None:
                replied[cid] = "skipped"
                continue
            if budget <= 0:
                break
            print(f"[{kind}] @{author}: {text[:60]!r} -> {reply!r}")
            if not DRY_RUN:
                edge = "replies" if kind == "ig" else "comments"
                res = call(f"{cid}/{edge}", {"message": reply}, method="POST")
                if not res.get("id"):
                    continue
            replied[cid] = reply
            budget -= 1
            new += 1

    json.dump(replied, open("replied.json", "w"), indent=1)
    print(f"Done. {new} replies {'(dry run)' if DRY_RUN else 'posted'}.")


if __name__ == "__main__":
    sys.exit(main())
