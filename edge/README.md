# The edge script

This folder holds one small script that runs in Cloudflare, in front of app.appuscholar.com. It sends stricter security headers and stops a script planted into the page from running. It holds no student data and keeps nothing between requests.

Nothing here is live until the site is on Cloudflare and the script is put on the route. The files are safe to keep in the repository before that.

## What the script does

1. Adds headers (on web pages only, not on images or scripts) that a browser takes more seriously than the rules inside the page: no-sniff, a referrer rule, a permissions rule, and a 180-day HTTPS-only rule. It does not cover other names of the domain, so email is untouched.
2. Sends each page's own content rule as a real header. In that header, script-src has no 'unsafe-inline'. It has a fresh one-time code (a nonce) that changes on every request.
3. Puts the same code on every script the page carries inside itself. The page's own code runs. A script planted by someone else has no code and is refused.
4. Adds frame-ancestors, so no other site can show the app inside its own page.

Click handlers written inside the page (onclick and the like) still work. That gap closes when they are converted, one screen at a time, in a later stage.

## Setup, on Dr Sharma's side

1. In Cloudflare, add appuscholar.com on the free plan. Before the name-server change, set SSL/TLS to Full (strict). The other modes can loop forever against GitHub Pages, and the HTTPS-only header would lock that loop in. Cloudflare lists the existing DNS records and the two name servers it wants. Send that list to Claude before changing anything. The email records must stay exactly as they are.
2. Only after that is checked, change the name servers at the domain registrar.
3. Put the script on the routes listed in wrangler.toml (the home page and the four other web pages only). Either paste worker.js into a new Worker in the dashboard and add those routes, or run `npx wrangler deploy` in this folder with an API token.
4. Check: open the app, press F12, choose Network, click the first request and look at the response headers. Content-Security-Policy must be there and its script-src must show `nonce-`.
5. If anything breaks, remove the route in the dashboard. The site goes back to how it is today shortly after.

## Keeping it in step

The policy text inside worker.js is a copy of the `<meta>` policy in each page. tests/test_v220_edge_front_door.py fails if the two differ. When a page's policy changes, copy the new text into POLICIES in worker.js.

The test runs the real worker.js behind a small stand-in for Cloudflare's page rewriter. The stand-in follows the same rule (every script without a src). The live rewriter can only be checked after deployment, with step 4.

## Known limits

- Browsers older than Chrome 75, Safari 15.4 or Firefox 105 ignore script-src-attr. On them the click handlers written inside the page would be blocked, and the app would not respond to taps. Old Android WebViews are the likely case. Decide before go-live whether that is acceptable. If not, the script can be rolled out to one page first.
- The script stops the page from being revalidated against the host's ETag, because the page body changes on every request. The service worker already covers offline use.
- A bookmarklet link on the citations screen cannot be clicked on the app page itself. It still works as a bookmark on other sites.
