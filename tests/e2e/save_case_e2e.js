/* Saving a made-up case on the hosted setup: no call to 1930, sign in at the last step, come back to the same case, save it.
 * Supabase is a stand-in that refuses unknown columns and missing sign-ins, as the real one does. Starts its own server.
 *   node tests/e2e/save_case_e2e.js
 */
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const http = require("http"), path = require("path");
const PORT = 8391, FAKE = 8392, BASE = `http://localhost:${PORT}`, TOKEN = "test-token";
const USER = { id: "11111111-1111-4111-8111-111111111111", email: "test@example.com", aud: "authenticated", role: "authenticated", app_metadata: {}, user_metadata: {}, created_at: "2026-12-01T00:00:00Z" };
const COLUMNS = { // the live tables, 22 Dec 2026
  cases: "id owner_id case_code status amount_inr transaction_at bank utr payee_handle scam_type payment_method ack_number case_data created_at updated_at case_id reported_at deadlines bank_reported_on bank_reference victim officer_notes history".split(" "),
  case_events: "id case_id owner_id event_type description metadata created_at".split(" "),
};
let failures = 0;
const ok = (c, l) => { console.log(`${c ? "PASS" : "FAIL"}  ${l}`); if (!c) failures++; };
const rows = { cases: [], case_events: [] }, refused = [];

const fake = http.createServer((q, r) => {
  let body = ""; q.on("data", (d) => (body += d)); q.on("end", () => {
    const u = new URL(q.url, "http://x"), send = (s, d) => { r.writeHead(s, { "Content-Type": "application/json" }); r.end(d === undefined ? "" : JSON.stringify(d)); };
    if (q.headers.authorization !== `Bearer ${TOKEN}`) return send(401, { message: "no" });
    if (u.pathname === "/auth/v1/user") return send(200, USER);
    const table = u.pathname.split("/").pop();
    if (!COLUMNS[table]) return send(404, {});
    if (q.method === "GET") { const id = (u.searchParams.get("case_id") || "").replace("eq.", ""); return send(200, rows[table].filter((x) => x.case_id === id)); }
    const row = JSON.parse(body), extra = Object.keys(row).filter((k) => !COLUMNS[table].includes(k));
    if (extra.length || row.owner_id !== USER.id) { refused.push(table + ": " + extra); return send(400, { message: extra.join() }); }
    row.id = "22222222-2222-4222-8222-222222222222"; rows[table].push(row); send(201, [{ id: row.id }]);
  });
});

(async () => {
  await new Promise((done) => fake.listen(FAKE, done));
  const server = spawn("python3", ["server.py", "--port", String(PORT)], { cwd: path.join(__dirname, "../.."), stdio: "ignore",
    env: { ...process.env, SUPABASE_URL: `http://localhost:${FAKE}`, SUPABASE_PUBLISHABLE_KEY: "test" } });
  for (let i = 0; i < 50; i++) { try { await fetch(BASE + "/api/config"); break; } catch (e) { await new Promise((d) => setTimeout(d, 200)); } }
  const b = await chromium.launch();
  try {
    const p = await b.newPage({ viewport: { width: 1200, height: 900 } });
    const errors = []; p.on("pageerror", (e) => errors.push(e.message));
    await p.route("https://*.supabase.co/**", (r) => /\/token/.test(r.request().url())
      ? r.fulfill({ json: { access_token: TOKEN, refresh_token: "r", token_type: "bearer", expires_in: 3600, expires_at: Math.floor(Date.now() / 1000) + 3600, user: USER } })
      : r.fulfill({ json: /\/user/.test(r.request().url()) ? USER : { external: { google: true, email: true } } }));
    await p.goto(BASE + "/#help");
    const f = p.frameLocator("#app-frame"), primary = f.locator("#primary:not([disabled])");
    await f.locator("#chat-input").fill("I paid 25,000 rupees through a fake refund link yesterday at 9 am", { timeout: 15000 });
    await f.locator("#chat-input").press("Enter");
    await f.locator('[data-act="intake-review"]:not([disabled])').click(); await primary.click();
    await f.locator('.chip[data-value="no"]').click(); await primary.click();
    await f.locator('[data-act="samples"]').click(); await f.locator('#layer [data-act="pick-sample"]').first().click(); await primary.click();
    await f.locator(".frow").first().waitFor();
    for (const k of ["amount", "datetime", "bank", "utr", "payee"]) {
      const row = f.locator(`#row-${k}.check .head, #row-${k}.missing .head`);
      if (await row.count()) { await row.click(); await f.locator(`#row-${k} [data-act="field-ok"]`).click(); }
    }
    await primary.click();

    await f.locator("#report-optional").waitFor();
    ok(/made-up case\? Please don't call 1930/.test(await f.locator("#report-optional").innerText()), "step 5 says not to call 1930 for a made-up case");
    const ink = await f.locator('.helpline a[href="tel:1930"]').evaluate((e) => getComputedStyle(e).backgroundImage + getComputedStyle(e).color);
    ok(!/27, 63, 139|59, 91, 219/.test(ink), "the “Call 1930” button is readable (no dark text on blue)");
    await primary.click(); // nothing typed, nobody called

    for (const a of ["view-ncrp", "view-letter"]) { await f.locator(`[data-act="${a}"]`).click({ timeout: 20000 }); await f.locator('#layer [data-act="close"]').click(); }
    await f.locator('label[for="reviewed"]').click(); await primary.click();
    await p.waitForURL(/login\.html/, { timeout: 10000 });
    ok(rows.cases.length === 0, "not signed in: nothing is saved, sign-in opens");
    await p.fill("#email", USER.email); await p.fill("#password", "secret123"); await p.click("#submit");
    await p.waitForURL(BASE + "/index.html#help", { timeout: 15000 }).catch(() => {});
    await p.waitForFunction(() => document.body.classList.contains("app-max"), null, { timeout: 5000 }).catch(() => {});
    ok(/#help$/.test(p.url()) && await p.evaluate(() => document.body.classList.contains("app-max")), `after signing in, the assistant opens again: ${p.url()}`);
    await f.locator('[data-act="view-letter"]').waitFor({ timeout: 15000 });
    ok(true, "at the same step, with the same case");
    if (!(await primary.count())) await f.locator('label[for="reviewed"]').click();
    await primary.click();
    await f.locator("text=/GH-\\d{4}-[A-Z0-9]{4}/").first().waitFor({ timeout: 15000 });
    const c = rows.cases[0] || {};
    ok(rows.cases.length === 1 && c.amount_inr === 25000 && c.ack_number === null && c.case_data && rows.case_events.length === 1, `the case is saved, without a 1930 number: ${c.case_id}`);
    ok(!refused.length, `the database accepts every column ${refused.join("; ")}`);
    ok(!errors.length, `no page errors ${errors.join("; ")}`);
  } catch (e) { ok(false, String(e).slice(0, 400)); }
  await b.close(); server.kill(); fake.close();
  console.log(failures ? `\n${failures} FAILED` : "\nALL PASSED");
  process.exit(failures ? 1 : 0);
})();
