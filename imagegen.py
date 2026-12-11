"""
Branded image-card generator for Chic & Dapper (image-first platforms).

Puts the campaign's photo from the website (data/photos/<campaign["photo"]>) full-bleed
behind a navy gradient, in the website palette (navy #1B2A4A, deep navy #0D1824,
gold #C9A84C, cream #FAF9F6): wordmark, headline, key points and a call-to-action.
Headlines use Cormorant Garamond (the site's serif, OFL, bundled in fonts/).
Falls back to a plain dark gradient when there's no photo. Free (Pillow only).
Fonts are BUNDLED (fonts/DejaVuSans*.ttf) so text renders on Linux/Vercel too.

make_campaign_card(campaign, platform, hook) -> JPEG bytes
"""

import io
import os

from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZES = {
    "instagram": (1080, 1350),   # 4:5 portrait performs best in feed
    "facebook": (1200, 630),
    "pinterest": (1000, 1500),
    "x": (1200, 675),
    "default": (1080, 1080),
}

BRAND = "CHIC & DAPPER"
TAGLINE = "Steam pressing · Saree specialists · Pickup & delivery in McKinney"

NIGHT = (13, 24, 36)         # #0D1824 deep navy (scrim + button text)
RED = (226, 194, 110)        # #E2C26E light gold (headline rule)
YELLOW = (201, 168, 76)      # #C9A84C gold (accents + button)
WHITE = (250, 249, 246)      # #FAF9F6 cream
MUTE = (238, 236, 232)       # #EEECE8

_HERE = os.path.dirname(__file__)
_FONT_DIR = os.path.join(_HERE, "fonts")
_PHOTO_DIR = os.path.join(_HERE, "data", "photos")


def _serif(size):
    """Cormorant Garamond Bold for headlines and the wordmark; DejaVu if missing."""
    try:
        f = ImageFont.truetype(os.path.join(_FONT_DIR, "CormorantGaramond.ttf"), size)
        try:
            f.set_variation_by_name("Bold")
        except Exception:
            pass
        return f
    except OSError:
        return _font(size, bold=True)


def _font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(os.path.join(_FONT_DIR, name), size)
    except OSError:
        try:
            return ImageFont.load_default(size)
        except TypeError:
            return ImageFont.load_default()


def _background(size, photo):
    """Photo cropped to fill, darkened toward the text areas; gradient if no photo."""
    w, h = size
    base = None
    if photo:
        try:
            base = ImageOps.fit(Image.open(os.path.join(_PHOTO_DIR, photo)).convert("RGB"),
                                size, Image.LANCZOS, centering=(0.5, 0.45))
        except OSError:
            base = None
    if base is None:
        base = Image.new("RGB", size, NIGHT)
    # Vertical scrim: dark at top (brand), lighter in the middle, heavy at the bottom (text).
    scrim = Image.new("L", (1, h))
    for y in range(h):
        t = y / h
        if t < 0.35:
            a = 0.62 - 0.40 * (t / 0.35)
        else:
            a = 0.22 + 0.70 * ((t - 0.35) / 0.65) ** 1.2
        scrim.putpixel((0, y), int(255 * min(max(a, 0), 0.92)))
    dark = Image.new("RGB", size, NIGHT)
    return Image.composite(dark, base, scrim.resize(size)).convert("RGBA")


def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def make_campaign_card(campaign: dict, platform: str = "instagram",
                       hook: str | None = None) -> bytes:
    size = SIZES.get(platform, SIZES["default"])
    w, h = size
    img = _background(size, campaign.get("photo"))
    d = ImageDraw.Draw(img)
    unit = min(w, h)            # scale type to the short side so wide cards stay sane
    pad = int(unit * 0.07)
    maxw = w - 2 * pad

    # --- Brand row (top) ---
    bf = _serif(int(unit * 0.052))
    d.rectangle([pad, pad + int(unit * 0.006), pad + int(unit * 0.012), pad + int(unit * 0.046)],
                fill=YELLOW)
    d.text((pad + int(unit * 0.03), pad), BRAND, font=bf, fill=WHITE)
    tf = _font(int(unit * 0.024))
    d.text((pad + int(unit * 0.03), pad + int(unit * 0.058)), TAGLINE, font=tf, fill=MUTE)

    # --- Bottom block, laid out upward from the CTA ---
    cta = campaign.get("cta", "Order now")
    cf = _font(int(unit * 0.034), bold=True)
    cw = d.textlength(cta, font=cf)
    ph = int(unit * 0.085)
    cy = h - pad - ph

    kf = _font(int(unit * 0.029))
    line_h = int(unit * 0.042)
    points = [_wrap(d, pt, kf, maxw - int(unit * 0.05))
              for pt in (campaign.get("key_points") or [])[:3]]
    points_h = sum(len(p) * line_h + int(unit * 0.012) for p in points)

    headline = (hook or campaign.get("headline") or campaign.get("title", "")).strip()
    hf = _serif(int(unit * 0.080))
    head_lh = int(unit * 0.084)
    hlines = _wrap(d, headline, hf, maxw)[:3]

    y = cy - int(unit * 0.05) - points_h - int(unit * 0.03) - len(hlines) * head_lh
    y = max(y, pad + int(unit * 0.15))
    d.rectangle([pad, y - int(unit * 0.03), pad + int(unit * 0.12), y - int(unit * 0.03) + 6],
                fill=RED)
    for ln in hlines:
        d.text((pad, y), ln, font=hf, fill=WHITE)
        y += head_lh
    y += int(unit * 0.03)
    r = int(unit * 0.008)
    for lines in points:
        for i, ln in enumerate(lines):
            if i == 0:
                d.ellipse([pad, y + int(unit * 0.012), pad + 2 * r, y + int(unit * 0.012) + 2 * r],
                          fill=YELLOW)
            d.text((pad + int(unit * 0.04), y), ln, font=kf, fill=MUTE)
            y += line_h
        y += int(unit * 0.012)

    d.rounded_rectangle([pad, cy, pad + cw + 60, cy + ph], radius=ph // 2, fill=YELLOW)
    d.text((pad + 30, cy + int(ph * 0.24)), cta, font=cf, fill=NIGHT)

    url = campaign.get("url", "").split("://")[-1].split("/")[0].removeprefix("www.")
    if url:
        uf = _font(int(unit * 0.025))
        uw = d.textlength(url, font=uf)
        if pad + cw + 60 + 30 + uw <= w - pad:
            d.text((w - pad - uw, cy + int(ph * 0.30)), url, font=uf, fill=WHITE)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="JPEG", quality=88, optimize=True, progressive=True)
    return out.getvalue()


if __name__ == "__main__":
    import config
    os.makedirs("output", exist_ok=True)
    for i, plat in ((0, "instagram"), (2, "facebook"), (1, "pinterest"), (5, "x")):
        png = make_campaign_card(config.CAMPAIGNS[i], plat)
        with open(f"output/card_{plat}.jpg", "wb") as f:
            f.write(png)
        print(f"wrote output/card_{plat}.jpg ({len(png)//1024} KB)")
