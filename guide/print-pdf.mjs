// Print the guide HTML to PDF with headless Chromium (same engine as screenshots).
import { chromium } from 'playwright';
const html = process.argv[2], pdf = process.argv[3];
const browser = await chromium.launch({ args: ['--no-sandbox', '--disable-dev-shm-usage'] });
const page = await browser.newPage();
await page.goto('file://' + html, { waitUntil: 'networkidle', timeout: 120000 });
await page.pdf({ path: pdf, format: 'A4', printBackground: true, margin: { top: '12mm', bottom: '12mm', left: '10mm', right: '10mm' } });
await browser.close();
console.log('pdf written', pdf);
