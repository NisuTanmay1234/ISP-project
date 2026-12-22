# Privacy policy: Golden Hour Assistant

Last updated: 20 December 2026 · ISP138 Group 3

Golden Hour Assistant is a student project. Do not enter real banking credentials, OTPs, PINs, passwords, or full card details.

## What we collect
- **Sign-in.** Supabase Auth stores the email address and authentication data needed to sign in. If Google sign-in is enabled, Google may share basic profile information as described in the sign-in flow.
- **Cases.** When the live case-saving feature is enabled, the app stores case information you submit, such as incident details, transaction references, complaint acknowledgement numbers, case status, generated documents and case history, in the project's Supabase database.
- **Evidence.** If evidence upload is enabled, uploaded files are stored in a private Supabase Storage bucket with access restricted to the signed-in account that owns the case.
- **Usability testing.** Optional usability metrics may include language, device type, proof category, completion status, step timings and ease scores. Avoid including names or case details in test metrics.
- **Step 1 voice.** Talk mode uses your browser's own speech service (in Chrome, Google's). If the project team has switched on Sarvam AI, each spoken answer is recorded and sent to Sarvam AI to be turned into text, and the assistant's lines, which can repeat details such as the amount, are sent there to be spoken. The app does not store recordings. The page says so while you talk.
- **Voice and AI.** If an external voice or AI provider is configured, the information needed for that feature may be sent to that provider while it is used. Check the provider's own privacy terms.

## How access is restricted
Case, event and attachment records use Supabase Row Level Security so signed-in users can access only records associated with their own account. The API also validates the signed-in user's Supabase session. This is a student project and should not be treated as a bank, police or government reporting channel.

## What we do not ask for
Never share an OTP, UPI PIN, ATM PIN, password, CVV or full card number with the assistant or anyone claiming to help recover money. The assistant does not guarantee recovery of funds.

## Retention and deletion
Records remain in the project database until deleted through the app or by the project administrators. Contact the project team through the repository issues page to request help: https://github.com/NisuTanmay1234/ISP-project/issues.

## Services
The project uses Supabase for authentication, database, file storage and Edge Functions; GitHub for source code; and any optional voice or AI provider explicitly configured by the project team.

On the deployed site, when the team has set a Google Gemini key, the agents send the case details a person typed (story, amount, date, bank, UTR, payee) to Google's Gemini API to draft and check the documents. OTPs, PINs and passwords are hidden before anything is sent, and the keys (one per agent) are kept in the host's settings, never in the code. Without a key, nothing leaves our server: the agents use a model on our own computer or their built-in templates.

A question typed into the assistant ("Ask a question") is sent to Google's Gemini API the same way, when the team has set a key for it: with OTPs, PINs and passwords hidden and account numbers masked first, together with the matching passages from our own knowledge base. Your amount, bank and date are not sent: our code fills them into the answer afterwards. Without a key, the question stays on our server and the answer is a passage from the knowledge base.
