// P2-B pilot Phase-1 WORKSPACE check on SYNTHETIC photos (driven by run_p2b_pilot_workspace_e2e.py).
// Exercises the shipped tool copy: registration, integrity, ordering of all 88 slots, autosave/recovery, zoom,
// offline security and Phase-1 restrictions. No real study photo is opened.
const { chromium } = require("playwright");
const path = require("path"), fs = require("fs");
(async () => {
  const [tool, dir] = process.argv.slice(2);
  const fx = JSON.parse(fs.readFileSync(path.join(dir, "fixtures.json")));
  const browser = await chromium.launch();
  const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 1400, height: 950 } });
  const page = await context.newPage();
  const requests = []; page.on("request", r => { if (!/^(file|blob|data):/.test(r.url())) requests.push(r.url()); });
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  const R = {};
  const waitMsg = async (prev) => page.waitForFunction(p => document.getElementById("msg").textContent !== p, prev);
  const centre = () => page.evaluate(() => { const c = document.getElementById("cv"); const d = c.getContext("2d").getImageData(Math.floor(c.width / 2), Math.floor(c.height / 2), 1, 1).data; return [d[0], d[1], d[2]]; });
  await page.goto("file://" + tool);
  // ---- Phase-1 restrictions before anything is loaded
  R.reviewStepHiddenInPart1 = await page.isHidden("#reviewStep");
  await page.click("#part2Btn");
  await page.click("button[data-cat=part]");
  R.part2WithoutBoxList = await page.textContent("#msg");
  await page.click("#part1Btn");
  // ---- registration
  await page.click("#exportBtn"); R.pidRefusal = await page.textContent("#msg");
  await page.fill("#pid", fx.pid);
  // ---- practice manifest
  let prev = await page.textContent("#msg");
  await page.setInputFiles("#manifestFile", path.join(dir, "practice", "practice-manifest.json")); await waitMsg(prev);
  prev = await page.textContent("#msg");
  await page.setInputFiles("#imageFiles", fx.practice.map(f => path.join(dir, "practice", "photos", f))); await waitMsg(prev);
  R.practicePos = await page.textContent("#pos");
  // ---- study manifest + all photos + one tampered copy
  await page.reload();
  await page.fill("#pid", fx.pid);
  prev = await page.textContent("#msg");
  await page.setInputFiles("#manifestFile", path.join(dir, "study", "manifest.json")); await waitMsg(prev);
  prev = await page.textContent("#msg");
  await page.setInputFiles("#imageFiles", fx.study.map(f => path.join(dir, "study", "photos", f)).concat([path.join(dir, "tamper", fx.study[0])]));
  await waitMsg(prev);
  R.loadStatus = await page.textContent("#msg");
  // ---- ordering: every slot shows the manifest's photo
  R.order = [];
  for (let k = 0; k < fx.slots; k++) { R.order.push(await centre()); if (k < fx.slots - 1) await page.click("#nextBtn"); }
  R.lastPos = await page.textContent("#pos");
  R.pageText = await page.evaluate(() => document.body.innerText);
  for (let k = 0; k < fx.slots - 1; k++) await page.click("#prevBtn");
  // ---- zoom and annotation controls on slot 1 (synthetic photo)
  const cvEl = async () => page.$("#cv");
  const drag = async (b, w) => { const bb = await (await cvEl()).boundingBox(); const s = bb.width / w;
    await page.mouse.move(bb.x + b[0] * s, bb.y + b[1] * s); await page.mouse.down();
    await page.mouse.move(bb.x + b[2] * s, bb.y + b[3] * s, { steps: 5 }); await page.mouse.up(); };
  await page.click("#zoomIn"); await page.click("#zoomIn"); await page.click("#zoomIn");
  R.zoom = await page.textContent("#zoomLbl"); R.zoomWidth = (await (await cvEl()).boundingBox()).width;
  await drag([60, 60, 180, 150], fx.width);
  await page.click("#zoomOut"); await page.click("#zoomFit"); R.zoomFit = await page.textContent("#zoomLbl");
  await page.selectOption("#kind", "household"); await page.selectOption("#valueSel", "keys"); await page.check("[data-flag=occluded]");
  await drag([300, 200, 400, 300], fx.width); await page.selectOption("#kind", "unknown");
  await page.click("#delBtn"); R.afterDelete = await page.textContent("#objlist");
  await page.click("#doneBtn"); R.noSceneRefusal = await page.textContent("#msg");
  await page.selectOption("#scene", "indoor"); await page.click("#doneBtn"); R.afterDonePos = await page.textContent("#pos");
  // ---- autosave and recovery
  await page.reload();
  R.restoreVisible = await page.isVisible("#restoreBtn");
  await page.click("#restoreBtn");
  let dl = page.waitForEvent("download"); await page.click("#exportBtn"); await (await dl).saveAs(path.join(dir, "out_restored.json"));
  // ---- active attack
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
  R.attack = { attempted: requests.slice(before), blocked, answered }; requests.length = before;
  R.requests = requests; R.errors = errors;
  fs.writeFileSync(path.join(dir, "browser_report.json"), JSON.stringify(R));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
