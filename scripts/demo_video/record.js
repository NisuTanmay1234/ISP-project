/* Records the 3-minute demo video of Golden Hour Assistant (synthetic case only).
 *   python3 server.py --port 8741        # window 1
 *   streamlit run app.py --server.port 8742 --server.headless true   # window 2
 *   node scripts/demo_video/record.js && python3 scripts/demo_video/make_video.py docs/demo/golden-hour-demo-3min.mp4
 * Writes app.webm, streamlit.webm and cues.json (section start times in seconds) to $GHA_VIDEO_DIR (default: a temp folder). */
const { chromium } = require("playwright");
const fs = require("fs");
const BASE = process.env.BASE || "http://localhost:8741";
const ST = process.env.ST || "http://localhost:8742";
const OUT = process.env.GHA_VIDEO_DIR || require("path").join(require("os").tmpdir(), "gha-demo-video");
fs.mkdirSync(OUT, { recursive: true });
const cues = { app: [], streamlit: [] };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function scrollTo(p, sel, block = "start") {
  await p.evaluate(([s, b]) => { const el = document.querySelector(s); if (el) el.scrollIntoView({ behavior: "smooth", block: b }); }, [sel, block]);
  await wait(900);
}
async function scrollBy(p, dy, steps = 6) { for (let i = 0; i < steps; i++) { await p.mouse.wheel(0, dy / steps); await wait(60); } await wait(400); }

(async () => {
  const b = await chromium.launch();
  // ---------- the web app, phone size ----------
  const ctx = await b.newContext({ viewport: { width: 400, height: 720 }, deviceScaleFactor: 1, acceptDownloads: true,
    recordVideo: { dir: OUT + "/raw-app", size: { width: 400, height: 720 } } });
  const p = await ctx.newPage();
  const t0 = Date.now();
  const cue = (key) => { cues.app.push({ key, t: (Date.now() - t0) / 1000 }); console.log(key, ((Date.now() - t0) / 1000).toFixed(1)); };
  const say = async (text, delay = 22) => {
    const n = await p.locator(".msg").count();
    await p.click("#chat-input"); await p.type("#chat-input", text, { delay }); await wait(350); await p.keyboard.press("Enter");
    await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n);
    await p.evaluate(() => { const c = document.querySelector(".chat"); if (c) c.scrollTo({ top: c.scrollHeight, behavior: "smooth" }); });
  };
  await p.goto(BASE + "/app/");
  await p.waitForSelector("#call-now");
  cue("intro"); await wait(6500);
  cue("call1930"); await p.hover("#call-now a"); await wait(6500);
  cue("hindi"); await p.click('[data-act="lang"]'); await wait(4200); await p.click('[data-act="lang"]'); await wait(900);

  cue("talk"); await p.click('[data-act="start"]'); await p.waitForSelector(".msg.agent"); await wait(2500);
  cue("story");
  await say("A caller said my HDFC Bank KYC would expire today and sent a link. I filled the form and told him the OTP 482913. Then 48,500 rupees went from my account by UPI to kyc.update.help@okaxis, yesterday at 11:05 am.", 16);
  cue("otp");
  await p.evaluate(() => { const c = document.querySelector(".chat"), u = [...document.querySelectorAll(".msg.user")].pop();
    if (c && u) c.scrollTo({ top: c.scrollTop + u.getBoundingClientRect().top - c.getBoundingClientRect().top - 8, behavior: "smooth" }); });
  await wait(4500);
  await p.evaluate(() => { const c = document.querySelector(".chat"); if (c) c.scrollTo({ top: c.scrollHeight, behavior: "smooth" }); });
  await wait(2500);
  cue("questions");
  await say("6338 2014 7755", 60); await wait(1600);
  await say("No", 80); await wait(1400);
  await say("He called from 9000012345", 40); await wait(1400);
  await say("Sunita Sharma", 50); await wait(4000);

  cue("review"); await p.click('[data-act="intake-review"]');
  await p.waitForFunction(() => document.querySelector("#review-bar") && document.querySelector("#review-bar").textContent.length > 0);
  await wait(2500); await scrollBy(p, 700, 10); await wait(1500);
  const story = await p.$("#i-story"); if (story) { await scrollTo(p, "#i-story", "center"); await p.evaluate(() => { document.querySelector("#i-story").scrollTop = 0; }); }
  await wait(3500); await scrollBy(p, 900, 10); await wait(1200);
  await p.waitForSelector("#primary:not([disabled])"); await scrollTo(p, "#primary", "center"); await wait(800);
  await p.click("#primary"); await p.waitForSelector("#q-scam");

  cue("step2"); await wait(2500); await scrollTo(p, ".guide", "start"); await wait(4200);
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary");
  await p.waitForSelector('[data-act="samples"]');
  cue("step3"); await wait(2500); await scrollTo(p, '[data-act="samples"]', "center"); await wait(800);
  await p.click('[data-act="samples"]'); await wait(1500);
  await p.click('#layer [data-id="Fake KYC call"]'); await wait(2200);
  await p.click("#primary"); await p.waitForSelector(".frow");

  cue("step4"); await wait(3500);
  await scrollTo(p, ".frow", "center"); await wait(2500);
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) {
    const row = p.locator(`#row-${k}.check, #row-${k}.missing, #row-${k}.bad`);
    if (!(await row.count())) continue;
    await p.click(`#row-${k} .head`); await wait(700);
    await p.click(`#row-${k} [data-act="field-ok"]`); await wait(600);
  }
  await wait(1200);
  await p.waitForSelector("#primary:not([disabled])"); await scrollTo(p, "#primary", "center"); await p.click("#primary");
  await p.waitForSelector("#ack");

  cue("step5"); await wait(4500);
  await scrollTo(p, ".companion", "start"); await wait(1800);
  cue("companion");
  for (const k of ["amount", "datetime", "utr", "bank", "payee"]) { await p.click(`label[for="said-${k}"]`); await wait(700); }
  await wait(1200);
  cue("officer"); await scrollTo(p, "#officer", "center");
  await p.click("#officer"); await p.type("#officer", "Visit the cyber cell with your bank statement. Call back on 9876543210.", { delay: 18 });
  await wait(2500);
  await scrollTo(p, "#primary", "center"); await p.click("#primary");
  await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 60000 });

  cue("step6"); await wait(3500);
  await p.click('[data-act="view-ncrp"]'); await wait(3800); await p.click('#layer [data-act="close"]'); await wait(700);
  await p.click('[data-act="view-letter"]'); await wait(3000);
  await p.evaluate(() => { const s = document.querySelector("#layer .sheet") || document.querySelector("#layer"); s && s.scrollBy && s.scrollBy({ top: 400, behavior: "smooth" }); });
  await wait(1500); await p.click('#layer [data-act="close"]'); await wait(700);
  await scrollTo(p, 'label[for="reviewed"]', "center"); await p.click('label[for="reviewed"]'); await wait(1500);
  await p.click("#primary");
  await p.waitForSelector('[data-act="download-summary"]', { timeout: 30000 });

  cue("step7"); await wait(4500);
  await scrollBy(p, 500, 8); await wait(3500);
  cue("letters");
  await scrollTo(p, '[data-act="view-doc"][data-doc="restoration"]', "center"); await wait(1500);
  await p.click('[data-act="view-doc"][data-doc="restoration"]'); await wait(3800); await p.click('#layer [data-act="close"]'); await wait(800);
  await p.click('[data-act="view-doc"][data-doc="escalation"]'); await wait(3500); await p.click('#layer [data-act="close"]'); await wait(800);
  cue("summary");
  await scrollTo(p, '[data-act="download-summary"]', "center"); await wait(1200);
  const [dl] = await Promise.all([p.waitForEvent("download"), p.click('[data-act="download-summary"]')]);
  fs.copyFileSync(await dl.path(), OUT + "/summary.txt");
  await wait(4500);
  cue("end-app");
  await ctx.close();
  fs.renameSync((await p.video().path()), OUT + "/app.webm");

  // ---------- the Streamlit app ----------
  const sc = await b.newContext({ viewport: { width: 760, height: 720 }, recordVideo: { dir: OUT + "/raw-st", size: { width: 760, height: 720 } } });
  const s = await sc.newPage();
  const s0 = Date.now();
  const scue = (key) => { cues.streamlit.push({ key, t: (Date.now() - s0) / 1000 }); console.log("st", key, ((Date.now() - s0) / 1000).toFixed(1)); };
  await s.goto(ST); await s.getByText("Call 1930", { exact: false }).first().waitFor({ timeout: 30000 });
  scue("st-home"); await wait(6000);
  await s.getByRole("button", { name: /Start: tell us what happened/ }).click();
  await s.getByText("What kind of scam was it?").waitFor();
  scue("st-form"); await wait(1500);
  await s.locator('[data-testid="stSelectbox"]').first().click(); await wait(600);
  await s.getByRole("option", { name: "Fake KYC call" }).click(); await wait(600);
  await s.getByText("Earlier today").click(); await wait(500);
  await s.locator('[data-testid="stRadio"]').nth(1).getByText("No", { exact: true }).click(); await wait(800);
  await s.getByRole("button", { name: /Next: add proof/ }).click();
  await s.getByText("Add proof of the payment").waitFor(); await wait(1500);
  scue("st-proof");
  await s.locator('[data-testid="stRadio"]').getByText("Fake KYC call", { exact: true }).click(); await wait(900);
  await s.getByRole("button", { name: "Use this sample" }).click();
  await s.getByText("Is this right?").waitFor(); await wait(3000);
  scue("st-check");
  await s.mouse.wheel(0, 450); await wait(2500);
  await s.getByText("I have checked every detail above against my proof").click(); await wait(800);
  await s.getByRole("button", { name: /Yes, this is right/ }).click();
  await s.getByText("If you call 1930, say this").waitFor(); await wait(1500);
  scue("st-report"); await wait(3000);
  await s.mouse.wheel(0, 450); await wait(3500);
  scue("end-st");
  await sc.close();
  fs.renameSync((await s.video().path()), OUT + "/streamlit.webm");
  fs.writeFileSync(OUT + "/cues.json", JSON.stringify(cues, null, 1));
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
