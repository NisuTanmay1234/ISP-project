/* Most browser suites are written for the fixed demo date: the server must run with GHA_TEST_NOW=2027-01-06T10:30
 * (README, browser tests). Started without it, dates like "1 April 2027" are in the future and the suites fail in
 * confusing places, so they stop here with the reason instead. */
module.exports = async function needsFixedDate(base) {
  let today = "";
  try { today = String((await (await fetch(base + "/api/config")).json()).today || ""); } catch (e) { return; } // the suite reports the server itself
  if (!today.startsWith("2027-01-06")) {
    console.log(`NOT RUN  this suite expects the fixed demo date. Start the server with\n` +
      `  GHA_TEST_NOW=2027-01-06T10:30 python3 server.py\n(the server says today is ${today}).`);
    process.exit(2);
  }
};
