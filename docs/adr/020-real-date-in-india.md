# 020. The app always uses the real date in India

Date: 22 Dec 2026 · Status: accepted (issue #79; replaces the demo clock)

## Context
The app ran on a fixed demo clock, 6 Jan 2027 10:30, so that the sample cases showed the RBI rules that start on
1 Jan 2027. On the live site this saved "today" as 6 Jan 2027, counted deadlines from January and refused real times.

## Decision
- "Today" is the real date and time in India (`server.now()`) in the web app, the website and the Streamlit version. There is no setting for it.
- The rules follow the **payment date**, as before: the 2017 circular before 1 Jan 2027, the 2027 directions from then on.
- The built-in samples move with the date (`demo.all_samples(today)`), so they always happened a day or two ago. "Before 2027" always stays a 2026 payment.
- The browser keeps the server's time moving while the page is open, and sends when each message was said, so "yesterday" keeps its meaning after midnight.
- A payment time that hasn't come yet is not noted: the assistant says so and asks again, instead of the review screen refusing it later.
- Tests set a fixed time with `GHA_TEST_NOW`. The hosted site ignores it.

## Consequences
- Until 1 Jan 2027 a demo shows the 2017 rules (3 working days), without the 5-day, 45-day and compensation rules.
- The files in `scenarios/` keep their written dates, some in January 2027. They are test data, used with a fixed date; uploading one of those
  screenshots before its date is refused as "after today".
