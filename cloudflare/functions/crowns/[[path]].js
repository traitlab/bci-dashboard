// Serves the crown tiles from R2 with byte ranges, which PMTiles reads by.
const b64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const json = s => JSON.parse(new TextDecoder().decode(b64(s)));

// The Access token must be signed by this team for this application; a bare header proves nothing, e.g. on a preview hostname Access does not cover.
async function signedIn(token, env) {
  const [head, body, signature] = (token || '').split('.');
  if (!signature || !env.TEAM_DOMAIN || !env.ACCESS_AUD) return false;
  try {
    const { alg, kid } = json(head);
    const { keys } = await (await fetch(`${env.TEAM_DOMAIN}/cdn-cgi/access/certs`)).json();
    const jwk = keys.find(k => k.kid === kid);
    if (alg !== 'RS256' || !jwk) return false;
    const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
    if (!await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64(signature), new TextEncoder().encode(`${head}.${body}`))) return false;
    const claims = json(body);
    return claims.iss === env.TEAM_DOMAIN && [claims.aud].flat().includes(env.ACCESS_AUD) && claims.exp > Date.now() / 1000 && !(claims.nbf > Date.now() / 1000);
  } catch {
    return false;
  }
}

export async function onRequestGet({ params, request, env }) {
  if (!await signedIn(request.headers.get('Cf-Access-Jwt-Assertion'), env)) return new Response('Sign in required', { status: 403 });
  const object = await env.CROWNS.get(params.path.join('/'), { range: request.headers, onlyIf: request.headers });
  if (!object) return new Response('Not found', { status: 404 });
  const headers = new Headers({ etag: object.httpEtag, 'accept-ranges': 'bytes', 'cache-control': 'private, max-age=3600' });
  object.writeHttpMetadata(headers);
  if (!('body' in object)) return new Response(null, { status: 412, headers });
  if (!request.headers.has('range') || !object.range) return new Response(object.body, { headers });
  const r = object.range, offset = 'suffix' in r ? object.size - r.suffix : r.offset ?? 0, length = r.length ?? object.size - offset;
  headers.set('content-range', `bytes ${offset}-${offset + length - 1}/${object.size}`);
  return new Response(object.body, { status: 206, headers });
}
