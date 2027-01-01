# molido-releases
Molido Store Windows installer releases and auto-update feed. Source code is private.

## دانلود
صفحه دانلود مولیدو فروشگاه و رستوران:
https://hidooch980.github.io/molido-releases/

## ساختار مخزن
- `docs/` — صفحه دانلود، اپ‌های PWA (مشتری، همراه، مدیر، فروشنده)، راهنمای فارسی و فیدهای آپدیت
- `.github/workflows/` — انتشار خودکار نصاب ویندوز، نسخه ویندوز ۷، اندروید، PWA و راهنما از سورس خصوصی
- `guide/` — اسکریپت‌های ساخت راهنمای فارسی از اسکرین‌شات‌های واقعی برنامه
- `smart-installer/` — نصاب هوشمند که نسخه مناسب ویندوز را از روی مانیفست دانلود و SHA256 را بررسی می‌کند
- `molido-installer-manifest.json` — مانیفست نسخه فعلی نصاب (لینک، اندازه و هش)

سورس اصلی برنامه خصوصی است؛ این مخزن فقط انتشار و به‌روزرسانی است.
جزئیات انتشار خودکار در `AUTOMATION-fa.md`.
