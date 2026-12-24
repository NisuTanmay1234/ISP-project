/* How many Gemini tokens one made-up case uses, step by step and in total.
 * Plays a full case through the real app in a browser and adds up the X-Tokens header of every API reply
 * (Gemini's own counts, per agent, input+output; never any text). Spends a little of the free daily quota.
 *   BASE=https://isp-project-sable.vercel.app node scripts/token_report.js        (the live site, with its keys)
 *   python3 server.py   then   node scripts/token_report.js                        (a laptop with GEMINI_API_KEY in .env)
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
const rows = []; // {step, path, agents: {name: [in, out]}}
let step = "Start";

function parse(h) {
  const agents = {};
  for (const part of (h || "").split(";").map((s) => s.trim()).filter(Boolean)) {
    const m = /^([\w-]+)=(\d+)\+(\d+)$/.exec(part);
    if (m && m[1] !== "total") agents[m[1]] = [+m[2], +m[3]];
  }
  return agents;
}
async function say(p, text) {
  const n = await p.locator(".msg").count();
  await p.fill("#chat-input", text); await p.keyboard.press("Enter");
  await p.waitForFunction((n) => document.querySelectorAll(".msg").length >= n + 2 && !document.querySelector(".typing"), n, { timeout: 60000 });
}
async function converse(p, story, answers) {
  await say(p, story);
  for (let i = 0; i < 16; i++) {
    const st = await p.evaluate(() => { const s = JSON.parse(sessionStorage.getItem("gha-state-v1")); const m = s.intake.msgs.filter((x) => x.role === "agent").pop(); return { slot: String(m.slot || ""), done: s.intake.done }; });
    if (st.done) return;
    const slot = st.slot.replace(/^re:/, "");
    await say(p, answers[slot] ?? (["utr", "payee", "coerced"].includes(slot) ? "no" : "skip"));
  }
}

(async () => {
  const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 420, height: 900 } })).newPage();
  p.on("response", async (r) => {
    const u = new URL(r.url());
    if (!u.pathname.startsWith("/api/")) return;
    const agents = parse(r.headers()["x-tokens"]);
    if (Object.keys(agents).length) rows.push({ step, path: u.pathname, agents });
  });
  await p.goto(BASE + "/app/");
  const cfg = await p.evaluate(() => fetch("/api/config").then((r) => r.json()));
  console.log(`Site: ${BASE}   AI: ${cfg.ai || "none (code stand-ins: 0 tokens)"}\n`);

  step = "1 · Your story (talk to PaiseBodyguard)";
  await p.click('[data-act="start"]'); await p.waitForSelector(".msg.agent");
  await converse(p, "I got a call saying my KYC was expiring, clicked the link and paid 25,000 rupees by UPI from my SBI account yesterday at 2:05 pm to kyc.update@okaxis",
    { name: "Asha Verma", utr: "412809375521", followup: "It came on WhatsApp" });
  await p.click('[data-act="intake-review"]'); await p.waitForSelector("#review-bar");
  step = "2 · What happened (confirm, guidance)";
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary"); await p.waitForSelector("#q-scam");
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary");
  step = "3 · Add proof (read the SMS)";
  await p.waitForSelector('[data-act="samples"]');
  await p.click('[data-act="samples"]'); await p.click('#layer [data-id="Fake KYC call"]').catch(async () => { await p.click("#layer .sample, #layer [data-id]"); });
  await p.click("#primary"); await p.waitForSelector(".frow");
  step = "4 · Check details";
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) {
    if (!(await p.locator(`#row-${k}.check, #row-${k}.missing, #row-${k}.bad`).count())) continue;
    await p.click(`#row-${k} .head`);
    if (k === "payee" && !(await p.locator("#f-payee").inputValue().catch(() => "x"))) await p.click('[data-act="toggle-flag"][data-flag="payee_unknown"]');
    if (k === "utr" && !(await p.locator("#f-utr").inputValue().catch(() => "x"))) await p.click('[data-act="toggle-flag"][data-flag="utr_missing"]');
    await p.click(`#row-${k} [data-act="field-ok"]`);
  }
  await p.waitForSelector("#primary:not([disabled])"); await p.click("#primary"); await p.waitForSelector("#ack");
  step = "5 · Report it";
  await p.click("#primary");
  step = "6 · Documents (drafter + checker)";
  await p.waitForSelector('[data-act="view-ncrp"]', { timeout: 90000 });
  await p.click('[data-act="view-ncrp"]'); await p.click('#layer [data-act="close"]');
  await p.click('[data-act="view-letter"]'); await p.click('#layer [data-act="close"]');
  await p.click('label[for="reviewed"]'); await p.click("#primary");
  step = "7 · Your case";
  await p.waitForSelector('[data-act="download-summary"]', { timeout: 60000 });
  step = "Help · one question (Ask box)";
  await p.evaluate(() => fetch("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: "What is a UTR number and where do I find it?", lang: "en" }) }).then((r) => r.text()));
  await p.waitForTimeout(500);
  await b.close();

  // per step
  const steps = {}, agents = {};
  for (const r of rows) for (const [a, [i, o]] of Object.entries(r.agents)) {
    const s = steps[r.step] ||= { in: 0, out: 0, calls: {} }; s.in += i; s.out += o; s.calls[a] = (s.calls[a] || 0) + 1;
    const g = agents[a] ||= { in: 0, out: 0, requests: 0 }; g.in += i; g.out += o; g.requests++;
  }
  const pad = (s, n) => String(s).padEnd(n), num = (n) => String(n).padStart(7);
  let cin = 0, cout = 0;
  console.log(pad("Step", 42) + num("in") + num("out") + num("total") + num("cumul.") + "   agents");
  for (const [s, v] of Object.entries(steps)) {
    cin += v.in; cout += v.out;
    console.log(pad(s, 42) + num(v.in) + num(v.out) + num(v.in + v.out) + num(cin + cout) + "   " + Object.entries(v.calls).map(([a, n]) => `${a}×${n}`).join(", "));
  }
  console.log("\n" + pad("Agent", 42) + num("in") + num("out") + num("total") + "   requests");
  for (const [a, v] of Object.entries(agents)) console.log(pad(a, 42) + num(v.in) + num(v.out) + num(v.in + v.out) + "   " + v.requests);
  console.log("\n" + pad("Whole case", 42) + num(cin) + num(cout) + num(cin + cout));
  if (!rows.length) console.log("\nNo Gemini tokens recorded: the site has no Gemini key, or it isn't running this version yet.");
})().catch((e) => { console.error("Stopped:", e.message); process.exit(1); });
