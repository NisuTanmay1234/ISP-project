// ─────────────────────────────────────────────────────────────
// EDIT THIS FILE. Everything team-specific on the site lives here.
// Anything still in [square brackets] shows on the page as a
// highlighted placeholder, so you can spot what is left to fill.
// ─────────────────────────────────────────────────────────────
window.SITE_CONFIG = {
  product: "Golden Hour Assistant",
  pitch:
    "Golden Hour Assistant helps people in India who have just lost money to an online payment scam. Talk to our AI assistant by voice or text, in English or Hindi, confirm a checked incident summary, and get clear next steps, complaint details, a bank letter and your deadlines.",

  members: [
    { name: "Kritika Lunkad", id: "AU2320067" },
    { name: "Hiya Shah", id: "AU2320026" },
    { name: "Nisarg Patel", id: "AU2340127" },
    { name: "Tanmay Ashiya", id: "AU2220079" },
  ],

  repoUrl: "https://github.com/NisuTanmay1234/ISP-project",
  wireframesUrl: "https://github.com/NisuTanmay1234/ISP-project/blob/main/docs/wireframes/Golden_Hour_Assistant_wireframes_v2.pdf",
  publicUrl: "https://nisutanmay1234.github.io/ISP-project/",
  slidesUrl: "",
  posterUrl: "",
  demoVideoUrl: "",

  // Supabase Auth: the team project with Google and email sign-in switched on.
  // The publishable key is intended for browser use; never expose secret/service_role keys.
  supabaseUrl: "https://xmltdfmchbohweeawjea.supabase.co",
  supabaseAnonKey: "sb_publishable_cic4T5T_J25_tBi5Z1Etug_7PZyBiVG",
  // Case-storage API in the ISP-project Supabase project (supabase/README.md). Not used by the
  // browser yet; it checks sign-ins from its own project, so move sign-in there before using it.
  apiUrl: "https://kfcejsatyzkudxedrgpg.supabase.co/functions/v1/golden-hour-api",

  requireLoginForSandbox: true,
};