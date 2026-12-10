# -*- coding: utf-8 -*-
"""
انتشار خودکار پست‌های تأییدشده‌ی کانال «خونه‌نو با بانویت».

قانون‌ها (از README و roles/04-publisher.md):
- فقط پستی منتشر می‌شود که وضعیتش «تأییدشده (علی…» باشد و شناسه‌اش تاریخ امروز (تهران) باشد.
- پستی که هنوز «[قیمت» یا «چک شود» دارد منتشر نمی‌شود.
- توکن از متغیر محیطی TELEGRAM_BOT_TOKEN (روی گیت‌هاب، از Secret) یا از api-key-telegram.txt خوانده می‌شود و هرگز چاپ یا ذخیره نمی‌شود.

اجرا:
  python publish.py --check            آزمایش ربات و کانال (چیزی منتشر نمی‌کند)
  python publish.py --dry-run          نشان می‌دهد امروز چه چیزی منتشر می‌شد
  python publish.py                    انتشار پست‌های تأییدشده‌ی امروز
  python publish.py --date 1405-09-21 --dry-run   برای یک تاریخ دیگر
"""
import argparse
import datetime as dt
import glob
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANNEL = "@khoonenow"
CHANNEL_LINK = "https://t.me/khoonenow"
TOKEN_FILE = os.path.join(ROOT, "api-key-telegram.txt")
CALENDAR_GLOB = os.path.join(ROOT, "calendar", "1405-W*.md")
IMAGES_DIR = os.path.join(ROOT, "images")
LOG_FILE = os.path.join(ROOT, "publisher", "publish-log.txt")
GAP_SECONDS = 180  # فاصله بین چند پست در یک روز (ثانیه)
TEHRAN = dt.timezone(dt.timedelta(hours=3, minutes=30))

FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def log(msg):
    line = "%s  %s" % (dt.datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M"), msg)
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def g2j(gy, gm, gd):
    """تبدیل میلادی به شمسی (الگوریتم استاندارد)."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100
            + (gy2 + 399) // 400 + gd + g_d_m[gm - 1])
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def today_jalali():
    now = dt.datetime.now(TEHRAN)
    return "%04d-%02d-%02d" % g2j(now.year, now.month, now.day)


def read_token():
    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not tok:
        with open(TOKEN_FILE, encoding="utf-8") as f:
            tok = f.read().strip()
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]+", tok):
        sys.exit("فایل توکن قالب درستی ندارد (محتوایش چاپ نمی‌شود).")
    return tok


def api(token, method, params=None, files=None):
    url = "https://api.telegram.org/bot%s/%s" % (token, method)
    if files:
        boundary = "----khoonenow%d" % int(time.time() * 1000)
        body = b""
        for k, v in (params or {}).items():
            body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                     % (boundary, k, v)).encode("utf-8")
        for k, path in files.items():
            with open(path, "rb") as f:
                data = f.read()
            body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                     "Content-Type: application/octet-stream\r\n\r\n"
                     % (boundary, k, os.path.basename(path))).encode("utf-8") + data + b"\r\n"
        body += ("--%s--\r\n" % boundary).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "multipart/form-data; boundary=%s" % boundary})
    else:
        data = urllib.parse.urlencode(params or {}).encode("utf-8")
        req = urllib.request.Request(url, data=data)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            res = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        res = json.loads(e.read().decode("utf-8"))
    except Exception as e:  # بدون چاپ آدرس (که توکن دارد)
        raise RuntimeError("اتصال به تلگرام برقرار نشد: %s" % type(e).__name__)
    if not res.get("ok"):
        raise RuntimeError("خطای تلگرام در %s: %s" % (method, res.get("description")))
    return res["result"]


# ---------- خواندن تقویم ----------

def parse_calendar():
    """همه‌ی پست‌ها را از فایل‌های تقویم برمی‌گرداند."""
    posts = []
    for path in sorted(glob.glob(CALENDAR_GLOB)):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        sections = re.split(r"(?m)^## ", text)
        for sec in sections[1:]:
            m_id = re.search(r"\*\*شناسه:\*\*\s*([0-9\-a-z]+)", sec)
            m_st = re.search(r"(?m)^- \*\*وضعیت:\*\*\s*(.+)$", sec)
            if not m_id or not m_st:
                continue
            m_fmt = re.search(r"(?m)^- \*\*قالب:\*\*\s*(.+)$", sec)
            quote = [l[1:].lstrip() if l.startswith("> ") else "" for l in sec.splitlines()
                     if l.startswith(">")]
            posts.append({
                "file": path, "id": m_id.group(1), "status": m_st.group(1).strip(),
                "format": m_fmt.group(1) if m_fmt else "", "body": "\n".join(quote).strip(),
            })
    return posts


def is_approved(p):
    return p["status"].startswith("تأییدشده") and "علی" in p["status"]


def blockers(p):
    probs = []
    if "[قیمت" in p["body"] or "چک شود" in p["body"]:
        probs.append("قیمت هنوز چک نشده")
    if "منتشر نشود" in p["body"]:
        probs.append("یادداشت داخلی در متن مانده")
    if not p["body"]:
        probs.append("متن پست پیدا نشد")
    return probs


LINK_LINE = re.compile(r"(?m)^(.+?)\s*👈\s*(https?://\S+)\s*$")


def to_html(text):
    """متن تقویم را به HTML تلگرام تبدیل می‌کند؛ خطِ «متن 👈 آدرس» به لینکِ پنهان پشت متن تبدیل می‌شود."""
    links = []

    def keep(m):
        links.append((m.group(1).strip(), m.group(2)))
        return "\x00%d\x00" % (len(links) - 1)

    text = LINK_LINE.sub(keep, text)
    t = html.escape(text, quote=False)
    for i, (label, url) in enumerate(links):
        t = t.replace("\x00%d\x00" % i, '👈 <a href="%s">%s</a>' % (html.escape(url), html.escape(label, quote=False)))
    t = re.sub(r"~~(.+?)~~", r"<s>\1</s>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t


def parse_poll(body):
    q = re.search(r"سؤال نظرسنجی:\s*(.+)", body)
    opts = re.findall(r"(?m)^- (.+)$", body)
    intro = re.search(r"پیام همراه[^:]*:\s*«(.+?)»", body)
    if not q or len(opts) < 2:
        return None
    return q.group(1).strip(), [o.strip() for o in opts], (intro.group(1) if intro else None)


def images_for(pid):
    return sorted(glob.glob(os.path.join(IMAGES_DIR, pid + ".*"))
                  + glob.glob(os.path.join(IMAGES_DIR, pid + "-[0-9].*")))


def send(token, p, dry):
    """یک پست را می‌فرستد و آدرس پست منتشرشده را برمی‌گرداند."""
    fmt = p["format"]
    if "نظرسنجی" in fmt:
        poll = parse_poll(p["body"])
        if not poll:
            raise RuntimeError("نظرسنجی قابل خواندن نیست")
        q, opts, intro = poll
        if dry:
            return "[آزمایشی] نظرسنجی: %s | %s | متن همراه: %s" % (q, " / ".join(opts), intro)
        if intro:
            api(token, "sendMessage", {"chat_id": CHANNEL, "text": intro})
        res = api(token, "sendPoll", {"chat_id": CHANNEL, "question": q,
                                       "options": json.dumps(opts, ensure_ascii=False),
                                       "is_anonymous": "true"})
        return "%s/%s" % (CHANNEL_LINK, res["message_id"])

    text = to_html(p["body"])
    imgs = images_for(p["id"])
    if dry:
        kind = ("آلبوم %d عکس" % len(imgs)) if len(imgs) > 1 else ("عکس" if imgs else "متن")
        return "[آزمایشی] %s، %d کاراکتر:\n%s" % (kind, len(p["body"]), text)
    if len(imgs) == 1 and len(p["body"]) <= 1024:
        res = api(token, "sendPhoto", {"chat_id": CHANNEL, "caption": text, "parse_mode": "HTML"},
                  files={"photo": imgs[0]})
    elif len(imgs) > 1 and len(p["body"]) <= 1024:
        media = []
        files = {}
        for i, path in enumerate(imgs[:10]):
            item = {"type": "photo", "media": "attach://img%d" % i}
            if i == 0:
                item.update({"caption": text, "parse_mode": "HTML"})
            media.append(item)
            files["img%d" % i] = path
        res = api(token, "sendMediaGroup", {"chat_id": CHANNEL,
                                            "media": json.dumps(media, ensure_ascii=False)},
                  files=files)[0]
    else:
        if imgs:
            log("  هشدار: متن برای کپشن بلند است؛ فقط متن فرستاده شد (%s)" % p["id"])
        res = api(token, "sendMessage", {"chat_id": CHANNEL, "text": text, "parse_mode": "HTML",
                                         "disable_web_page_preview": "false"})
    return "%s/%s" % (CHANNEL_LINK, res["message_id"])


def mark_published(p, url):
    with open(p["file"], encoding="utf-8") as f:
        text = f.read()
    hhmm = dt.datetime.now(TEHRAN).strftime("%H:%M").translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
    old = p["status"]
    new = "منتشرشده (%s، %s) — %s" % (url, hhmm, old)
    line_old = "- **وضعیت:** " + old
    # وضعیت همین پست را پیدا کن: اولین خط وضعیت بعد از شناسه‌ی همین پست
    m = re.search(r"\*\*شناسه:\*\*\s*%s\s*$" % re.escape(p["id"]), text, re.M)
    pos = text.find(line_old, m.end()) if m else -1
    if pos < 0:
        log("  هشدار: نتوانستم وضعیت %s را در فایل به‌روز کنم" % p["id"])
        return
    text = text[:pos] + "- **وضعیت:** " + new + text[pos + len(line_old):]
    with open(p["file"], "w", encoding="utf-8") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="فقط آزمایش ربات و کانال")
    ap.add_argument("--dry-run", action="store_true", help="بدون ارسال")
    ap.add_argument("--gap", type=int, help="فاصله‌ی بین پست‌های یک روز به ثانیه")
    ap.add_argument("--date", help="تاریخ شمسی مثل 1405-09-21 (پیش‌فرض: امروز تهران)")
    ap.add_argument("--slot", choices=["morning", "evening"],
                    help="morning = فقط شناسه‌های -m (۱۰:۰۰)؛ evening = همه به‌جز -m (۲۰:۳۰)")
    ap.add_argument("--only-between", help="فقط اگر ساعت تهران در این بازه است اجرا کن، مثل 20:00-23:30")
    ap.add_argument("--wait-until", help="اگر زودتر اجرا شد، تا این ساعت تهران صبر کن (مثل 20:30)")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if args.check:
        token = read_token()
        me = api(token, "getMe")
        log("ربات: @%s" % me.get("username"))
        chat = api(token, "getChat", {"chat_id": CHANNEL})
        log("کانال: %s (%s)" % (chat.get("title"), CHANNEL))
        member = api(token, "getChatMember", {"chat_id": CHANNEL, "user_id": me["id"]})
        can_post = member.get("status") == "administrator" and member.get("can_post_messages")
        log("ربات ادمین است و اجازه‌ی ارسال دارد: %s" % ("بله" if can_post else "خیر — اجازه‌ی Post Messages را بده"))
        try:
            log("تعداد اعضا: %s" % api(token, "getChatMemberCount", {"chat_id": CHANNEL}))
        except RuntimeError:
            pass
        return

    if args.only_between:
        a, b = args.only_between.split("-")
        hm = dt.datetime.now(TEHRAN).strftime("%H:%M")
        if not (a <= hm <= b):
            log("اجرای زمان‌بند دیر/زود رسید (%s، بازه‌ی مجاز %s)؛ چیزی منتشر نشد." % (hm, args.only_between))
            return

    if args.wait_until and not args.dry_run:
        hh, mm = map(int, args.wait_until.split(":"))
        now = dt.datetime.now(TEHRAN)
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if 0 < (target - now).total_seconds() <= 3600:
            print("صبر تا %s تهران..." % args.wait_until)
            time.sleep((target - now).total_seconds())

    global GAP_SECONDS
    if args.gap is not None:
        GAP_SECONDS = args.gap
    day = (args.date or today_jalali()).translate(FA_DIGITS)
    todays = [p for p in parse_calendar() if p["id"].startswith(day)]
    if args.slot == "morning":
        todays = [p for p in todays if p["id"].endswith("-m")]
    elif args.slot == "evening":
        todays = [p for p in todays if not p["id"].endswith("-m")]
    if not todays:
        log("برای %s پستی در تقویم نیست." % day)
        return
    token = None if args.dry_run else read_token()
    sent = 0
    for p in todays:
        if p["status"].startswith("منتشرشده"):
            log("%s قبلاً منتشر شده؛ رد شد." % p["id"])
            continue
        if not is_approved(p):
            log("%s تأیید علی را ندارد (وضعیت: %s)؛ منتشر نشد." % (p["id"], p["status"]))
            continue
        probs = blockers(p)
        if probs:
            log("%s منتشر نشد: %s" % (p["id"], "، ".join(probs)))
            continue
        if sent and not args.dry_run:
            time.sleep(GAP_SECONDS)
        try:
            url = send(token, p, args.dry_run)
        except RuntimeError as e:
            log("%s خطا: %s" % (p["id"], e))
            continue
        if args.dry_run:
            log("%s آماده‌ی انتشار است:\n%s\n" % (p["id"], url))
        else:
            mark_published(p, url)
            log("%s منتشر شد: %s" % (p["id"], url))
            if "Pin" in p["format"]:
                try:
                    api(token, "pinChatMessage", {"chat_id": CHANNEL, "message_id": url.rsplit("/", 1)[1],
                                                  "disable_notification": "true"})
                    log("  سنجاق شد.")
                except RuntimeError as e:
                    log("  سنجاق نشد (دستی Pin کنید): %s" % e)
        sent += 1


if __name__ == "__main__":
    main()
