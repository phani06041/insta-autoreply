# Insta / Facebook comment auto-reply (free, GitHub Actions)

## Setup (Instagram Login, no Facebook Page needed)
1. Instagram account must be Professional (Creator/Business).
2. developers.facebook.com → My Apps → Create App → Business type.
3. Add product "Instagram" → "API setup with Instagram login".
4. Under "Generate access tokens" → Add account → log in with Instagram → Generate token → copy it.
   (Needs instagram_business_basic + instagram_business_manage_comments, which are on by default there.)
5. GitHub repo → Settings → Secrets and variables → Actions → New secret: `META_TOKEN` = that token.
6. Actions → "Auto-reply to comments" → Run workflow with dry_run=true → check the log.

Token lasts ~60 days; generate a new one and update the secret when it expires.
Note: this mode covers Instagram only (facebook_post_ids is ignored).

## Tweak
- `config.json` → `puzzle_reels`: reel link + correct answers + correct/wrong reply lists.
- `rules` / `default_replies`: replies for normal comments.
