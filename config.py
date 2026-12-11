"""
Central configuration for the Chic & Dapper Marketing Agent.

Chic & Dapper is a steam pressing and dry cleaning service in McKinney, TX
(1705 W University Dr, Suite 120) with pickup and delivery across McKinney,
Frisco, Allen, Prosper, Little Elm and Plano. Signature services: silk saree
polishing and roll pressing, and saree pre-pleating.

This agent tracks what people are searching for (saree and Indian wedding
wear, garment care, and local life in Collin County) and turns it into
on-brand, ready-to-post social content. Nothing is auto-posted.

Every fact below comes from chicanddapper.us (pages and its content.json,
read Dec 2026). Prices are quoted exactly as the site's pricing page lists
them; re-check them against the site before a big campaign.
"""

SITE_URL = "https://chicanddapper.us"
ORDER_URL = "https://chicanddapper.us/order.html"
PRICING_URL = "https://chicanddapper.us/pricing.html"
SERVICES_URL = "https://chicanddapper.us/services.html"

# Shared logistics facts (from the site's FAQ and pricing page).
_LOGISTICS = (
    "Pickup and delivery: free on orders $60 and up; flat $15 under $60; contactless "
    "drop-off and pickup available; real-time order tracking in the app. Turnaround: "
    "72 hours standard, 24-hour expedited +$10, 6-hour emergency +$20. Order on the "
    "website or in the Chic & Dapper app (iOS and Android). Serves McKinney, Frisco, "
    "Allen, Prosper, Little Elm and Plano."
)

# ---------------------------------------------------------------------------
# 1) Campaigns: the services to promote (the generation targets).
#    "photo" is an image from the website used as the image-card background.
# ---------------------------------------------------------------------------
CAMPAIGNS = [
    {
        "title": "Saree pre-pleating (signature service)",
        "headline": "You do the makeup. We do the pleats.",
        "summary": "Chic & Dapper's signature service: your saree arrives pre-pleated "
                   "and ready to drape, so the hours before an event go to hair and "
                   "makeup instead of a pleating struggle.",
        "key_points": [
            "Inspected, spot treated, deep cleaned and polished",
            "Precision roll steam pressed, then expertly pleated",
            "Delivered in a box or on a hanger, ready to wear",
        ],
        "details": "The 5 steps, from the website: stain inspection and spot treatment; "
                   "gentle deep clean to refresh the fabric; signature polish that "
                   "restores silk sheen and zari; precision roll steam pressing with "
                   "zero wrinkles; expertly pleated and delivered in a box or on a "
                   "hanger. Price: silk or linen/cotton pre-pleating $34.99 per saree. "
                   + _LOGISTICS,
        "cta": "Book your pre-pleating",
        "url": ORDER_URL,
        "photo": "saree-prepleat-boxes.jpg",
    },
    {
        "title": "Silk saree polishing and roll pressing",
        "headline": "Bring back the sheen and the zari shine.",
        "summary": "Silk saree polishing restores the natural shine and luster of "
                   "silk sarees with gentle, fabric-safe techniques, finished with "
                   "roll pressing.",
        "key_points": [
            "Signature polish restores silk sheen and zari",
            "Roll pressed, never a hot iron straight on the silk",
            "Silk, designer and linen/cotton sarees",
        ],
        "details": "Prices: regular roll pressing $6.99; silk, designer or linen/cotton "
                   "polishing and roll pressing $12.99; silk saree dry cleaning and "
                   "roll pressing $19.99. A real Google review (quote exactly, first "
                   "name only): Lekha: \"Gave 2 sarees for rolling and polishing. Great "
                   "communication, responsive and delivered as promised. Highly "
                   "recommend them.\" " + _LOGISTICS,
        "cta": "Order saree polishing",
        "url": ORDER_URL,
        "photo": "saree-roll-press.jpg",
    },
    {
        "title": "Ethnic and wedding wear care",
        "headline": "Lehengas, sherwanis and sarees, handled with respect.",
        "summary": "Expert care for ethnic garments, including sarees, churidars, "
                   "lehengas, sherwanis, kurtas and gaghra cholis, for wedding season, "
                   "sangeets, festivals and family events.",
        "key_points": [
            "Steam pressing or dry cleaning for embellished pieces",
            "Lehenga, gaghra choli and sherwani sets",
            "Precise steam and heat settings, calibrated per fabric",
        ],
        "details": "Steam pressing prices: lehenga set, gaghra choli or sherwani set "
                   "$12.99; men's kurta/pajama set $6.99; churidar/salwar set $4.99; "
                   "silk dhoti $3.99. Dry cleaning: sherwani set $19.99; lehenga set "
                   "$12.99. Wedding dress polishing and steam pressing $19.99. "
                   + _LOGISTICS,
        "cta": "Schedule a pickup",
        "url": ORDER_URL,
        "photo": "ethnic-wear.jpg",
    },
    {
        "title": "Business wear: crisp shirts and suits, delivered",
        "headline": "Done with the ironing board?",
        "summary": "Crisp, professional steam pressing for shirts, trousers, blazers "
                   "and suits, picked up from your door and delivered back.",
        "key_points": [
            "Shirts $2.50 and pants $2 for steam pressing",
            "Men's 2-piece suit $6.99 pressed, $12.99 dry cleaned",
            "Free pickup and delivery on orders $60 and up",
        ],
        "details": "Dress shirt dry cleaning $5.99; blazer pressing $3.99. Good for a "
                   "weekly office routine or a big presentation week. " + _LOGISTICS,
        "cta": "Schedule a pickup",
        "url": ORDER_URL,
        "photo": "business-wear.jpg",
    },
    {
        "title": "Party and holiday wear",
        "headline": "Party season, pressed and ready.",
        "summary": "Flawless steam pressing for cocktail dresses, party suits, "
                   "wedding outfits and formal gowns, with 24-hour and 6-hour rush "
                   "options when the invite comes late.",
        "key_points": [
            "Partywear dresses $9.99 pressed, $19.99 dry cleaned",
            "Need it fast? 24-hour (+$10) or 6-hour (+$20) service",
            "Each piece inspected before delivery",
        ],
        "details": "Men's partywear pressing $12.99. From the Chic & Dapper promise: each "
                   "piece is inspected before delivery, and if it isn't perfect they "
                   "redo it, no questions asked. " + _LOGISTICS,
        "cta": "Book a rush order",
        "url": ORDER_URL,
        "photo": "party-wear.jpg",
    },
    {
        "title": "Stain removal",
        "headline": "Life happens. Stains don't have to stay.",
        "summary": "Commercial-grade stain removal that combines eco-friendly agents "
                   "with professional dry-cleaning technology to lift tough spots "
                   "without damaging the fabric. Home scrubbing often pushes stains "
                   "deeper.",
        "key_points": [
            "Eco-friendly agents protect fibers and color",
            "Soft-bristle brushing at a professional spotting station",
            "Vacuum and air extraction, zero residue",
        ],
        "details": "Add-on from $5 for a simple stain up to 2 inches; final price is "
                   "confirmed after the garment is inspected. Never promise that every "
                   "stain will come out. Care tips are fine (blot, don't rub; don't put "
                   "heat on a stain). " + _LOGISTICS,
        "cta": "Add stain removal",
        "url": ORDER_URL,
        "photo": "stain-station.jpg",
    },
    {
        "title": "Linens, tablecloths and drapes (hosting season)",
        "headline": "Hosting this year? Start with crisp linens.",
        "summary": "Expert steam pressing for drapes, tablecloths, bed covers, "
                   "pillowcases and household linens, plus wash and fold for "
                   "comforters and everyday laundry.",
        "key_points": [
            "Tablecloths from $9.99 (round 120\", rectangle 132\")",
            "Comforters washed and folded from $15.99",
            "Wash and fold $2.49/lb or $39.99 per 15 lb bag",
        ],
        "details": "Rectangle 156\" tablecloth $12.99. Queen comforter $20.99, king $39.99. "
                   + _LOGISTICS,
        "cta": "Schedule a pickup",
        "url": ORDER_URL,
        "photo": "linens-drapes.jpg",
    },
]

# ---------------------------------------------------------------------------
# 2) Brand brief: the generator MUST match this voice and these rules.
# ---------------------------------------------------------------------------
BRAND_BRIEF = (
    "Chic & Dapper: McKinney's premium steam pressing and dry cleaning service with "
    "pickup and delivery, and silk saree specialists. Its customers are busy families "
    "and professionals in Collin County, including many South Asian households who "
    "dress for weddings, sangeets, pujas and festivals. Voice: polished, warm and a "
    "little playful, like the friend who always looks put together (\"All you do is "
    "look Chic & Dapper\"). Confident about craft (polish, zari, pleats, steam) without "
    "hype. Respectful and accurate about Indian garments and festivals. "
    "RULES: quote prices only exactly as given in the campaign; never invent "
    "discounts, promo codes, memberships or limited-time offers. Chic & Dapper is not a "
    "tailor: never offer alterations, hemming or repairs. Never promise that every stain "
    "comes out. Don't claim to be the best, the cheapest or the only one in town, and "
    "don't name competitors. Use only facts in the campaign object, including its "
    "'details'; don't invent services, guarantees, staff, awards or review counts. "
    "Reviews may be quoted only exactly as given, with first names. Every caption ends "
    "with #ChicAndDapper #McKinneyTX."
)

# ---------------------------------------------------------------------------
# 3) Market: where the business is and who it serves.
# ---------------------------------------------------------------------------
TARGET_MARKETS = [  # used by the optional YouTube collector
    "McKinney Texas", "Frisco Texas", "Plano Texas", "Allen Texas",
]
MARKET_LABEL = "McKinney · Frisco · Allen · Prosper · Little Elm · Plano (Collin County, TX)"

# ---------------------------------------------------------------------------
# 4) Cost guardrails.
# ---------------------------------------------------------------------------
MAX_POSTS_PER_RUN = 200
TOP_PERCENT_TO_STUDY = 0.20

YT_RESULTS_PER_MARKET = 6
YT_SEARCH_TERMS = ["saree draping", "indian wedding outfits", "dry cleaning"]

# ---------------------------------------------------------------------------
# 5) Claude models: cheap model for pattern analysis, default Opus for writing.
# ---------------------------------------------------------------------------
ANALYSIS_MODEL = "claude-haiku-5-5"
GENERATION_MODEL = "claude-opus-5-5"

TARGET_PLATFORMS = ["instagram", "facebook", "tiktok", "pinterest", "x", "youtube"]

# ---------------------------------------------------------------------------
# 6) Trend monitoring: Google Trends, each seed with its own region.
#    "US" = what people nationwide search about sarees, wedding wear and garment
#    care; "US-TX" = Texas searches about the service area and dry cleaners.
# ---------------------------------------------------------------------------
TREND_SEEDS = [
    # the signature niche: saree and Indian wedding wear
    {"term": "saree", "geo": "US"},
    {"term": "lehenga", "geo": "US"},
    {"term": "indian wedding", "geo": "US"},
    # garment care: what people try to fix themselves
    {"term": "stain removal", "geo": "US"},
    {"term": "dry cleaning", "geo": "US"},
    # local: the service area and how Texans shop for cleaners
    {"term": "mckinney", "geo": "US-TX"},
    {"term": "frisco", "geo": "US-TX"},
    {"term": "dry cleaners", "geo": "US-TX"},
]
# Tested and dropped (Dec 2026): "steam press" (almost no data, mostly home
# machines), "plano" in US-TX (dominated by voting and school sports).
TREND_SEED_TERMS = [s["term"] for s in TREND_SEEDS]   # kept for older call sites
TREND_GEO = "US"                                       # default if a seed has no geo
TREND_GEO_LABEL = "saree & wedding wear, garment care, Collin County"
TREND_TIMEFRAME = "today 3-m"
TREND_MAX_PER_KIND = 10
TREND_REFRESH_SECONDS = 7 * 24 * 3600     # 1 week
TRENDS_IN_PROMPT = 15
# What the post writer should treat as relevant (anything else is ignored).
TREND_TOPIC_RULE = ("Use only searches that connect to clothes, sarees and ethnic wear, "
                    "garment care, weddings, festivals, holidays, events or local life in "
                    "the service area; skip anything else.")
TREND_PLACE_RULE = ("Ignore local searches about places outside the service area (McKinney, "
                    "Frisco, Allen, Prosper, Little Elm, Plano), and never name other "
                    "businesses, designers or brands from a search.")
TREND_EXCLUDE_WORDS = [
    "accident", "crash", "shooting", "shot", "killed", "death", "dies", "died", "obituary",
    "arrest", "arrested", "police", "murder", "stabbing", "fire", "missing", "lawsuit",
    "sentenced", "charged", "scandal", "login", "tornado", "flood", "storm",
    "election", "elections", "mayor", "voting", "vote", "ballot", "news", "dispute",
    # off-topic stain and cleaning searches (not clothes)
    "carpet", "rug", "teeth", "toothpaste", "vacuum", "pet", "car", "grout", "mattress",
    # people and brands we shouldn't name
    "billionaire", "pikachu",
]

# ---------------------------------------------------------------------------
# 7) Hosted Generate endpoint rate limits (count, window_seconds).
# ---------------------------------------------------------------------------
RATE_LIMIT_PER_IP = (5, 600)
RATE_LIMIT_GLOBAL = (40, 86400)

# ---------------------------------------------------------------------------
# 8) Local paths.
# ---------------------------------------------------------------------------
DB_PATH = "data/cd_agent.db"
SEED_CSV_PATH = "seed_posts.csv"
OUTPUT_DIR = "output"

# Display name used in prompts and the dashboard.
BRAND_NAME = "Chic & Dapper"
