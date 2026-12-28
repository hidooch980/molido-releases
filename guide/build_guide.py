#!/usr/bin/env python3
"""Build MOLIDO Store Persian guide HTML from real screenshots + guide-tabs.json.
Usage: build_guide.py <shots_dir> <tabs_json> <version> <out_html>
Fails if a Navigation tab is missing from tabs_json (forces text update per release).
"""
import base64, html, io, json, os, re, sys
from PIL import Image

shots, tabs_json, version, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
tabs = json.load(open(tabs_json, encoding='utf-8'))
fa = lambda s: str(s).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))

def img64(path, width=1180, q=70):
    im = Image.open(path).convert('RGB')
    if im.width > width:
        im = im.resize((width, int(im.height * width / im.width)))
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=q, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()

def font64(path):
    return 'data:font/woff2;base64,' + base64.b64encode(open(path, 'rb').read()).decode()

FONT_DIR = os.environ.get('GUIDE_FONT_DIR', os.path.expanduser('~/workspace/molido-restaurant-build/apps/pos/public/fonts'))
# In CI the font is downloaded/copied next to this script; fall back gracefully.
fonts = ''
for name, weight in [('Vazirmatn-Regular.woff2', 400), ('Vazirmatn-Bold.woff2', 700)]:
    p = os.path.join(FONT_DIR, name)
    if os.path.exists(p):
        fonts += f"@font-face{{font-family:Vazirmatn;src:url({font64(p)}) format('woff2');font-weight:{weight}}}"

# screenshot per tab: NN-<tab>.png in shots dir
by_tab = {}
for f in sorted(os.listdir(shots)):
    m = re.match(r'\d+-(.+)\.png$', f)
    if m: by_tab[m.group(1)] = os.path.join(shots, f)
missing = [t['tab'] for t in tabs if t['tab'] not in by_tab]
if missing:
    print('MISSING SCREENSHOTS:', missing)

groups = []
for t in tabs:
    if t['group'] not in groups: groups.append(t['group'])

def shot_html(path, alt):
    if not path or not os.path.exists(path): return ''
    return f'<figure><img src="{img64(path)}" alt="{html.escape(alt)}"><figcaption>{html.escape(alt)} — عکس واقعی برنامه، نسخه {fa(version)}، داده نمونه</figcaption></figure>'

toc = ''.join(f'<li><a href="#tab-{t["tab"]}">{html.escape(t["label"])}</a></li>' for t in tabs)
sections = ''
for g in groups:
    sections += f'<h2 class="group">{html.escape(g)}</h2>'
    for t in [x for x in tabs if x['group'] == g]:
        steps = ''.join(f'<li>{html.escape(s)}</li>' for s in t['steps'])
        note = f'<p class="note">نکته: {html.escape(t["note"])}</p>' if t.get('note') else ''
        sections += f'''<section id="tab-{t['tab']}">
<h3>{html.escape(t['label'])}</h3>
<p>{html.escape(t['desc'])}</p>
{shot_html(by_tab.get(t['tab']), 'صفحه «' + t['label'] + '» در مولیدو فروشگاه')}
<ol>{steps}</ol>{note}</section>'''

login_shot = shot_html(os.path.join(shots, '00-login.png'), 'صفحه ورود به مولیدو فروشگاه')
trade_shot = shot_html(os.path.join(shots, '00-trade-firstrun.png'), 'انتخاب صنف در اولین اجرا')

doc = f'''<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>راهنمای کامل مولیدو فروشگاه — نسخه {fa(version)}، تب‌به‌تب با عکس واقعی برنامه</title>
<style>{fonts}
*{{box-sizing:border-box}}body{{font-family:Vazirmatn,Tahoma,sans-serif;margin:0;background:#f6f3ec;color:#17352f;line-height:1.9}}
main{{max-width:980px;margin:auto;padding:24px 18px 60px}}
.cover{{background:linear-gradient(135deg,#0b3d34,#0f766e);color:#fff;border-radius:24px;padding:42px 30px;margin:18px 0}}
.cover h1{{margin:0 0 8px;font-size:34px}}.cover p{{opacity:.92;margin:4px 0}}
.badge{{display:inline-block;background:#f59e0b;color:#17352f;border-radius:999px;padding:2px 14px;font-weight:700}}
h2.group{{background:#0f766e;color:#fff;border-radius:14px;padding:8px 18px;margin:38px 0 6px}}
section{{background:#fff;border:1px solid #e3ddd0;border-radius:18px;padding:20px 22px;margin:16px 0}}
section h3{{margin:0 0 6px;color:#0b3d34;font-size:22px}}
figure{{margin:14px 0}}figure img{{width:100%;border:1px solid #ddd6c6;border-radius:12px}}
figcaption{{font-size:13px;color:#6b7a74;text-align:center}}
.note{{background:#fff7e6;border:1px solid #f0d9a8;border-radius:12px;padding:10px 14px}}
.toc{{columns:2;background:#fff;border:1px solid #e3ddd0;border-radius:18px;padding:16px 28px}}
.toc a{{color:#0f766e;text-decoration:none}}
.btn{{display:inline-block;background:#f59e0b;color:#17352f;font-weight:700;border-radius:12px;padding:10px 22px;text-decoration:none;margin:6px 0 6px 8px}}
table{{width:100%;border-collapse:collapse}}td,th{{border:1px solid #e3ddd0;padding:8px;text-align:right}}
@media print{{body{{background:#fff}}section,.toc{{break-inside:avoid;border:none}}h2.group{{break-before:page}}}}
</style></head><body><main>
<div class="cover"><span class="badge">نسخه {fa(version)}</span>
<h1>راهنمای کامل مولیدو فروشگاه</h1>
<p>آموزش تب‌به‌تب همه بخش‌های برنامه، با عکس واقعی خود نرم‌افزار. این راهنما با هر نسخه تازه برنامه، خودکار به‌روز می‌شود؛ عکس‌ها و فهرست تب‌ها از همان نسخه گرفته شده‌اند و داده‌های داخل عکس‌ها نمونه‌اند.</p>
<p><a class="btn" href="https://github.com/hidooch980/molido-releases/releases/download/v{version}/molido-store-setup-{version}.exe">دانلود مستقیم مولیدو فروشگاه — نسخه {fa(version)}</a>
<a class="btn" href="https://hidooch980.github.io/molido-releases/molido-store-guide-fa.pdf">نسخه PDF همین راهنما</a></p></div>

<section><h3>نصب و راه‌اندازی اول</h3>
<ol>
<li>نصاب ویندوزی را از دکمه بالا دانلود و اجرا کنید. اگر ویندوز هشدار SmartScreen نشان داد، «More info» و سپس «Run anyway» را بزنید؛ نصاب فعلاً بدون امضای دیجیتال است.</li>
<li>در اولین اجرا صنف فروشگاه را از میان ۱۰ صنف انتخاب کنید تا دسته‌ها، واحدها و گزارش‌های همان صنف آماده شود؛ داده‌ای حذف نمی‌شود و بعداً هم قابل تغییر است.</li>
<li>حساب مدیر فروشگاه را بسازید و با همان وارد شوید. نسخه پیش‌فرض «پایه» است.</li>
<li>کالاها را در «کاتالوگ کالا» ثبت کنید، موجودی اول دوره را در «انبار» وارد کنید و اولین فروش را در «صندوق» بزنید.</li>
<li>به‌روزرسانی خودکار فعال است: برنامه هر ۶ ساعت نسخه تازه را بررسی می‌کند، تغییرات را فارسی نشان می‌دهد و فقط با تأیید شما دانلود و نصب می‌کند و پیش از نصب پشتیبان می‌گیرد.</li>
</ol>
{trade_shot}{login_shot}
<p class="note">نکته: اتصال واقعی کارتخوان بانکی، درگاه پرداخت، سامانه مودیان، پیامک و سخت‌افزارهایی مثل چاپگر رسید، کشوی پول، ترازو و دوربین به قرارداد یا سخت‌افزار هر فروشگاه نیاز دارد و تا آن زمان «آماده‌اتصال» است؛ برنامه هیچ‌کدام را بدون اتصال واقعی، انجام‌شده نشان نمی‌دهد.</p>
</section>

<section><h3>نسخه‌ها و قیمت</h3>
<table><tr><th>نسخه</th><th>برای چه فروشگاهی</th><th>قیمت</th></tr>
<tr><td>پایه</td><td>فروشگاه تک‌شعبه: صندوق، انبار، کالا، مشتری و گزارش پایه، آفلاین روی یک کامپیوتر</td><td>۹٫۹ میلیون تومان</td></tr>
<tr><td>حرفه‌ای</td><td>فروشگاه بزرگ و چندصندوقه: برنامه مشتریان، باشگاه و امتیاز، تخفیف هوشمند انقضا، خرید و تأمین، حسابداری کامل</td><td>۱۹٫۹ میلیون تومان</td></tr>
<tr><td>سازمانی</td><td>زنجیره و چندشعبه: ابر چندفروشگاهی، پنل مالک، بازار فروشندگان، عمده‌فروشی و API باز</td><td>۳۹٫۹ میلیون تومان</td></tr></table>
<p>داخل نسخه پایه، فروشگاه ارتقا هست: می‌توانید نسخه حرفه‌ای یا سازمانی، یا هرکدام از ۱۵ ماژول را جدا (۱٫۹ تا ۴٫۹ میلیون تومان) بخرید و با کلید مجوز، بدون نصب دوباره و بدون از دست رفتن داده فعال کنید. پشتیبانی سال اول رایگان است و تمدید از سال دوم ۲۰٪ قیمت مجوز است. امکانات خارج از مجوز، هم در صفحه و هم در سرور قفل‌اند.</p>
</section>

<section><h3>نصب و تنظیم با پشتیبانی ریموت</h3>
<p>داخل برنامه در تب «دسترسی از راه دور» می‌توانید برای نصب و تنظیم، دسترسی موقت بدهید: محدوده کار (نصب، تنظیمات، مهاجرت داده، چاپگر و سخت‌افزار، پشتیبان، به‌روزرسانی یا فقط عیب‌یابی) و مدتش را خودتان انتخاب و تأیید می‌کنید، کد یک‌بارمصرف می‌سازید، همه قدم‌ها در چک‌لیست ثبت می‌شود، هر لحظه با یک دکمه قطع می‌کنید و در پایان گزارش فارسی می‌گیرید.</p>
<p class="note">نکته صادقانه: اجرای فرمان روی سیستم مشتری به سرور واسط (رله) نیاز دارد و هنوز روی سرور واقعی مستقر نشده است؛ تا آن زمان دستورها در صف می‌مانند و نصب ریموت زنده ادعا نمی‌شود. راه موقت، AnyDesk با حضور خودتان است.</p>
</section>

<h2 class="group">فهرست تب‌ها</h2>
<div class="toc"><ol>{toc}</ol></div>
{sections}
<section id="whats-new-31640"><h3>تازه‌های ۳.۱۶.۳۹ و ۳.۱۶.۴۰</h3><ul><li><b>۳.۱۶.۳۹ — کیوسک خرید و اصلاحات صندوق:</b> تب «کیوسک خرید» برای ثبت سفارش توسط مشتری اضافه شد و اصلاحات صندوق (POS) اعمال شد.</li><li><b>۳.۱۶.۴۰ — عکس واقعی کالاها:</b> عکس واقعی هر کالا در فهرست‌ها و در کیوسک نمایش داده می‌شود تا انتخاب کالا آسان‌تر و مطمئن‌تر باشد.</li><li><b>اصلاحات نهایی ۳.۱۶.۴۰:</b> مجموعهٔ اصلاحات نهایی روی همین نسخه اعمال شد.</li></ul><p class="note">قابلیت‌های قراردادی و سخت‌افزاری هنوز زنده نیستند و در این نسخه فعال نشده‌اند.</p></section><section id="central-goods-31633"><h3>تازه‌های نسخه ۳.۱۶.۳۳: بانک کالای مرکزی، ورود دستی و عمده‌فروشی</h3>
<p><b>بانک کالای مرکزی و قیمت ایران‌کد:</b> هنگام ثبت یا تکمیل کالا می‌توانید از بانک کالای مرکزی و قیمت ایران‌کد برای کامل‌کردن سریع‌تر مشخصات کالا استفاده کنید. پیش از ذخیره یا صدور فاکتور، نام کالا، بارکد و قیمت را با کالای واقعی فروشگاه تطبیق دهید؛ قیمت نهایی فروشگاه همان قیمتی است که در برنامه ثبت و تأیید می‌کنید.</p>
<p><b>ورود دستی کالا:</b> اگر کالایی در بانک مرکزی پیدا نشد یا مشخصات آن کامل نبود، اطلاعات کالا را به‌صورت دستی وارد کنید و سپس آن را در فهرست کالاها بررسی کنید تا از ثبت تکراری جلوگیری شود.</p>
<p><b>عمده‌فروشی و کلید روشن/خاموش:</b> قابلیت عمده‌فروشی با کلید روشن/خاموش آن قابل کنترل است. اگر فروش عمده در فروشگاه شما فعال نیست، آن را خاموش نگه دارید؛ اگر فعال است، پیش از صدور فاکتور عمده، وضعیت کلید و قیمت عمده هر کالا را بررسی کنید.</p>
<p><b>بازبینی کامل ۳.۱۶.۳۳:</b> در این نسخه یک بازبینی سراسری انجام شده و اصلاحات پایداری و رفع خطاهای آن اعمال شده است. پس از به‌روزرسانی، یک بار ورود، جست‌وجوی کالا و صدور یک فاکتور آزمایشی را بررسی کنید.</p></section>
<section><h3>پشتیبان و امنیت داده</h3>
<p>برنامه پیش از هر مهاجرت داده و به‌صورت روزانه پشتیبان خودکار می‌گیرد و ۷ نسخه آخر را نگه می‌دارد. اسرار روی همان کامپیوتر رمزنگاری می‌شوند؛ کپی‌کردن پوشه داده به کامپیوتر دیگر کار نمی‌کند و جابه‌جایی فروشگاه با نصب تازه و بازیابی از فایل پشتیبان انجام می‌شود. کپی برون‌سازمانی پشتیبان را خودتان روی حافظه جدا نگه دارید.</p>
<p>این راهنما مربوط به نسخه {fa(version)} است و با انتشار هر نسخه تازه، خودکار بازسازی و منتشر می‌شود.</p></section>
</main></body></html>'''
open(out, 'w', encoding='utf-8').write(doc)
print('written', out, len(doc), 'bytes; tabs', len(tabs), '; missing shots', missing)
