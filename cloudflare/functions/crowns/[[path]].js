// Serves the crown tiles from R2 with byte ranges, which PMTiles reads by.
export async function onRequestGet({ params, request, env }) {
  // Access adds this header; without it the Access policy is missing, so refuse rather than publish the crowns.
  if (!request.headers.get('Cf-Access-Jwt-Assertion')) return new Response('Sign in required', { status: 403 });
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
