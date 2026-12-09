import re

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
MARGIN = 80
BG = (20, 21, 22)
INK = (236, 234, 228)
MUTED = (150, 147, 140)
ACCENT = (104, 196, 138)
RULE = (58, 60, 62)

_INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
_MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-{}.ttf"
_cache = {}


def font(kind, size):
    key = (kind, size)
    if key not in _cache:
        path = _MONO.format("Medium") if kind == "mono" else _INTER.format(kind)
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


def wrap(text, f, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and f.getlength(trial) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def _block(label, main, sub, width):
    rows = [(re.sub(r"(\d)X\b", r"\1x", label.upper()), font("mono", 24), ACCENT, 38)]
    rows += [(s, font("Medium", 42), INK, 54) for s in wrap(main, font("Medium", 42), width)]
    rows += [(s, font("Regular", 29), MUTED, 40) for s in wrap(sub or "", font("Regular", 29), width)]
    return rows, sum(r[3] for r in rows)


def caption_layout(label, main, sub=""):
    rows, h = _block(label, main, sub, W - 2 * MARGIN)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = H - 44 - h
    d.line([(MARGIN, y - 22), (W - MARGIN, y - 22)], fill=RULE, width=2)
    for text, f, col, step in rows:
        d.text((MARGIN, y), text, font=f, fill=col)
        y += step
    box = (MARGIN, 44, W - MARGIN, H - 44 - h - 44)
    return img, box


def fit(size, box):
    bw, bh = box[2] - box[0], box[3] - box[1]
    s = min(bw / size[0], bh / size[1])
    w, h = int(size[0] * s) // 2 * 2, int(size[1] * s) // 2 * 2
    return w, h, box[0] + (bw - w) // 2, box[1] + (bh - h) // 2


def paste_fit(img, media, box):
    w, h, x, y = fit(media.size, box)
    img.paste(media.convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
    return img


def side_by_side(a, b, gap=24):
    h = min(a.height, b.height)
    a = a.resize((round(a.width * h / a.height), h), Image.LANCZOS)
    b = b.resize((round(b.width * h / b.height), h), Image.LANCZOS)
    out = Image.new("RGB", (a.width + gap + b.width, h), BG)
    out.paste(a, (0, 0))
    out.paste(b, (a.width + gap, 0))
    return out


def title_card(kicker, title, lines=(), size=84):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    x, width = 160, W - 320
    tl = wrap(title, font("SemiBold", size), width)
    ll = [s for t in lines for s in wrap(t, font("Regular", 34), width)]
    h = 50 + len(tl) * int(size * 1.18) + (24 + len(ll) * 48 if ll else 0)
    y = (H - h) // 2
    d.text((x, y), kicker.upper(), font=font("mono", 26), fill=ACCENT)
    y += 50
    for t in tl:
        d.text((x, y), t, font=font("SemiBold", size), fill=INK)
        y += int(size * 1.18)
    y += 24
    for t in ll:
        d.text((x, y), t, font=font("Regular", 34), fill=MUTED)
        y += 48
    return img


def stats_card(kicker, rows):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    x, numw = 160, 420
    y = (H - (60 + len(rows) * 150)) // 2
    d.text((x, y), kicker.upper(), font=font("mono", 26), fill=ACCENT)
    y += 60
    for num, text in rows:
        d.line([(x, y), (W - 160, y)], fill=RULE, width=2)
        d.text((x, y + 26), num, font=font("SemiBold", 72), fill=INK)
        ty = y + 34
        for t in wrap(text, font("Regular", 32), W - 320 - numw):
            d.text((x + numw, ty), t, font=font("Regular", 32), fill=MUTED)
            ty += 44
        y += 150
    return img


def list_card(kicker, rows, namew=460):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    x, tw = 160, W - 320 - namew
    body = [(name, wrap(text, font("Regular", 32), tw)) for name, text in rows]
    heights = [max(110, 52 + 44 * len(lines)) for _, lines in body]
    y = (H - (60 + sum(heights))) // 2
    d.text((x, y), kicker.upper(), font=font("mono", 26), fill=ACCENT)
    y += 60
    for (name, lines), h in zip(body, heights):
        d.line([(x, y), (W - 160, y)], fill=RULE, width=2)
        d.text((x, y + 24), name, font=font("SemiBold", 44), fill=INK)
        ty = y + 30
        for t in lines:
            d.text((x + namew, ty), t, font=font("Regular", 32), fill=MUTED)
            ty += 44
        y += h
    return img
