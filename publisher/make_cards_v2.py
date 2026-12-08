r"""کارت‌های عکس‌محور ۴:۵ برای کانال خونه‌نو.

اجرا:  py -3 make_cards_v2.py ..\calendar\cards-W01.json
ورودی: فهرست JSON از {id, photo, title, tag, num?, fx?, fy?}
  photo: مسیر عکس (نسبت به پوشه‌ی images)، fx/fy: نقطه‌ی تمرکز برش (۰ تا ۱)
خروجی: images/<id>.jpg
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, features

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMAGES = os.path.join(ROOT, "images")
FONT = os.path.join(HERE, "fonts", "Vazirmatn-%s.ttf")

W, H = 1080, 1350
M = 72                      # حاشیه
ACC = (0, 121, 107)         # سبز برند
RAQM = features.check("raqm")

if not RAQM:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _reshaper = arabic_reshaper.ArabicReshaper({"delete_harakat": False, "support_zwj": True})


def font(weight, size):
    if RAQM:
        return ImageFont.truetype(FONT % weight, size, layout_engine=ImageFont.Layout.RAQM)
    return ImageFont.truetype(FONT % weight, size, layout_engine=ImageFont.Layout.BASIC)


def vis(text):
    """متن منطقی فارسی → رشته‌ی قابل رسم."""
    if RAQM:
        return text
    return get_display(_reshaper.reshape(text))


def tw(d, text, f):
    if RAQM:
        return d.textlength(text, font=f, direction="rtl")
    return d.textlength(vis(text), font=f)


def draw_rtl(d, xy_right, text, f, fill, anchor="rs"):
    """xy_right لبه‌ی راست متن است."""
    x, y = xy_right
    if RAQM:
        d.text((x, y), text, font=f, fill=fill, anchor=anchor, direction="rtl")
    else:
        d.text((x - tw(d, text, f), y), vis(text), font=f, fill=fill, anchor="l" + anchor[1])


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if tw(d, t, f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def cover(im, fx=0.5, fy=0.5):
    im = im.convert("RGB")
    s = max(W / im.width, H / im.height)
    nw, nh = round(im.width * s), round(im.height * s)
    im = im.resize((nw, nh), Image.LANCZOS)
    x = round((nw - W) * fx)
    y = round((nh - H) * fy)
    im = im.crop((x, y, x + W, y + H))
    if s > 1.2:  # بعد از بزرگ‌نمایی، کمی تیز کن
        im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    return im


def gradient(h0, top_alpha=0, bottom_alpha=235):
    """لایه‌ی تیره از y=h0 تا پایین، با منحنی نرم."""
    g = Image.new("L", (1, H), 0)
    for y in range(H):
        if y >= h0:
            t = (y - h0) / (H - h0)
            g.putpixel((0, y), int(top_alpha + (bottom_alpha - top_alpha) * (t ** 1.25)))
    return g.resize((W, H))


def card(spec):
    src = os.path.join(IMAGES, spec["photo"])
    im = cover(Image.open(src), spec.get("fx", 0.5), spec.get("fy", 0.5))
    im = ImageEnhance.Contrast(im).enhance(1.04)

    # گرادیان پایین (۵۵٪) + سایه‌ی ملایم بالا برای برچسب
    dark = Image.new("RGB", (W, H), (12, 18, 20))
    im = Image.composite(dark, im, gradient(int(H * 0.45)))
    top = Image.new("L", (1, H), 0)
    for y in range(220):
        top.putpixel((0, y), int(70 * (1 - y / 220) ** 2))
    im = Image.composite(dark, im, top.resize((W, H)))

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # برچسب ستون، بالا راست
    ft = font("Bold", 32)
    tag = spec["tag"]
    pw = tw(d, tag, ft) + 56
    d.rounded_rectangle([W - M - pw, M, W - M, M + 64], radius=32, fill=(255, 255, 255, 240))
    draw_rtl(d, (W - M - 28, M + 33), tag, ft, ACC, anchor="rm")

    # فوتر
    fy = H - 70
    d.line([M, fy - 52, W - M, fy - 52], fill=(255, 255, 255, 90), width=2)
    draw_rtl(d, (W - M, fy), "خونه‌نو با بانویت", font("Bold", 32), (255, 255, 255, 235), anchor="rm")
    d.text((M, fy), "@khoonenow", font=font("Medium", 30), fill=(255, 255, 255, 190), anchor="lm")

    # تیتر، از پایین به بالا
    maxw = W - 2 * M - 40
    size = 76
    while size > 64 and tw(d, spec["title"], font("Bold", size)) > maxw:
        size -= 2
    fT = font("Bold", size)
    if tw(d, spec["title"], fT) <= maxw:
        lines = [spec["title"]]
    else:  # دو خط متوازن
        fT = font("Bold", 76)
        size = 76
        words = spec["title"].split()
        best = min(range(1, len(words)),
                   key=lambda k: max(tw(d, " ".join(words[:k]), fT), tw(d, " ".join(words[k:]), fT)))
        lines = [" ".join(words[:best]), " ".join(words[best:])]
    lh = int(size * 1.37)
    base = fy - 100
    for i, l in enumerate(reversed(lines)):
        draw_rtl(d, (W - M, base - i * lh), l, fT, (255, 255, 255, 255), anchor="rs")
    title_top = base - (len(lines) - 1) * lh - size

    # عدد آلبوم یا خط تأکید بالای تیتر
    if spec.get("num"):
        r = 52
        cx, cy = W - M - r, title_top - 40 - r
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ACC + (255,))
        fn = font("Bold", 60)
        num = spec["num"]
        d.text((cx - tw(d, num, fn) / 2, cy + 4), vis(num), font=fn, fill="white", anchor="lm")
    else:
        d.rounded_rectangle([W - M - 90, title_top - 44, W - M, title_top - 36], radius=4, fill=ACC + (255,))

    im = Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")
    out = os.path.join(IMAGES, spec["id"] + ".jpg")
    im.save(out, quality=90, optimize=True, progressive=True)
    return out


def main():
    specs = json.load(open(sys.argv[1], encoding="utf-8"))
    only = set(sys.argv[2:])
    for s in specs:
        if only and s["id"] not in only:
            continue
        print(card(s))


if __name__ == "__main__":
    main()
