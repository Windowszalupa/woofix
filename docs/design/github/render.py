"""GitHub art for Woofix: avatar, README banners and social previews.

GitHub: social preview at least 640x320, 1280x640 recommended, under 1 MB.
Colours are the installer's Theme.qml; the logo is the original raster, scaled only.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
OUT = HERE / "out"
BRAND = Path("D:/fluffyvoid/brand")
FONT = "D:/fluffyvoid/woofix-installer/qml/fonts/Onest-wght.ttf"

BG, PANEL, LINE = "#0E1A13", "#1E3526", "#2F6041"
TEXT, MUTED, ACCENT = "#E6EEDF", "#A9BFA9", "#4ADE80"


def font(size, weight="Regular"):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name(weight)
    return f


def logo(height):
    im = Image.open(BRAND / "woofix-logo-white-text.png").convert("RGBA")
    im = im.crop(im.getbbox())
    return im.resize((round(im.width * height / im.height), height), Image.LANCZOS)


def avatar(size=1024):
    im = Image.new("RGBA", (size, size), BG)
    mark = logo(round(size * 0.62))  # stays inside GitHub's round crop
    im.alpha_composite(mark, ((size - mark.width) // 2, (size - mark.height) // 2))
    return im.convert("RGB")


def card(size, title, lines, foot):
    w, h = size
    im = Image.new("RGBA", size, BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, h - h // 40, w, h), fill=ACCENT)
    mark = logo(round(h * (0.62 if w > 3 * h else 0.48)))
    pad = round(h * 0.14)
    im.alpha_composite(mark, (pad, (h - mark.height) // 2 - h // 80))
    x = pad * 2 + mark.width
    room = w - x - pad
    k = 1.0
    while True:  # shrink the whole text block until the longest line fits
        tf, lf, ff = (font(round(h * 0.17 * k), "Bold"), font(round(h * 0.075 * k), "Medium"),
                      font(round(h * 0.06 * k), "Medium"))
        widest = max([d.textlength(title, tf), d.textlength(foot, ff)] + [d.textlength(l, lf) for l in lines])
        if widest <= room:
            break
        k -= 0.02
    block = [(title, tf, TEXT)] + [(l, lf, MUTED) for l in lines] + [(foot, ff, ACCENT)]
    gaps = [round(h * 0.05)] + [round(h * 0.025)] * (len(lines) - 1) + [round(h * 0.06)]
    heights = [d.textbbox((0, 0), t, font=f)[3] for t, f, _ in block]
    y = (h - sum(heights) - sum(gaps)) // 2
    for (t, f, c), hh, g in zip(block, heights, gaps + [0]):
        d.text((x, y), t, font=f, fill=c)
        y += hh + g
    return im.convert("RGB")


REPOS = {
    "woofix": ("Woofix OS", ["Дружелюбный Linux на основе Void", "KDE Plasma, свой установщик, снимки системы"], "woofix.xyz"),
    "woofix-repo": ("woofix-repo", ["Подписанные пакеты Woofix OS для xbps", "Собирает CI из Windowszalupa/woofix"], "windowszalupa.github.io/woofix-repo"),
    "DoggeBOOT": ("DoggeBOOT", ["Маленький UEFI-загрузчик на Rust", "Меню, таймер, Linux и Windows"], "github.com/Windowszalupa/DoggeBOOT"),
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    avatar().save(OUT / "avatar.png", optimize=True)
    for name, (title, lines, foot) in REPOS.items():
        card((1280, 640), title, lines, foot).save(OUT / f"social-{name}.png", optimize=True)
        card((1280, 320), title, lines, foot).save(OUT / f"banner-{name}.png", optimize=True)
    for p in sorted(OUT.iterdir()):
        print(p.name, Image.open(p).size, p.stat().st_size // 1024, "KB")
