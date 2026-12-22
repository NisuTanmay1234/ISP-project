/* Re-capture the booth website's pictures of the app: site/assets/app-*.webp, demo.mp4 and demo-poster.webp.
 *   GHA_TEST_NOW=2027-01-06T10:30 python3 server.py   then   node scripts/capture_booth_media.js
 * Needs Playwright (preinstalled in the build container), ffmpeg, and Python with Pillow for WebP.
 * Prints the time each step starts in the recording, for the chapter list in site/index.html.
 */
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const BASE = process.env.BASE || "http://localhost:8000";
const ASSETS = path.join(__dirname, "..", "site", "assets");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "gha-media-"));
const webp = (png, out) => execFileSync("python3", ["-c",
  "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], 'WEBP', quality=82)", png, out]);

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, recordVideo: { dir: tmp, size: { width: 390, height: 844 } } });
  const p = await ctx.newPage();
  const t0 = Date.now();
  const marks = [];
  const mark = (label) => marks.push([((Date.now() - t0) / 1000).toFixed(0), label]);
  const pause = (ms) => p.waitForTimeout(ms);
  const shot = async (n) => { const png = path.join(tmp, `app-${n}.png`); await p.screenshot({ path: png }); webp(png, path.join(ASSETS, `app-${n}.webp`)); };
  const say = async (text) => {
    const n = await p.locator(".msg").count();
    await p.locator("#chat-input").pressSequentially(text, { delay: 18 });
    await p.keyboard.press("Enter");
    await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n);
    await pause(700);
  };

  await p.goto(BASE + "/app/");
  await p.evaluate(() => { sessionStorage.clear(); localStorage.clear(); });
  await p.goto(BASE + "/app/");
  await pause(1200); await p.click('[data-act="start"]');
  await p.waitForSelector(".msg.agent");
  mark("Step 1: PaiseBodyguard asks what happened, one question at a time, and explains what to do now.");
  await pause(900);
  await say("Hi");
  await say("A caller said my KYC was expiring and I paid 48,500 rupees from HDFC by UPI");
  await say("yesterday at 11:05 am");
  await say("633820147755");
  await say("kyc.update.help@okaxis");
  await say("no");
  await say("It was a 98 number, I have it in my call log");
  await say("Asha Verma");
  await shot(1);
  await p.click('[data-act="intake-review"]');
  mark("The incident summary: unsure items are highlighted; the person checks it and confirms.");
  await pause(1500);
  await p.mouse.wheel(0, 1600); await pause(900);
  await p.click("#primary");
  await p.waitForSelector("#q-scam");
  mark("Step 2: already filled in from the conversation, with what to do now.");
  await pause(1200);
  await shot(2);
  await p.click("#primary");
  mark("Step 3: an example bank SMS is loaded; documents to keep ready are listed.");
  await p.click('[data-act="samples"]'); await pause(800);
  await p.click('#layer [data-act="pick-sample"] >> nth=1'); await pause(900);
  await p.click("#primary");
  await p.waitForSelector(".frow");
  mark("Step 4: anything unsure is amber and must be confirmed before Continue unlocks.");
  await pause(1300);
  await shot(4);
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) {
    const r = p.locator(`#row-${k}.check .head, #row-${k}.missing .head`);
    if (await r.count()) { await r.click(); await pause(500); await p.click(`#row-${k} [data-act="field-ok"]`); await pause(500); }
  }
  await p.click("#primary");
  await p.waitForSelector("#ack");
  mark("Step 5: the two official ways to report and what to say; the acknowledgement number is optional.");
  await pause(1500);
  await p.locator("#ack").pressSequentially("31201260012345", { delay: 60 }); // optional: shows the number being added
  await pause(500);
  await shot(5);
  await p.click("#primary");
  await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 60000 });
  mark("Step 6: the check runs; both documents are opened and confirmed.");
  await pause(1000);
  await p.click('[data-act="view-ncrp"]'); await pause(1400); await p.click('#layer [data-act="close"]'); await pause(400);
  await p.click('[data-act="view-letter"]'); await pause(1400); await p.click('#layer [data-act="close"]'); await pause(400);
  await p.click('label[for="reviewed"]'); await pause(600);
  await shot(6);
  await p.click("#primary");
  await p.waitForSelector('[data-act="update"]', { timeout: 30000 });
  mark("Step 7: the saved case with deadlines in red, amber and teal.");
  await pause(1800);
  await shot(7);
  const video = await p.video().path();
  await ctx.close();
  const poster = path.join(tmp, "poster.png"); // the first screen, in a fresh browser
  const fresh = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  await fresh.goto(BASE + "/app/"); await fresh.click('[data-act="start"]'); await fresh.waitForSelector(".msg.agent"); await fresh.waitForTimeout(400);
  await fresh.screenshot({ path: poster });
  webp(poster, path.join(ASSETS, "demo-poster.webp"));
  await b.close();
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", video, "-t", marks.length ? String(+marks[marks.length - 1][0] + 3) : "60",
    "-vf", "scale=390:844", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-movflags", "+faststart", "-an", path.join(ASSETS, "demo.mp4")]);
  for (const [t, label] of marks) console.log(`${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}  ${label}`);
})().catch((e) => { console.error(e); process.exit(1); });
