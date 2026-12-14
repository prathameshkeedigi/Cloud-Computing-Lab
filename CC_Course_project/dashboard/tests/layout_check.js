// R7 layout check: opens the running dashboard in headless Chrome at two screen sizes and fails on
// (a) horizontal page overflow, (b) overlapping text boxes, (c) text cut off inside our own HTML.
// Saves full-page screenshots for inspection.
// Needs: npm package puppeteer-core, and the dashboard running (streamlit run app.py --server.port 8599).
// Run:   node tests/layout_check.js [url] [outdir]
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const path = require("path");

const APP_URL = process.argv[2] || "http://localhost:8599";
const OUT = process.argv[3] || path.join(__dirname, "screens");
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const SIZES = [[1366, 768], [1920, 1080]];
const STEPS = 14; // move the replay forward so the queue and started lists are populated

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function settle(page) {
  // wait until Streamlit has finished running the script (no "Running..." status) and charts are drawn
  await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"]'), { timeout: 120000 })
    .catch(() => {});
  await sleep(1500);
}

async function audit(page) {
  return page.evaluate(() => {
    const issues = [];
    const de = document.documentElement;
    if (de.scrollWidth > window.innerWidth + 1) issues.push(`page overflows horizontally: ${de.scrollWidth} > ${window.innerWidth}`);
    const main = document.querySelector('[data-testid="stMainBlockContainer"]') || document.body;
    const visible = (el) => {
      const s = getComputedStyle(el);
      if (s.visibility === "hidden" || s.display === "none" || +s.opacity === 0) return false;
      let p = el;
      while (p) { if (p.getAttribute && p.getAttribute("role") === "tabpanel" && p.hidden) return false; p = p.parentElement; }
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    };
    // text leaves = elements with their own non-blank text node
    const leaves = [];
    for (const el of main.querySelectorAll("*")) {
      if (["SCRIPT", "STYLE", "svg", "canvas"].includes(el.tagName)) continue;
      if (el.closest("svg") || el.closest('[data-testid="stDataFrame"]') || el.closest('[data-testid="stVegaLiteChart"]')) continue;
      const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      if (own && visible(el)) leaves.push(el);
    }
    // drop text scrolled out of view inside a scroll box (it is clipped, not overlapping)
    const shown = (el) => {
      const box = el.closest(".queue, .started");
      if (!box) return true;
      const r = el.getBoundingClientRect(), b = box.getBoundingClientRect();
      return r.top >= b.top - 1 && r.bottom <= b.bottom + 1;
    };
    for (let i = leaves.length - 1; i >= 0; i--) if (!shown(leaves[i])) leaves.splice(i, 1);
    const rects = leaves.map((el) => {
      const rg = document.createRange(); rg.selectNodeContents(el);
      return rg.getBoundingClientRect();
    });
    for (let i = 0; i < leaves.length; i++) {
      for (let j = i + 1; j < leaves.length; j++) {
        const a = leaves[i], b = leaves[j];
        if (a.contains(b) || b.contains(a)) continue;
        const r = rects[i], q = rects[j];
        const w = Math.min(r.right, q.right) - Math.max(r.left, q.left);
        const h = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top);
        if (w > 2 && h > 2) issues.push(`overlap: "${a.textContent.trim().slice(0, 40)}" / "${b.textContent.trim().slice(0, 40)}"`);
      }
    }
    // our own HTML: no clipped text
    for (const el of main.querySelectorAll(".kpi .val, .kpi .sub, .kpi .lab, .region-sub, .region-name, .job-name, .job-meta, .badge, .panel-head span, .chip, .sec span")) {
      if (!visible(el)) continue;
      if (el.scrollWidth > el.clientWidth + 1) issues.push(`text cut off: "${el.textContent.trim().slice(0, 50)}" (${el.scrollWidth} > ${el.clientWidth})`);
    }
    // boxes inside a card must stay inside it
    for (const card of main.querySelectorAll(".kpi, .region, .panel")) {
      if (!visible(card)) continue;
      const c = card.getBoundingClientRect();
      for (const ch of card.querySelectorAll("*")) {
        if (!visible(ch) || ch.closest(".queue, .started")) continue;
        const r = ch.getBoundingClientRect();
        if (r.left < c.left - 1 || r.right > c.right + 1) issues.push(`box escapes card: "${ch.textContent.trim().slice(0, 40)}"`);
      }
    }
    return { issues, leaves: leaves.length };
  });
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-first-run"] });
  let failed = 0;
  const external = new Set();
  const RUNS = [["default", APP_URL], ["busy", APP_URL + "/?start=2024-12-22&days=1"]];
  for (const [tag, url] of RUNS) for (const [w, h] of SIZES) {
    const page = await browser.newPage();
    await page.setViewport({ width: w, height: h });
    page.on("request", (r) => { const u = new URL(r.url()); if (!["localhost", "127.0.0.1"].includes(u.hostname) && u.protocol.startsWith("http")) external.add(u.hostname); });
    await page.goto(url, { waitUntil: "networkidle2", timeout: 180000 });
    await page.waitForSelector(".regions", { timeout: 180000 });
    await settle(page);
    for (let i = 0; i < STEPS; i++) {
      const btn = await page.$(".st-key-fwd button");
      await btn.click();
      await sleep(350);
    }
    await settle(page);
    const views = [["live", null], ["evidence", "Evidence"], ["rules", "Simulation rules"]];
    for (const [name, tab] of views) {
      if (tab) {
        const tabs = await page.$$('button[role="tab"]');
        for (const t of tabs) { if ((await t.evaluate((e) => e.textContent)).includes(tab)) await t.click(); }
        await settle(page);
      }
      const res = await audit(page);
      const file = path.join(OUT, `${tag}_${name}_${w}x${h}.png`);
      const full = await page.evaluate(() => {
        const m = document.querySelector('[data-testid="stMain"]') || document.scrollingElement;
        return Math.ceil(m.scrollHeight + 40);
      });
      await page.setViewport({ width: w, height: Math.max(h, full) });
      await sleep(800);
      await page.screenshot({ path: file, fullPage: true });
      await page.setViewport({ width: w, height: h });
      await sleep(300);
      console.log(`${tag} ${name} ${w}x${h}: ${res.leaves} text boxes checked, ${res.issues.length} issues -> ${file}`);
      for (const s of [...new Set(res.issues)].slice(0, 25)) console.log("   " + s);
      failed += res.issues.length;
    }
    await page.close();
  }
  await browser.close();
  console.log(external.size ? `external requests: ${[...external].join(", ")}` : "external requests: none");
  if (external.size) failed++;
  process.exit(failed ? 1 : 0);
})();
