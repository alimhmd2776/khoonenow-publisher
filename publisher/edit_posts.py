# -*- coding: utf-8 -*-
"""پست‌های منتشرشده را با کارت و متن فعلی تقویم ویرایش می‌کند (editMessageMedia).
اجرا: python edit_posts.py 1405-09-17-a 1405-09-17-b ..."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publish as P

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
tok = P.read_token()
posts = {p["id"]: p for p in P.parse_calendar()}
for pid in sys.argv[1:]:
    p = posts[pid]
    m = re.search(r"t\.me/khoonenow/(\d+)", p["status"])
    if not m:
        P.log("%s منتشر نشده؛ ویرایش لازم نیست." % pid); continue
    imgs = P.images_for(pid)
    if not imgs:
        P.log("%s عکس ندارد؛ رد شد." % pid); continue
    media = {"type": "photo", "media": "attach://img", "caption": P.to_html(p["body"]), "parse_mode": "HTML"}
    try:
        P.api(tok, "editMessageMedia", {"chat_id": P.CHANNEL, "message_id": m.group(1),
                                         "media": json.dumps(media, ensure_ascii=False)}, files={"img": imgs[0]})
        P.log("%s ویرایش شد (پیام %s)." % (pid, m.group(1)))
    except RuntimeError as e:
        P.log("%s ویرایش نشد: %s" % (pid, e))
