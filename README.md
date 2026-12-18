# Insta / Facebook comment auto-reply (free, GitHub Actions)

## Setup
1. Instagram → Creator/Business account, linked to a Facebook Page.
2. developers.facebook.com → create a Business app → add Instagram Graph API.
3. Graph API Explorer → generate a token with: instagram_basic, instagram_manage_comments,
   pages_show_list, pages_read_engagement, pages_manage_engagement.
   Exchange it for a long-lived token, then get your Page token from /me/accounts.
4. Get your IG user ID: GET /{page-id}?fields=instagram_business_account
5. New **private** GitHub repo → push these files.
6. Repo Settings → Secrets → Actions → add `META_TOKEN` and `IG_USER_ID`.
7. Actions tab → "Auto-reply to comments" → Run workflow with dry_run=true. Check the log.
8. If it looks right, it'll run by itself every 15 min.

## Tweak
- `config.json`: number of recent reels to watch, keyword replies, default replies, skip words.
- `facebook_post_ids`: add FB post IDs to cover Facebook too.
- Token expires about every 60 days, so refresh it and update the secret.

## Tip
To avoid replying to a flood of old comments on the first live run, do one dry run first.
