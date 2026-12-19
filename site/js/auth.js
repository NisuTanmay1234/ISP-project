// Supabase Auth helpers shared by index.html and login.html.
(function () {
  const cfg = window.SITE_CONFIG || {};
  const configured = Boolean(cfg.supabaseUrl && cfg.supabaseAnonKey && window.supabase);
  const client = configured
    ? window.supabase.createClient(cfg.supabaseUrl, cfg.supabaseAnonKey, {
        auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
      })
    : null;

  window.Auth = {
    configured,
    client,
    async getUser() {
      if (!client) return null;
      const { data } = await client.auth.getSession();
      return data.session ? data.session.user : null;
    },
    onChange(cb) {
      if (!client) return;
      client.auth.onAuthStateChange((_evt, session) => cb(session ? session.user : null));
    },
    async signOut() {
      if (client) await client.auth.signOut();
    },
  };
})();
