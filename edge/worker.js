// Appuscholar edge script (Version 220).
// It runs in Cloudflare in front of app.appuscholar.com and does three things to every answer:
//   1. adds the security headers a browser takes more seriously than a <meta> tag (HSTS, no-sniff, referrer,
//      permissions, frame-ancestors);
//   2. for web pages, sends the page's own content policy as a real header, with 'unsafe-inline' taken out of
//      script-src and a fresh one-time nonce put in its place;
//   3. puts that same nonce on every inline <script> in the page, so the page's own code runs and a script planted
//      by someone else does not.
// Inline click handlers (onclick and the like) still work: script-src-attr keeps 'unsafe-inline' until they are converted.
// The policy text below is a copy of each page's <meta> policy. tests/test_v220_edge_front_door.py fails if a copy drifts.

export const POLICIES = {
  "/index.html": "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net https://unpkg.com https://www.gstatic.com; worker-src 'self' blob: https://cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; img-src 'self' data: blob: https:; media-src 'self' data: blob:; connect-src 'self' data: blob: https://api.openalex.org https://api.crossref.org https://eutils.ncbi.nlm.nih.gov https://doi.org https://openlibrary.org https://www.googleapis.com https://api.dictionaryapi.dev https://en.wiktionary.org https://generativelanguage.googleapis.com https://api.openai.com https://api.groq.com https://api.anthropic.com https://openrouter.ai https://api.deepseek.com https://identitytoolkit.googleapis.com https://securetoken.googleapis.com https://firestore.googleapis.com https://www.gstatic.com https://cdnjs.cloudflare.com https://cdn.jsdelivr.net https://unpkg.com; frame-src 'self' blob: data: https://appuscholar.firebaseapp.com; manifest-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'",
  "/auth.html": "default-src 'self'; script-src 'self' 'unsafe-inline' https://www.gstatic.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com https://firestore.googleapis.com https://www.gstatic.com; frame-src https://appuscholar.firebaseapp.com; object-src 'none'; base-uri 'self'; form-action 'self'",
  "/admin.html": "default-src 'self'; script-src 'self' 'unsafe-inline' https://www.gstatic.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com https://firestore.googleapis.com https://www.gstatic.com; frame-src https://appuscholar.firebaseapp.com; object-src 'none'; base-uri 'self'; form-action 'self'",
  "/form.html": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; img-src 'self' data: blob: https:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'",
  "/kit.html": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; img-src 'self' data: blob: https:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'",
};

export const SCRIPT_SELECTOR = 'script:not([src])';

export function makeNonce() {
  const b = new Uint8Array(16);
  crypto.getRandomValues(b);
  let s = '';
  for (const x of b) s += String.fromCharCode(x);
  return btoa(s);
}

export function policyFor(pathname) {
  let p = pathname.endsWith('/') ? '/index.html' : pathname;
  if (!/\.[a-z0-9]+$/i.test(p)) p += '.html'; // GitHub Pages serves /auth as auth.html
  return POLICIES[p] || POLICIES['/form.html']; // any other page gets the strictest copy
}

export function headerPolicy(metaPolicy, nonce) {
  const parts = metaPolicy.split(';').map(s => s.trim()).filter(Boolean);
  let changed = false;
  const out = parts.map(p => {
    if (p.startsWith('script-src ') && p.includes("'unsafe-inline'")) {
      changed = true;
      return p.replace("'unsafe-inline'", "'nonce-" + nonce + "'");
    }
    return p;
  });
  if (!changed) throw new Error("script-src has no 'unsafe-inline' to replace");
  out.push("script-src-attr 'unsafe-inline'");
  out.push("frame-ancestors 'self'");
  return out.join('; ');
}

export function addCommonHeaders(h) {
  h.set('Strict-Transport-Security', 'max-age=15552000');
  h.set('X-Content-Type-Options', 'nosniff');
  h.set('Referrer-Policy', 'strict-origin-when-cross-origin');
  h.set('Permissions-Policy', 'camera=(), geolocation=(), payment=(), usb=(), microphone=(self)');
}

export default {
  async fetch(request) {
    const res = await fetch(request);
    // Answers with no body to rewrite (HEAD, 304 not modified, redirects) pass through untouched: a fresh nonce on
    // a 304 would not match the page body the browser still holds.
    if (request.method === 'HEAD' || res.status === 304 || res.body === null || (res.status >= 300 && res.status < 400)) {
      const h = new Headers(res.headers);
      addCommonHeaders(h);
      return new Response(res.body, { status: res.status, statusText: res.statusText, headers: h });
    }
    const headers = new Headers(res.headers);
    addCommonHeaders(headers);
    const type = headers.get('content-type') || '';
    if (!type.includes('text/html')) {
      return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
    }
    let csp, nonce;
    try {
      nonce = makeNonce();
      csp = headerPolicy(policyFor(new URL(request.url).pathname), nonce);
    } catch (e) {
      return new Response(res.body, { status: res.status, statusText: res.statusText, headers }); // never leave the site blank
    }
    headers.set('Content-Security-Policy', csp);
    // The body changes on every request (new nonce), so it must not be revalidated against the origin's ETag.
    headers.delete('ETag');
    headers.delete('Last-Modified');
    headers.delete('Content-Length');
    headers.set('Cache-Control', 'no-cache');
    const page = new Response(res.body, { status: res.status, statusText: res.statusText, headers });
    return new HTMLRewriter()
      .on(SCRIPT_SELECTOR, { element(el) { el.setAttribute('nonce', nonce); } })
      .transform(page);
  },
};
