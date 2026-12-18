'use strict';
/**
 * Relais de lecture.
 *
 * Depuis une page HTTPS, un navigateur refuse de charger un flux servi en HTTP simple. Cette fonction va chercher
 * le flux à sa place et le lui ressert en HTTPS :  /api/relay?u=<adresse du flux>
 *
 * Elle ne relaie que :
 *   - une adresse de flux Xtream (/live, /movie, /series) sur un serveur autorisé ci-dessous ;
 *   - une adresse qu'elle a elle-même écrite dans une liste de lecture (morceaux vidéo), reconnue à sa signature.
 * Rien n'est enregistré : le flux ne fait que traverser.
 */
const crypto = require('crypto');
const dns = require('dns').promises;
const net = require('net');
const { Readable } = require('stream');

/** Serveurs autorisés (nom de machine, sans http:// ni port, séparés par des virgules) : variable RELAY_HOSTS sur Vercel. */
const HOSTS = new Set((process.env.RELAY_HOSTS || '').split(',').map(s => s.trim().toLowerCase()).filter(Boolean));
/** Clé qui signe les adresses des morceaux vidéo : variable RELAY_SECRET sur Vercel (jamais dans le code). */
const SECRET = process.env.RELAY_SECRET || '';
const ENTRY = /^\/(live|movie|series)\/[^/]+\/[^/]+\/[^/]+\.\w{2,5}$/;
const CHUNK = +process.env.RELAY_CHUNK || 16 * 1024 * 1024;   // un film est servi par tranches : aucune requête ne reste ouverte longtemps
const LOCAL_OK = process.env.RELAY_ALLOW_LOCAL === '1';   // tests sur le Mac uniquement

const sign = u => crypto.createHmac('sha256', SECRET).update(u).digest('base64url').slice(0, 27);
const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && crypto.timingSafeEqual(x, y); };
const wrap = u => '/api/relay?u=' + encodeURIComponent(u) + '&s=' + sign(u);

function isPublic(ip) {
  if (net.isIPv4(ip)) {
    const [a, b] = ip.split('.').map(Number);
    return !(a === 0 || a === 10 || a === 127 || (a === 100 && b >= 64 && b <= 127) || (a === 169 && b === 254) || (a === 172 && b >= 16 && b <= 31)
      || (a === 192 && (b === 168 || b === 0)) || (a === 198 && (b === 18 || b === 19)) || a >= 224);
  }
  const v = ip.toLowerCase();
  if (v.startsWith('::ffff:')) { const t = v.slice(7); return net.isIPv4(t) && isPublic(t); }
  return !(v === '::' || v === '::1' || /^f[cd]/.test(v) || /^fe[89ab]/.test(v) || v.startsWith('ff'));
}
/** Le relais ne doit jamais servir à atteindre une machine interne. */
async function reachable(hostname) {
  if (LOCAL_OK) return true;
  const h = hostname.replace(/^\[|\]$/g, '');
  if (net.isIP(h)) return isPublic(h);
  try { const l = await dns.lookup(h, { all: true }); return l.length > 0 && l.every(x => isPublic(x.address)); } catch (e) { return false; }
}

function deny(res, code, msg) {
  if (res.headersSent) return res.destroy();
  res.statusCode = code;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.end(JSON.stringify({ error: msg }));
}

/** Dans une liste de lecture, chaque adresse (morceau, sous-liste, clé) est réécrite pour repasser par le relais. */
function rewrite(text, base) {
  const abs = u => { try { const x = new URL(u, base); return /^https?:$/.test(x.protocol) ? wrap(x.href) : u; } catch (e) { return u; } };
  return text.split(/\r?\n/).map(line => {
    const t = line.trim();
    if (!t) return line;
    if (t[0] === '#') return line.replace(/URI="([^"]+)"/g, (m, u) => 'URI="' + abs(u) + '"');
    return abs(t);
  }).join('\n');
}

module.exports = async (req, res) => {
  try {
    if (req.method !== 'GET' && req.method !== 'HEAD') return deny(res, 405, 'Méthode refusée.');
    if (SECRET.length < 32 || !HOSTS.size) return deny(res, 503, 'Relais non configuré (RELAY_SECRET, RELAY_HOSTS).');
    // réservé aux pages de ce site : pas d'usage depuis un autre site
    const site = req.headers['sec-fetch-site'], host = String(req.headers['x-forwarded-host'] || req.headers.host || '');
    let fromHere = site === 'same-origin';
    if (!site) { try { fromHere = new URL(req.headers.referer).host === host; } catch (e) { fromHere = false; } }
    if (!fromHere) return deny(res, 403, 'Relais réservé à l\'application.');

    const q = new URL(req.url, 'http://x').searchParams, raw = q.get('u') || '';
    let cur;
    try { cur = new URL(raw); } catch (e) { return deny(res, 400, 'Adresse illisible.'); }
    if (!/^https?:$/.test(cur.protocol)) return deny(res, 400, 'Adresse illisible.');
    const signed = !!q.get('s') && same(q.get('s'), sign(raw));
    if (!signed && !(HOSTS.has(cur.hostname.toLowerCase()) && ENTRY.test(cur.pathname))) return deny(res, 403, 'Serveur non autorisé par le relais.');

    const ac = new AbortController();
    res.on('close', () => ac.abort());   // l'app ferme la lecture : on libère aussitôt la connexion au serveur
    const headers = { 'user-agent': req.headers['user-agent'] || 'VLC/3.0.20 LibVLC/3.0.20', accept: '*/*' };
    const r = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || '');
    if (r) { const a = +r[1], b = r[2] === '' ? Infinity : +r[2]; headers.range = `bytes=${a}-${Math.min(b, a + CHUNK - 1)}`; }

    let up;
    const timer = setTimeout(() => ac.abort(), 20000);
    try {
      for (let hop = 0; ; hop++) {
        if (hop > 5) return deny(res, 502, 'Trop de redirections.');
        if (!await reachable(cur.hostname)) return deny(res, 403, 'Adresse refusée.');
        up = await fetch(cur, { method: req.method, headers, redirect: 'manual', signal: ac.signal });
        const loc = up.headers.get('location');
        if (![301, 302, 303, 307, 308].includes(up.status) || !loc) break;
        if (up.body) up.body.cancel().catch(() => { });
        cur = new URL(loc, cur);
        if (!/^https?:$/.test(cur.protocol)) return deny(res, 502, 'Redirection illisible.');
      }
    } finally { clearTimeout(timer); }

    const type = (up.headers.get('content-type') || '').toLowerCase();
    res.statusCode = up.status;
    res.setHeader('Cache-Control', 'no-store');
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('Content-Security-Policy', "sandbox; default-src 'none'");

    if (up.ok && (type.includes('mpegurl') || /\.m3u8?$/i.test(cur.pathname))) {
      const text = await up.text();
      const list = text.trimStart().startsWith('#EXTM3U');
      res.setHeader('Content-Type', list ? 'application/vnd.apple.mpegurl' : 'text/plain; charset=utf-8');
      return res.end(req.method === 'HEAD' ? undefined : list ? rewrite(text, cur) : text);
    }

    res.setHeader('Content-Type', /^text\/html|javascript|xml/.test(type) ? 'text/plain; charset=utf-8' : (type || 'application/octet-stream'));
    for (const h of ['content-length', 'content-range', 'accept-ranges']) { const v = up.headers.get(h); if (v) res.setHeader(h, v); }
    if (req.method === 'HEAD' || !up.body) return res.end();
    const body = Readable.fromWeb(up.body);
    body.on('error', () => res.destroy());
    body.pipe(res);
  } catch (e) {
    deny(res, 502, 'Flux injoignable depuis le relais.');
  }
};
