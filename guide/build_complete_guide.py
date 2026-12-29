import base64, html, io, os, re, sys
from pathlib import Path
import markdown
from PIL import Image

SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('guide-shots')
MD = Path('guide/guide-complete-3.16.62-fa.md')
OUT = Path('docs/molido-store-guide-fa.html')
MAP = {
 'my-molido-exact.png':'myMolido',
 'molido-2027-home-night-preview.png':'home','molido-2027-home-day-preview.png':'home','home-real-3.16.40.png':'home',
 'settings-hub-3.16.38.png':'displaySettings','menu-models-sheet.png':'displaySettings','frosted-glass-theme.png':'displaySettings','themes-new-3.16.37.png':'displaySettings',
 'molido-2027-kiosk-night-preview.png':'kiosk','molido-2027-kiosk-day-preview.png':'kiosk',
 'molido-2027-pos-night-preview.png':'till','molido-pos-mahak-white-night.png':'till','molido-pos-button-night.png':'till','molido-pos-button-day.png':'till','molido-pos-mahak-white-day.png':'till','molido-2027-pos-day-preview.png':'till','pos-real-3.16.40.png':'till',
 'molido-2027-invoice-night-preview.png':'sales','molido-2027-invoice-day-preview.png':'sales',
 'customer-shop-app-live.png':'shopPlus','seller-app-home-3.16.38.png':'commercePlus','customer-app-email-mo-connect.png':'shopPlus',
 'goods-persian-names.png':'catalog','iranian-goods-real-photos.png':'catalog','irancode-card.png':'catalog','foreign-lookup-card.png':'catalog','register-iranian-card.png':'catalog','register-foreign-card.png':'catalog',
 'android-companion-warehouse.png':'wave6Warehouse','purchase-invoice-freight.png':'purchasing','purchase-driver-delivery.png':'purchasing',
 'documents-design-3.16.37.png':'operationsPlus','label-designs-sheet.png':'operationsPlus','crm-erp-center-3.16.38.png':'crmErp',
 'business-type-wholesale-night-preview.png':'globalRetail','business-type-wholesale-day-preview.png':'globalRetail','apps-2027-preview.png':'myMolido',
}
files = [p for p in SHOTS.rglob('*') if p.suffix.lower() in ('.png','.jpg','.jpeg','.webp')]
by_name = {p.name: p for p in files}
by_tab = {}
for p in files:
    m = re.match(r'\d+-(.+)\.png$', p.name)
    if m: by_tab[m.group(1)] = p
print('shots', len(files), 'tabs', sorted(by_tab))
cache = {}
def data_uri(path):
    if path in cache: return cache[path]
    im = Image.open(path).convert('RGB')
    if im.width > 1280: im = im.resize((1280, int(im.height*1280/im.width)))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=80, optimize=True)
    uri = 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    cache[path] = uri; return uri
def resolve(name):
    base = os.path.basename(name)
    if base in by_name: return by_name[base], 'exact'
    tab = MAP.get(base)
    if tab and tab in by_tab: return by_tab[tab], 'tab:'+tab
    if 'home' in by_tab: return by_tab['home'], 'fallback:home'
    return (files[0] if files else None), 'fallback:first'
text = MD.read_text(encoding='utf-8')
count = [0]
def repl(m):
    alt, src = m.group(1), m.group(2).strip()
    if src.startswith('http') or src.startswith('data:'): return m.group(0)
    path, how = resolve(src); count[0] += 1
    print('photo', count[0], src, '->', path, how)
    if path is None: return m.group(0)
    return '<figure><img src="' + data_uri(path) + '" alt="' + html.escape(alt, quote=True) + '" loading="lazy"></figure>'
text2 = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', repl, text)
body = markdown.markdown(text2, extensions=['tables','toc','sane_lists'])
title_m = re.search(r'^#\s+(.+)$', text, re.M)
title = title_m.group(1).strip() if title_m else 'MOLIDO Store Guide 3.16.62'
css = 'body{font-family:Vazirmatn,Tahoma,sans-serif;max-width:980px;margin:0 auto;padding:24px;line-height:2;color:#1c2430;background:#f7f8fa}h1,h2,h3{line-height:1.6}img{max-width:100%;height:auto;border-radius:12px;border:1px solid #ddd}figure{margin:20px 0;text-align:center}figcaption{color:#555;font-size:.92em}table{border-collapse:collapse;width:100%;display:block;overflow-x:auto}td,th{border:1px solid #ccc;padding:6px 10px}code{direction:ltr;unicode-bidi:embed}pre{direction:ltr;text-align:left;overflow-x:auto;background:#111;color:#eee;padding:12px;border-radius:8px}blockquote{border-right:4px solid #0a7;padding:4px 14px;background:#eef8f3}@media print{body{background:#fff;max-width:none}figure{break-inside:avoid}}'
page = '<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>' + html.escape(title) + '</title><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css"><style>' + css + '</style></head><body><p><a href="molido-store-guide-fa.pdf">PDF</a> | 3.16.62</p>' + body + '</body></html>'
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page, encoding='utf-8')
print('wrote', OUT, len(page), 'photos', count[0])
assert count[0] == 34, count[0]
