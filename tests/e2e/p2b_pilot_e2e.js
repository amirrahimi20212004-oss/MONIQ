// P2-B single-observer pilot tool: browser end-to-end test on synthetic fixtures (driven by run_p2b_pilot_e2e.py).
const { chromium } = require("playwright");
const path = require("path"), fs = require("fs");
(async () => {
  const [tool, dir] = process.argv.slice(2);
  const fx = JSON.parse(fs.readFileSync(path.join(dir, "fixtures.json")));
  const browser = await chromium.launch();
  const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 1400, height: 950 } });
  const page = await context.newPage();
  const requests = [];
  page.on("request", r => { if (!/^(file|blob|data):/.test(r.url())) requests.push(r.url()); });
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  const R = {};
  await page.goto("file://" + tool);
  R.fontPx = await page.evaluate(() => parseFloat(getComputedStyle(document.body).fontSize));
  R.minButtonPx = await page.evaluate(() => Math.min(...[...document.querySelectorAll("button")].filter(b => b.offsetParent).map(b => b.getBoundingClientRect().height)));
  await page.click("#exportBtn");
  R.pidRefusal = await page.textContent("#msg");
  await page.fill("#pid", "P2B-H4RT7Q");
  // ---------------- Part 1
  await page.setInputFiles("#manifestFile", path.join(dir, "manifest.json"));
  await page.setInputFiles("#imageFiles", fx.images.map(f => path.join(dir, f)).concat([path.join(dir, fx.tampered)]));
  await page.waitForFunction(() => document.getElementById("msg").textContent.includes("checked"));
  R.status = await page.textContent("#msg");
  const cvEl = async () => page.$("#cv");
  const drag = async (b, w) => { const bb = await (await cvEl()).boundingBox(); const s = bb.width / w;
    await page.mouse.move(bb.x + b[0] * s, bb.y + b[1] * s); await page.mouse.down();
    await page.mouse.move(bb.x + b[2] * s, bb.y + b[3] * s, { steps: 5 }); await page.mouse.up(); };
  for (const [k, sl] of fx.phase1.entries()) {
    for (const [j, o] of sl.objects.entries()) {
      if (k === 0 && j === 0) { await page.click("#zoomIn"); await page.click("#zoomIn"); R.zoomLabel = await page.textContent("#zoomLbl");
        R.zoomCanvasWidth = (await (await cvEl()).boundingBox()).width; }
      await drag(o.box, sl.width);
      if (k === 0 && j === 0) await page.click("#zoomFit");
      await page.selectOption("#kind", o.kind);
      if (o.kind === "coco" || o.kind === "household") await page.selectOption("#valueSel", o.value);
      if (o.kind === "other") await page.fill("#valueText", o.value);
      for (const f of o.flags) await page.check(`[data-flag=${f}]`);
    }
    await page.selectOption("#scene", sl.scene);
    if (k === 0) await page.screenshot({ path: path.join(dir, "part1.png") });
    await page.click("#doneBtn");
  }
  R.pageTextPart1 = await page.evaluate(() => document.body.innerText);
  R.posText = await page.textContent("#pos");
  let dl = page.waitForEvent("download"); await page.click("#exportBtn"); await (await dl).saveAs(path.join(dir, "out_part1.json"));
  // ---------------- autosave and recovery after closing the page
  await page.reload();
  R.restoreVisible = await page.isVisible("#restoreBtn");
  await page.click("#restoreBtn");
  R.restoreMsg = await page.textContent("#msg");
  dl = page.waitForEvent("download"); await page.click("#exportBtn"); await (await dl).saveAs(path.join(dir, "out_part1_restored.json"));
  // ---------------- Part 2
  await page.click("#part2Btn");
  await page.setInputFiles("#manifestFile", path.join(dir, "manifest.json"));
  await page.setInputFiles("#imageFiles", fx.images.map(f => path.join(dir, f)));
  await page.waitForFunction(() => document.getElementById("msg").textContent.includes("checked"));
  const loadReview = async f => { const prev = await page.textContent("#msg");
    await page.setInputFiles("#reviewFile", path.join(dir, f));
    await page.waitForFunction(p => document.getElementById("msg").textContent !== p, prev);
    return page.textContent("#msg"); };
  R.modelInfoRefusal = await loadReview("review_with_model.json");
  R.tooEarlyRefusal = await loadReview("review_future.json");
  R.reviewMsg = await loadReview("review.json");
  for (const lab of fx.phase2) {
    if (lab.drawBox) await drag(lab.drawBox, lab.width);
    if (lab.key) await page.keyboard.press(lab.key); else await page.click(`button[data-cat=${lab.category}]`);
  }
  R.pageTextPart2 = await page.evaluate(() => document.body.innerText);
  await page.screenshot({ path: path.join(dir, "part2.png") });
  dl = page.waitForEvent("download"); await page.click("#exportBtn"); await (await dl).saveAs(path.join(dir, "out_part2.json"));
  // ---------------- active attack: in-page network attempts must be blocked by the CSP before transmission
  const blocked = [], answered = [];
  page.on("requestfailed", r => { if (!/^(file|blob|data):/.test(r.url())) blocked.push([r.url(), r.failure() && r.failure().errorText]); });
  page.on("response", r => { if (!/^(file|blob|data):/.test(r.url())) answered.push(r.url()); });
  const before = requests.length;
  await page.evaluate(async () => {
    try { await fetch("https://example.com/a"); } catch (e) {}
    try { const x = new XMLHttpRequest(); x.open("GET", "https://example.com/b"); x.send(); } catch (e) {}
    try { new WebSocket("wss://example.com/c"); } catch (e) {}
    const i = new Image(); i.src = "https://example.com/d.png";
    try { navigator.sendBeacon("https://example.com/e", "x"); } catch (e) {}
    await new Promise(r => setTimeout(r, 2500));
  });
  R.attack = { attempted_request_events: requests.slice(before), blocked, answered };
  requests.length = before;
  R.requests = requests; R.errors = errors;
  fs.writeFileSync(path.join(dir, "browser_report.json"), JSON.stringify(R));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
