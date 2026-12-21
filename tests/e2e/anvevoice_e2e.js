/* End-to-end test of the AnveVoice integration, without an AnveVoice account.
 *
 *   VOICE_PROVIDER=anvevoice ANVEVOICE_EMBED_ID=1b2c3d4e-0000-4abc-9def-123456789abc python3 server.py
 *   node tests/e2e/anvevoice_e2e.js
 *
 * The real widget script is generated per account, so a stand-in replaces https://anvevoice.app/embed.js.
 * It shows an orb and acts like the agent's "click_element" / "fill_form_field" DOM tools (element.click(),
 * setting values and firing input events). The test checks that the widget loads on the app and the booth
 * site, and that none of those scripted actions can tick a box, fill a field, pick an option or press
 * Continue: only a real person can move the case forward.
 */
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
const EMBED = process.env.ANVEVOICE_EMBED_ID || "1b2c3d4e-0000-4abc-9def-123456789abc";
let failures = 0;
const ok = (cond, label) => { console.log(`${cond ? "PASS" : "FAIL"}  ${label}`); if (!cond) failures++; };

const FAKE_WIDGET = `
  (function () {
    var orb = document.createElement("button");
    orb.id = "fake-anve-orb"; orb.textContent = "🎙"; orb.setAttribute("aria-label", "Talk to AnveVoice");
    orb.style.cssText = "position:fixed;right:20px;bottom:20px;width:56px;height:56px;border-radius:50%;z-index:9999";
    document.body.appendChild(orb);
    // What the agent's DOM tools do in a browser:
    window.__anveAgent = {
      click: function (sel) { var el = document.querySelector(sel); if (el) el.click(); return !!el; },
      fill: function (sel, value) {
        var el = document.querySelector(sel); if (!el) return false;
        var proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
        Object.getOwnPropertyDescriptor(proto, "value").set.call(el, value);
        el.dispatchEvent(new Event("input", { bubbles: true }));
        el.dispatchEvent(new Event("change", { bubbles: true }));
        return true;
      },
      press: function (sel, key) { var el = document.querySelector(sel); if (el) el.dispatchEvent(new KeyboardEvent("keydown", { key: key, bubbles: true })); },
    };
  })();`;

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 420, height: 900 } });
  const requested = [];
  await ctx.route("https://anvevoice.app/**", (r) => { requested.push(r.request().url()); r.fulfill({ contentType: "application/javascript", body: FAKE_WIDGET }); });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const S = () => page.evaluate(() => JSON.parse(sessionStorage.getItem("gha-state-v1") || "{}"));

  await page.goto(BASE + "/app/");
  await page.waitForSelector('[data-act="start"]'); await page.click('[data-act="start"]');
  await page.waitForSelector("#chat-input");
  await page.waitForSelector("#fake-anve-orb", { timeout: 8000 });
  ok(requested.some((u) => u === `https://anvevoice.app/embed.js?embedId=${EMBED}`), "app: AnveVoice loaded with the embed id from .env");
  ok(!(await page.$("#vdock")), "app: the OpenAI dock is not loaded alongside it");
  ok((await page.content()).indexOf("sk-") === -1, "app: no secret key in the page");

  await page.waitForSelector("#chat-input"); await page.fill("#chat-input", "I paid 25,000 rupees through a fake refund link today at 9 am"); await page.keyboard.press("Enter");
  await page.waitForSelector('[data-act="intake-review"]:not([disabled])'); await page.click('[data-act="intake-review"]'); // step 1: conversation, then review
  // Step 1: the agent tries to edit the summary and press Confirm
  await page.waitForSelector("#primary:not([disabled])");
  await page.evaluate(() => window.__anveAgent.fill("#i-name", "Agent Name"));
  await page.waitForTimeout(150);
  ok((await page.inputValue("#i-name")) !== "Agent Name", "step 1: agent cannot edit the summary");
  await page.evaluate(() => window.__anveAgent.click("#primary"));
  await page.waitForTimeout(150);
  ok((await page.textContent("h1")).includes("Check your details"), "step 1: agent cannot press Continue, even when it is enabled");
  await page.click("#primary");
  await page.waitForSelector('h1:has-text("What happened")');

  // Step 2: the agent tries to choose answers and fill the optional fields
  const chipsBefore = await page.$$eval('.chip[aria-checked="true"]', (x) => x.map((c) => c.dataset.value).join("|")); // some come from the step 1 conversation
  await page.evaluate(() => {
    window.__anveAgent.click('.chip[data-group="scam_type"]');
    window.__anveAgent.click('.chip[data-group="when"][data-value="today"]');
    window.__anveAgent.click('.chip[data-group="coerced"][data-value="no"]');
  });
  await page.waitForTimeout(150);
  ok((await page.$$eval('.chip[aria-checked="true"]', (x) => x.map((c) => c.dataset.value).join("|"))) === chipsBefore, "step 2: agent clicks choose nothing");
  ok(await page.isDisabled("#primary"), "step 2: Continue stays disabled");
  await page.click("details.card summary");
  await page.evaluate(() => window.__anveAgent.fill("#name", "Agent Typed"));
  await page.waitForTimeout(150);
  ok((await page.inputValue("#name")) === "" && !(await S()).about.name, "step 2: agent-filled text is undone");

  // The person can still do everything themselves
  await page.click("text=Fake KYC call"); await page.click("text=Today"); await page.click('.chip[data-value="no"]');
  if (!(await page.isVisible("#name"))) await page.click("details.card summary");
  await page.fill("#name", "Sunita Sharma");
  ok(!(await page.isDisabled("#primary")) && (await S()).about.name === "Sunita Sharma", "step 2: real taps and typing work");
  await page.click("#primary");
  await page.waitForSelector('h1:has-text("Add your proof")');
  await page.evaluate(() => window.__anveAgent.fill("#sms", "Rs.500 debited UPI Ref No 123456789012"));
  await page.waitForTimeout(150);
  ok(await page.isDisabled("#primary"), "step 3: agent-pasted SMS does not unlock 'Read it'");
  await page.click('[data-act="samples"]'); await page.click('.sample[data-id="UPI payment link"]');
  await page.click("#primary");
  await page.waitForSelector('h1:has-text("Is this right?")');
  for (const k of ["amount", "datetime", "bank", "utr", "payee"]) { // the person settles anything highlighted
    if (await page.locator(`#row-${k}.check, #row-${k}.missing`).count()) { await page.click(`#row-${k} .head`); await page.click(`#row-${k} [data-act="field-ok"]`); }
  }
  await page.click("#primary");
  await page.waitForSelector('h1:has-text("Report it")');
  await page.evaluate(() => window.__anveAgent.fill("#ack", "31201260012345"));
  await page.waitForTimeout(150);
  ok((await page.inputValue("#ack")) === "", "step 5: agent cannot enter the acknowledgement number");
  await page.fill("#ack", "3120 1260 0123 45");
  ok(!(await page.isDisabled("#primary")), "step 5: the person can");
  ok(errors.length === 0, `app: no page errors ${errors.join("; ")}`);

  // Booth website
  const site = await ctx.newPage();
  await site.goto(BASE + "/booth/");
  await site.waitForSelector("#fake-anve-orb", { timeout: 8000 });
  ok(true, "website: AnveVoice loads on the booth site");
  ok(!(await site.$("#vdock")), "website: no second assistant");
  await site.click('.tabs a[data-nav="how"]');
  await site.waitForSelector("#flow", { state: "visible", timeout: 3000 }).catch(() => {}); // the tab switches on hashchange, a moment after the click
  ok(await site.isVisible("#flow"), "website: tabs still work");
  await site.setViewportSize({ width: 390, height: 844 });
  const box = await site.$eval("#fake-anve-orb", (e) => e.getBoundingClientRect().toJSON());
  ok(box.right <= 390 && box.bottom <= 844, "website: widget stays on screen on a phone");

  await browser.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
