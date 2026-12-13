# Chic & Dapper Marketing Studio

A social media trend tracker and post writer for **[Chic & Dapper](https://chicanddapper.us)**,
a steam pressing and dry cleaning service at 1705 W University Dr, Suite 120, McKinney, TX.
They pick up and deliver across McKinney, Frisco, Allen, Prosper, Little Elm and Plano. Their
signature services are **saree pre-pleating** and **silk saree polishing and roll pressing**.

Built on the same framework as the Natural State Hideaways (Ryan), SevaX and SocialMediaAutoUpdate
bots. It finds what people are searching for about sarees, wedding wear, garment care and local
life in Collin County, turns those searches into post ideas and keywords, and writes ready-to-post
content (locally) plus branded image cards. **Nothing is auto-posted.**

## What it does

1. **Trends.** Google Trends, each seed topic with its own region (`TREND_SEEDS` in `config.py`):
   - **US**: "saree", "lehenga", "indian wedding" (the signature niche) and "stain removal",
     "dry cleaning" (what people try to fix at home)
   - **US-TX**: "mckinney", "frisco" (local events and life) and "dry cleaners" (how Texans shop
     for a cleaner)

   For each it pulls **rising** searches (growing fastest now, which make the best post ideas, e.g.
   "indian wedding attire for female guests", "red wine stain removal clothes dried", "home for the
   holidays mckinney", "1 hour dry cleaners near me") and **top** searches (most searched, which make
   the best keywords and hashtags). Refreshed live at least weekly (a Vercel cron forces it every
   Monday), with retry on Google rate limits and a committed fallback.
2. **Ideas into posts.** The post writer gets a balanced pick of rising searches across topics and
   uses one as the hook where it fits. Searches about accidents, crime, weather disasters, elections
   and news are filtered out first, along with off-topic cleaning searches (carpet, rugs, teeth, pets,
   cars). Out-of-area places, celebrities, designers and other brands are ignored.
3. **Generate.** Posts for Instagram, Facebook, TikTok, Pinterest, X and YouTube (hook, caption,
   hashtags, format, short-video outline) in the Chic & Dapper voice, using only facts from the website.
4. **Image cards.** A service photo from the website full-bleed behind the wordmark, headline, key
   points and an order button, in the site's navy and gold with its Cormorant Garamond serif
   (Instagram 4:5, Facebook, Pinterest, X).
5. **Report.** A markdown digest per run and the dashboard snapshot.

## Competitor watch (`data/competitors.json`)

The dashboard has a competitor panel. It lists local cleaners (Top Hat, Saree Care Center, Comet, Tide Dallas, Hill Park, Bibbentuckers) with their followers, post counts and posting pace, what they're posting, and how much engagement it gets. Beside that are the best-performing saree-care posts in the niche, with likes and comments, plus a 7-point playbook for Chic & Dapper. Every number comes from public Instagram and Facebook pages and links to its source. The file is a hand-checked snapshot, last checked 2026-12-13. To refresh it, re-check the profiles and edit the JSON. It needs no API key.

## Campaigns (`config.CAMPAIGNS`)

Saree pre-pleating · silk saree polishing and roll pressing · ethnic and wedding wear · business wear ·
party and holiday wear · stain removal · linens, tablecloths and drapes. Each one carries the site's
prices and the shared pickup, delivery and turnaround facts.

## Rules every post follows (`config.BRAND_BRIEF`)

- **Prices are quoted only exactly as the site lists them.** No invented discounts, promo codes,
  memberships or limited-time offers.
- **Not a tailor:** no alterations, hemming or repairs, even though the Notion project calls them
  "Tailors". The site lists one wedding-dress alteration price but no alteration service, so it's
  left out until Chic & Dapper confirm it.
- Never promises every stain will come out. No "best/cheapest in town" claims, no competitor names.
- Reviews quoted exactly, first names only. Every caption ends `#ChicAndDapper #McKinneyTX`
  (matching the Dec 7 – Jan 10 content calendar).

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add ANTHROPIC_API_KEY (YOUTUBE_API_KEY optional)
python main.py                # trends -> (study) -> generate -> report -> snapshot
python dashboard.py           # http://127.0.0.1:5050
```

`python -m trends --fallback` refreshes the committed trend fallback; `python imagegen.py` renders
sample cards into `output/`. Edit `CAMPAIGNS` in `config.py` to change what's promoted (each can
name a `photo` in `data/photos/`), and `TREND_SEEDS` to track other searches.

## Before sharing with Chic & Dapper

- The photos in `data/photos/` are the ones on chicanddapper.us, which look like stock or AI images.
  Swap in real shop photos (the pressing machines, a pre-pleated saree in its box) when they send
  them; the file names in `CAMPAIGNS` are the only thing to change.
- Re-check prices against https://chicanddapper.us/pricing.html before a big push (read Dec 10, 2026).
- The Grand Opening "first 50 orders" offer on the site isn't used, because it may have ended.

## Models and cost

- Posts: `claude-opus-5-5` (effort `medium`, server-side refusal fallback on). About $0.09 per
  campaign for all six platforms; about $0.65 for a full run of 7 campaigns.
- Pattern study (only when there are collected posts): `claude-haiku-5-5` at low effort.
- Without a YouTube key or seed posts the bot generates from trends and campaign facts alone,
  which is the normal mode.

## Hosted dashboard (Vercel)

Live at https://chic-and-dapper-bot.vercel.app. The dashboard is a trend tracker plus image cards and
**needs no API key**: Google Trends is free and the cards are drawn with Pillow. `vercel.json` routes
everything to `api/index.py` and registers the weekly trend cron (every Monday). Image cards are
rate-limited per visitor. Pushing to `main` redeploys.

Post writing with Claude is local only: set `ANTHROPIC_API_KEY` in `.env` and run `python main.py`;
drafts land in the markdown digest in `output/`.
