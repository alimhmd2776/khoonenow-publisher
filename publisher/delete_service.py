# -*- coding: utf-8 -*-
"""فقط پیام‌های سرویس تلگرام (ساخت کانال، تغییر نام/عکس، سنجاق) را پاک می‌کند.
هر شناسه اول در t.me/s/khoonenow بررسی می‌شود؛ اگر پیام سرویس نباشد، دست نمی‌خورد.
اجرا: python delete_service.py 1 2 3 5 8 new   (new = هر پیام سرویس با شناسه‌ی بالاتر از آخرین پست)
تأیید علی: ۱۷ آذر ۱۴۰۵ (کارت تصمیم)."""
import os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publish as P

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
req = urllib.request.Request("https://t.me/s/khoonenow", headers={"User-Agent": "Mozilla/5.0"})
page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
chunks = re.split(r'(?=<div class="tgme_widget_message_wrap)', page)
kind = {}
for c in chunks:
    m = re.search(r'data-post="khoonenow/(\d+)"', c)
    if m:
        kind[int(m.group(1))] = "service" if "service_message" in c else "post"
P.log("بررسی کانال: " + ", ".join("%d=%s" % kv for kv in sorted(kind.items())))
want = set()
last_post = max([i for i, k in kind.items() if k == "post"] or [0])
for a in sys.argv[1:]:
    if a == "new":
        want |= {i for i, k in kind.items() if k == "service" and i > last_post}
    else:
        want.add(int(a))
tok = P.read_token()
for i in sorted(want):
    if kind.get(i) != "service":
        P.log("پیام %d پیام سرویس نیست یا دیده نشد (%s)؛ پاک نشد." % (i, kind.get(i, "ناپیدا")))
        continue
    try:
        P.api(tok, "deleteMessage", {"chat_id": P.CHANNEL, "message_id": i})
        P.log("پیام سرویس %d پاک شد." % i)
    except RuntimeError as e:
        P.log("پیام سرویس %d پاک نشد: %s" % (i, e))
