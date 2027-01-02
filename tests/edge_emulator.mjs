// Test helper for Version 220. Serves the repo folder through the real edge script (edge/worker.js), so a browser
// test sees the headers and nonces the live site will send. Usage: node tests/edge_emulator.mjs <port>
// Cloudflare's HTMLRewriter does not exist in Node, so a small stand-in adds the nonce by the same rule
// (every <script> without src). The real selector string is checked separately in the test.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const port = Number(process.argv[2] || 8766);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.webmanifest': 'application/manifest+json', '.mjs': 'application/javascript' };

globalThis.HTMLRewriter = class {
  on(sel, handler) { this.sel = sel; this.handler = handler; return this; }
  transform(res) {
    const handler = this.handler;
    const reader = res.body;
    return new Response(new ReadableStream({
      async start(ctrl) {
        const text = await new Response(reader).text();
        // Like a real HTML tokenizer: text inside comments, <script>, <style>, <textarea> and <title> is not read as
        // markup, so a "<script>" written inside a JavaScript string is left alone.
        const out = text.replace(/<!--[\s\S]*?-->|<script((?:\s[^>]*)?)>([\s\S]*?)<\/script\s*>|<style\b[\s\S]*?<\/style\s*>|<textarea\b[\s\S]*?<\/textarea\s*>|<title\b[\s\S]*?<\/title\s*>/gi, (m, attrs, body) => {
          if (attrs === undefined || /\ssrc\s*=/i.test(attrs)) return m;
          const set = {};
          handler.element({ setAttribute(k, v) { set[k] = v; } });
          return '<script' + Object.entries(set).map(([k, v]) => ' ' + k + '="' + v + '"').join('') + attrs + '>' + body + '</script>';
        });
        ctrl.enqueue(new TextEncoder().encode(out));
        ctrl.close();
      },
    }), { status: res.status, statusText: res.statusText, headers: res.headers });
  }
};

// The "origin" the script fetches from: files on disk.
globalThis.fetch = async (req) => {
  let p = decodeURIComponent(new URL(req.url).pathname);
  if (p.endsWith('/')) p += 'index.html';
  const f = path.join(root, p);
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return new Response('not found', { status: 404, headers: { 'content-type': 'text/plain' } });
  return new Response(fs.readFileSync(f), { status: 200, headers: { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' } });
};

const worker = (await import(pathToFileURL(path.join(root, 'edge', 'worker.js')).href)).default;
http.createServer(async (rq, rs) => {
  const res = await worker.fetch(new Request('http://localhost:' + port + rq.url));
  const h = {};
  res.headers.forEach((v, k) => { h[k] = v; });
  rs.writeHead(res.status, h);
  rs.end(Buffer.from(await res.arrayBuffer()));
}).listen(port, '127.0.0.1', () => console.log('ready ' + port));
