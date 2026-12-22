// Renders infographic.html through the local website server (for its fonts, icons and data):
//   python3 server.py   then   node docs/infographic/render.js
const { chromium } = require("playwright"); const fs = require("fs"); const path = require("path");
const BASE = process.env.BASE || "http://localhost:8000/";
(async () => {
  let html = fs.readFileSync(path.join(__dirname, "infographic.html"), "utf8");
  html = html.replace("<!--ICONS-->", fs.readFileSync(path.join(__dirname, "../../site/assets/icons.svg"), "utf8"));
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 2 });
  await p.route(BASE + "infographic", (r) => r.fulfill({ body: html, contentType: "text/html" }));
  await p.goto(BASE + "infographic"); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  await p.screenshot({ path: path.join(__dirname, "golden-hour-infographic.png") });
  await p.pdf({ path: path.join(__dirname, "golden-hour-infographic.pdf"), width: "794px", height: "1123px", printBackground: true, pageRanges: "1" });
  await b.close(); console.log("written: golden-hour-infographic.png and .pdf");
})();
