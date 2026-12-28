// Capture real screenshots of every MOLIDO Store tab for the Persian guide.
// Runs in the auto-release workflow against the freshly built source with a
// seeded disposable database (sample data only). Fails the release guide job
// if a Navigation tab has no guide text yet, so text is updated with the
// version that adds the tab. Source stays private; only screenshots and the
// guide are published.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';

const BASE = process.env.GUIDE_BASE_URL || 'http://127.0.0.1:3302/';
const SOURCE = process.env.GUIDE_SOURCE_DIR || 'source';
const OUT = process.env.GUIDE_SHOTS_DIR || 'guide-shots';
fs.mkdirSync(OUT, { recursive: true });

const seed = fs.readFileSync(path.join(SOURCE, 'apps/api/prisma/seed.ts'), 'utf8');
const pw = seed.match(/DEV_PASSWORD\s*=\s*'([^']+)'/)?.[1];
if (!pw) throw new Error('seed dev password not found');
const navSrc = fs.readFileSync(path.join(SOURCE, 'apps/web/src/Navigation.tsx'), 'utf8');
const tabs = [...navSrc.matchAll(/\{tab:'([^']+)',label:'([^']+)'/g)].map(m => ({ tab: m[1], label: m[2] }));
const guideTabs = JSON.parse(fs.readFileSync(new URL('./guide-tabs.json', import.meta.url), 'utf8'));
const known = new Set(guideTabs.map(t => t.tab));
const unknown = tabs.filter(t => !known.has(t.tab));
if (unknown.length) throw new Error('Guide text missing for new tabs: ' + unknown.map(t => t.tab).join(', ') + ' — add them to guide/guide-tabs.json in the same release.');
console.log('tabs', tabs.length);

let browser, page;
async function launch() {
  browser = await chromium.launch({ args: ['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu'] });
  page = await browser.newPage({ viewport: { width: 1440, height: 1050 }, reducedMotion: 'reduce', serviceWorkers: 'block' });
  await page.addInitScript(() => { try { localStorage.setItem('molido.retail-theme', 'soft'); localStorage.setItem('molido.hardwareSetup.done.v1', '1'); } catch {} });
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForSelector('#email', { timeout: 90000 });
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(OUT, '00-login.png') });
  if (await page.locator('#org').count()) await page.fill('#org', 'molido-demo');
  await page.fill('#email', 'owner@molido.dev');
  await page.fill('#password', pw);
  await page.click('form button.primary');
  await page.waitForTimeout(2500);
  const bb = page.locator('button').filter({ hasText: /BR-01/ }).first();
  if (await bb.count() && await bb.isVisible().catch(() => false)) { await bb.click(); await page.waitForTimeout(1200); }
  const later = page.getByRole('button', { name: /بعداً انتخاب می‌کنم/ }).first();
  if (await later.count() && await later.isVisible().catch(() => false)) {
    await page.screenshot({ path: path.join(OUT, '00-trade-firstrun.png') });
    await later.click(); await page.waitForTimeout(800);
  }
}
async function setWholesale(on) {
  // 3.16.41: wholesale toggle lives in Settings, not the top bar.
  for (let attempt = 0; attempt < 3; attempt++) {
    const changed = await page.evaluate((want) => {
      const b = document.querySelector("button.wholesale-toggle");
      if (b == null) return "missing";
      if ((b.getAttribute("aria-checked") === "true") === want) return "already";
      b.click(); return "clicked";
    }, on);
    if (changed === "missing") {
      let opened = false;
      for (let menu = -1; menu < 8; menu++) {
        if (opened) break;
        opened = await page.evaluate(({ label, menu }) => {
          const find = () => [...document.querySelectorAll("button")].find((x) => x.getAttribute("aria-label") === label) || [...document.querySelectorAll("nav button, aside button, button")].find((x) => x.innerText.trim() === label);
          let b = find();
          if (b == null && menu >= 0) { const menus = [...document.querySelectorAll("button.topnav-menu")]; if (menus[menu]) menus[menu].click(); b = find(); }
          if (b == null) return false;
          b.scrollIntoView({ block: "center" }); b.click(); return true;
        }, { label: "تنظیمات", menu });
        if (opened === false) await page.waitForTimeout(350);
      }
      console.log("wholesale settings nav", opened);
      await page.waitForTimeout(1300);
      continue;
    }
    console.log("wholesale", on ? "on" : "off", changed);
    if (changed === "clicked") await page.waitForTimeout(1500);
    return;
  }
  console.log("wholesale", on ? "on" : "off", "missing");
}
await launch();
const results = [];
for (const [i, t] of tabs.entries()) {
  const name = `${String(i + 1).padStart(2, '0')}-${t.tab}.png`;
  let done = false;
  for (let attempt = 0; attempt < 2 && !done; attempt++) {
    try {
      // 2.20 top dropdown navigation: tab buttons render only while their
      // section dropdown is open, so open each topnav menu until the tab
      // button (matched by aria-label) appears, then click it.
      if (t.tab === 'wave11' || t.tab === 'wave18') await setWholesale(true);
      let clicked = false;
      for (let menu = -1; menu < 8 && !clicked; menu++) {
        clicked = await page.evaluate(({ label, menu }) => {
          const find = () => [...document.querySelectorAll('button')].find(x => x.getAttribute('aria-label') === label)
            || [...document.querySelectorAll('nav button, aside button, button')].find(x => x.innerText.trim() === label);
          let b = find();
          if (!b && menu >= 0) {
            const menus = [...document.querySelectorAll('button.topnav-menu')];
            if (menus[menu]) menus[menu].click();
            b = find();
          }
          if (!b) return false;
          b.scrollIntoView({ block: 'center' }); b.click(); return true;
        }, { label: t.label, menu });
        if (!clicked) await page.waitForTimeout(350);
      }
      if (!clicked) throw new Error('nav button not found');
      await page.waitForTimeout(1300);
      const later = page.getByRole('button', { name: /بعداً انتخاب می‌کنم/ }).first();
      if (await later.count() && await later.isVisible().catch(() => false)) { await later.click(); await page.waitForTimeout(500); }
      const hw = page.getByRole('button', { name: /بعداً انجام می‌دهم/ }).first();
      if (await hw.count() && await hw.isVisible().catch(() => false)) { await hw.click(); await page.waitForTimeout(500); }
      await page.evaluate(() => { window.scrollTo(0, 0); document.querySelectorAll('main, .content, .page').forEach((el) => { el.scrollTop = 0; }); });
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, name), timeout: 20000, animations: 'disabled' });
      results.push({ ...t, file: name }); done = true; if (t.tab === 'wave18') await setWholesale(false); console.log('OK', t.tab);
    } catch (e) {
      console.log('ERR', t.tab, attempt, String(e).slice(0, 140));
      if (attempt === 0) { try { await browser.close(); } catch {} await launch(); }
    }
  }
  if (!done) results.push({ ...t, file: null });
}
fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(results, null, 2));
try { await browser.close(); } catch {}
const ok = results.filter(r => r.file).length;
console.log('captured', ok, '/', results.length);
if (ok < results.length) throw new Error('Some tab screenshots failed: ' + results.filter(r => !r.file).map(r => r.tab).join(', '));
