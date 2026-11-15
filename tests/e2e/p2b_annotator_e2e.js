// P2-B offline annotator: browser end-to-end test on synthetic fixtures (driven by run_p2b_annotator_e2e.py).
const { chromium } = require("playwright");
const path = require("path"), fs = require("fs");
(async () => {
  const [tool, dir] = process.argv.slice(2);
  const fx = JSON.parse(fs.readFileSync(path.join(dir, "fixtures.json")));
  const browser = await chromium.launch();
  const page = await browser.newPage({ acceptDownloads: true, viewport: { width: 1400, height: 900 } });
  const requests = [];
  page.on("request", r => { if (!r.url().startsWith("file:") && !r.url().startsWith("blob:") && !r.url().startsWith("data:")) requests.push(r.url()); });
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  await page.goto("file://" + tool);
  // ---- Phase 1
  await page.setInputFiles("#manifestFile", path.join(dir, "manifest.json"));
  await page.setInputFiles("#imageFiles", fx.images.map(f => path.join(dir, f)).concat([path.join(dir, fx.tampered)]));
  await page.waitForFunction(() => document.getElementById("msg").textContent.includes("verified"));
  const status = await page.textContent("#msg");
  const cv = await page.$("#cv"); let bb = await cv.boundingBox();
  const drag = async (b, w, h) => { bb = await cv.boundingBox(); const sx = bb.width / w, sy = bb.height / h;
    await page.mouse.move(bb.x + b[0] * sx, bb.y + b[1] * sy); await page.mouse.down();
    await page.mouse.move(bb.x + b[2] * sx, bb.y + b[3] * sy, { steps: 4 }); await page.mouse.up(); };
  for (const [k, im] of fx.phase1.entries()) {
    for (const o of im.objects) {
      await drag(o.box, im.width, im.height);
      await page.selectOption("#kind", o.kind);
      if (o.kind === "coco" || o.kind === "household") await page.selectOption("#valueSel", o.value);
      if (o.kind === "other") await page.fill("#valueText", o.value);
      for (const f of o.flags) await page.check(`[data-flag=${f}]`);
    }
    await page.selectOption("#scene", im.scene);
    if (im.exhaustive) await page.check("#exhaustive");
    if (k === 0) await page.screenshot({ path: path.join(dir, "phase1.png") });
    if (k < fx.phase1.length - 1) await page.click("#nextBtn");
  }
  let dl = page.waitForEvent("download"); await page.click("#exportBtn"); await (await dl).saveAs(path.join(dir, "out_phase1.json"));
  // ---- Phase 2
  await page.selectOption("#mode", "phase2");
  await page.setInputFiles("#reviewFile", path.join(dir, "review.json"));
  for (const lab of fx.phase2) {
    if (lab.box) await drag(lab.box, lab.width, lab.height);
    await page.click(`button[data-cat=${lab.category}]`);
  }
  await page.screenshot({ path: path.join(dir, "phase2.png") });
  dl = page.waitForEvent("download"); await page.click("#exportBtn"); await (await dl).saveAs(path.join(dir, "out_phase2.json"));
  fs.writeFileSync(path.join(dir, "browser_report.json"), JSON.stringify({ status, requests, errors }));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
