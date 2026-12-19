// ─────────────────────────────────────────────────────────────
// EDIT THIS FILE. Everything team-specific on the site lives here.
// Anything still in [square brackets] shows on the page as a
// highlighted placeholder, so you can spot what is left to fill.
// ─────────────────────────────────────────────────────────────
window.SITE_CONFIG = {
  product: "Golden Hour Assistant",
  // One sentence: what it does, for whom.
  pitch:
    "Golden Hour Assistant walks people in India who have just lost money to a UPI scam from the 1930 helpline call to a checked complaint, a bank letter and a deadline tracker, in seven steps they cannot skip.",

  team: "ISP138 Group 3",
  course: "ISP138 project showcase, December 2026",
  booth: "[Booth no.]",
  contactEmail: "[team-email@ahduni.edu.in]",

  // id = enrolment number. Add a role (e.g. role: "Extractor") to show it under the name.
  members: [
    { name: "Kritika Lunkad", id: "AU2320067" },
    { name: "Hiya Shah", id: "AU2320026" },
    { name: "Nisarg Patel", id: "AU2340127" },
    { name: "Tanmay Ashiya", id: "AU2220079" },
  ],

  repoUrl: "https://github.com/NisuTanmay1234/ISP-project",
  wireframesUrl: "https://github.com/NisuTanmay1234/ISP-project/blob/main/docs/wireframes/Golden_Hour_Assistant_wireframes_v2.pdf",

  // The public address of this site, for the QR code on the Team tab. A QR code that points to
  // localhost will not open on a visitor's phone. Leave "" to use the address the page is opened at.
  publicUrl: "",
  slidesUrl: "", // link to slides or poster PDF; leave "" to hide the button
  posterUrl: "",
  demoVideoUrl: "", // "" plays the screen recording in assets/demo.mp4; or a YouTube/Loom embed URL

  // Supabase Auth: Project Settings → API in the Supabase dashboard.
  // The anon key is safe to publish; never put the service_role key here.
  // The publishable key is meant to be public. Never put the secret / service_role key here.
  supabaseUrl: "https://xmltdfmchbohweeawjea.supabase.co",
  supabaseAnonKey: "sb_publishable_cic4T5T_J25_tBi5Z1Etug_7PZyBiVG",

  // false: anyone can type a case in the live sandbox. true: it needs a sign-in first.
  requireLoginForSandbox: false,
};
