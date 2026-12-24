/* Ask a question (#109): the Help sheet on every step has a question box. It sends the question with secrets hidden
 * and account numbers masked, shows the answer with its source, labels general advice, works in Hindi, and a
 * scripted (untrusted) click can't use it. The voice assistant's window.GHA.ask() returns the same answer.
 *   python3 server.py   then   node tests/e2e/ask_e2e.js       (no AI key needed: answers come from the knowledge base)
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 420, height: 900 } });
  const errors = [], sent = [];
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("request", (r) => { if (r.url().endsWith("/api/ask")) sent.push(r.postData() || ""); });
  await p.goto(BASE + "/app/");
  await p.click('[data-act="start"]'); await p.waitForSelector(".msg.agent");

  // 1 · the box is in the Help sheet, reachable from the step
  await p.click('.topbar [data-act="help"]');
  await p.waitForSelector("#ask-q");
  ok(await p.isVisible("text=Ask a question"), "the Help sheet has an “Ask a question” box");

  // 2 · an answer from the knowledge base, with its source
  await p.fill("#ask-q", "Should I share my OTP 482913 with the bank? My account is 50100123456789");
  await p.keyboard.press("Enter");
  await p.waitForSelector("#ask-out .answer");
  const ans = await p.textContent("#ask-out .answer");
  ok(/Never share an OTP/.test(ans), "the answer is the reviewed passage about OTPs");
  ok(/Source:/.test(ans), "the answer names its source");
  ok(sent.length === 1 && !sent[0].includes("482913") && !sent[0].includes("50100123456789"),
     "the question left the page with the OTP hidden and the account number masked");

  // 3 · general advice is labelled (no AI: the reviewed default reply)
  await p.fill("#ask-q", "what is the capital of France");
  await p.click('#layer [data-act="ask"]');
  await p.waitForFunction(() => /capital|can't answer/i.test(document.querySelector("#ask-out")?.textContent || "") || /General advice/.test(document.querySelector("#ask-out")?.textContent || ""));
  ok(/General advice, not from the official rules/.test(await p.textContent("#ask-out")), "general advice is labelled as not from the official rules");

  // 4 · a script can't press Ask
  const before = sent.length;
  await p.fill("#ask-q", "how do I block my card");
  await p.evaluate(() => document.querySelector('#layer [data-act="ask"]').click());
  await p.waitForTimeout(400);
  ok(sent.length === before, "a scripted click on Ask is ignored");

  // 5 · the voice assistant's read-only tool
  const v = await p.evaluate(() => window.GHA.ask("how do I complain to the ombudsman"));
  ok(v.ok && /Ombudsman/.test(v.answer) && v.sources.length === 1, "window.GHA.ask() gives the voice assistant the same cited answer");

  // 6 · Hindi
  await p.keyboard.press("Escape");
  await p.evaluate(() => { S.lang = "hi"; save(); });
  await p.reload(); await p.waitForSelector("[data-act=\"help\"]");  // a fresh tab opens on the home screen
  await p.click("[data-act=\"help\"]"); await p.waitForSelector("#ask-q");
  ok(await p.isVisible("text=सवाल पूछें"), "the box is in Hindi");
  await p.fill("#ask-q", "क्या मुझे OTP बताना चाहिए");
  await p.keyboard.press("Enter");
  await p.waitForSelector("#ask-out .answer");
  ok(/कभी किसी को न बताएँ/.test(await p.textContent("#ask-out .answer")), "a Hindi question gets the Hindi passage");

  ok(errors.length === 0, "no page errors " + errors.join("; "));
  await b.close();
  console.log(failures ? `\n${failures} FAILED` : "\nall passed");
  process.exit(failures ? 1 : 0);
})();
