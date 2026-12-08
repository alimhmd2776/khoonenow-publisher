import sys
from PIL import Image, ImageDraw, ImageFont
import os
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','Vazirmatn-')
W=1080
BG=(250,246,239); INK=(38,50,56); ACC=(0,121,107); SUB=(96,110,116)
def font(w,s): return ImageFont.truetype(F+w+'.ttf',s,layout_engine=ImageFont.Layout.RAQM)
def wrap(d,text,f,maxw):
    lines=[];cur=''
    for w in text.split(' '):
        t=(cur+' '+w).strip()
        if d.textlength(t,font=f,direction='rtl')<=maxw: cur=t
        else: lines.append(cur);cur=w
    lines.append(cur);return lines
def card(path,emoji_label,title,sub,tag):
    im=Image.new('RGB',(W,W),BG);d=ImageDraw.Draw(im)
    d.rectangle([0,0,W,18],fill=ACC)
    ft=font('Bold',78);fs=font('Regular',44);fl=font('Medium',38);ff=font('Bold',40)
    # tag pill
    tw=d.textlength(tag,font=fl,direction='rtl')
    d.rounded_rectangle([W-90-tw-50,110,W-90,180],radius=35,fill=ACC)
    d.text((W-90-25,145),tag,font=fl,fill='white',anchor='rm',direction='rtl')
    y=260
    for l in wrap(d,title,ft,W-180):
        d.text((W-90,y),l,font=ft,fill=INK,anchor='ra',direction='rtl');y+=112
    y+=30
    for l in wrap(d,sub,fs,W-180):
        d.text((W-90,y),l,font=fs,fill=SUB,anchor='ra',direction='rtl');y+=72
    if emoji_label:
        d.text((90,y+20 if y<800 else 820),emoji_label,font=font('Bold',140),fill=(0,121,107),anchor='la',direction='rtl')
    d.line([90,940,W-90,940],fill=(220,212,200),width=3)
    d.text((W-90,985),'خونه‌نو با بانویت',font=ff,fill=ACC,anchor='rm',direction='rtl')
    d.text((90,985),'@khoonenow',font=fl,fill=SUB,anchor='lm')
    im.save(path,quality=92)
out=sys.argv[1]
C=[
('1405-09-21-a','','به خونه‌نو خوش اومدی','هر شب یه نکته‌ی کاربردی برای سرویس بهداشتی و آشپزخونه: انتخاب، نگهداری و دکور','معرفی'),
('1405-09-21-b','۶۰؟ ۸۰؟','روشویی کابینتی چند سانت؟','قبل از خرید این ۴ تا رو با متر اندازه بگیر','راهنمای خرید'),
('1405-09-21-c','','رسوب فلاش‌تانک در ۴ قدم','بدون وایتکس و جوهر نمک؛ با اسفنج، سرکه و برس نرم','نگهداری'),
('1405-09-22-1','۱','آینه‌ی بزرگ','عمق فضا رو دو برابر نشون می‌ده','دستشویی کوچیک، بزرگ‌تر'),
('1405-09-22-2','۲','روشویی و توالت وال‌هنگ','کف که دیده بشه، اتاق بازتر به نظر میاد','دستشویی کوچیک، بزرگ‌تر'),
('1405-09-22-3','۳','رنگ روشن، طرح آروم','دیوار و کف روشن با کمترین شلوغی','دستشویی کوچیک، بزرگ‌تر'),
('1405-09-22-4','۴','نور کافی','آینه‌ی بک‌لایت یا چراغ سقفی قوی؛ بدون گوشه‌ی تاریک','دستشویی کوچیک، بزرگ‌تر'),
('1405-09-22-5','۵','دوردوشی شیشه‌ای','شیشه‌ی شفاف به‌جای پرده، فضا رو یکپارچه نشون می‌ده','دستشویی کوچیک، بزرگ‌تر'),
('1405-09-23','','پشه‌های ریز سینک از کجا میان؟','خونه‌شون معمولاً لایه‌ی لزج داخل لوله‌ست، نه روی سینک','نگهداری'),
('1405-09-25','','آفتابی، نچرال یا مهتابی؟','کدوم نور برای آینه‌ی سرویس تو بهتره','راهنمای خرید'),
('1405-09-27','','آشپزخونه‌ی آماده‌ی یلدا','۳ کار ۱۵ دقیقه‌ای قبل از اومدن مهمون‌ها','دکور'),
]
for c in C: card(f'{out}/{c[0]}.jpg',c[1],c[2],c[3],c[4])
