# -*- coding: utf-8 -*-
"""تنظیم یک‌باره‌ی کانال با ربات: عنوان، توضیحات (بیو) و عکس کانال.
ربات باید در کانال اجازه‌ی Change Channel Info داشته باشد.
اجرا: python setup_channel.py   (یا setup-channel.bat)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publish as P

TITLE = "خونه‌نو | دکوراسیون آشپزخانه، حمام و سرویس بهداشتی"
DESCRIPTION = ("ایده و راهنمای روزانه برای دکوراسیون، بازسازی و نگهداری آشپزخانه، حمام و سرویس بهداشتی: "
               "اندازه‌ی درست، انتخاب روشویی، آینه، شیرآلات و سینک. از تیم بانویت 👇 banovit.com")
PHOTO = os.path.join(P.ROOT, "images", "channel-photo.jpg")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
tok = P.read_token()
steps = [("عنوان", "setChatTitle", {"chat_id": P.CHANNEL, "title": TITLE}, None),
         ("بیو", "setChatDescription", {"chat_id": P.CHANNEL, "description": DESCRIPTION}, None),
         ("عکس", "setChatPhoto", {"chat_id": P.CHANNEL}, {"photo": PHOTO})]
for name, method, params, files in steps:
    try:
        P.api(tok, method, params, files)
        P.log("تنظیم کانال: %s انجام شد." % name)
    except RuntimeError as e:
        msg = str(e)
        if "not modified" in msg:
            P.log("تنظیم کانال: %s از قبل همین بود." % name)
        else:
            P.log("تنظیم کانال: %s انجام نشد: %s" % (name, msg))
