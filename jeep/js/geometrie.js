// Décodeur du format compact produit par generateur/reg.py : base64, gzip, plans d'octets, deltas zigzag.
import * as THREE from 'three';
const B64 = new Uint8Array(128); 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'.split('').forEach((c, i) => { B64[c.charCodeAt(0)] = i; });
function base64(morceaux, n) {
  const t = new Uint8Array(n); let o = 0; for (const m of morceaux) { t.set(m, o); o += m.length; } while (n && (t[n - 1] === 61 || t[n - 1] < 33)) n--;
  const s = new Uint8Array(Math.floor(n * 3 / 4)); for (let i = 0, j = 0; i < n; i += 4) { const v = B64[t[i]] << 18 | B64[t[i + 1]] << 12 | (i + 2 < n ? B64[t[i + 2]] << 6 : 0) | (i + 3 < n ? B64[t[i + 3]] : 0); s[j++] = v >> 16; if (j < s.length) s[j++] = v >> 8; if (j < s.length) s[j++] = v; } return s;
}
export async function chargerGeometrie(base, progres) {
  const tete = await (await fetch(base + 'geometrie.json')).json();
  const rep = await fetch(base + 'geometrie.txt'); if (!rep.ok) throw new Error('modèle introuvable (' + rep.status + ')');
  const total = tete.octets || 0, lect = rep.body.getReader(), morceaux = []; let recu = 0;
  for (;;) { const { done, value } = await lect.read(); if (done) break; morceaux.push(value); recu += value.length; progres?.(recu, total); }
  const gz = base64(morceaux, recu), brut = new Uint8Array(await new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const { v: NV, i: NI } = tete; let o = 0; const plan = n => { const a = brut.subarray(o, o + n); o += n; return a; };
  const xyz = []; for (let k = 0; k < 3; k++) xyz.push([plan(NV), plan(NV), plan(NV)]);
  const nx = plan(NV), ny = plan(NV), ix = [plan(NI), plan(NI), plan(NI)];
  let vo = 0, io = 0; const pieces = new Map();
  for (const p of tete.parts) {
    if (p.ref) { pieces.set(p.id, { prims: pieces.get(p.ref).prims, bb: p.bb, my: p.my, t: p.t }); continue; }
    const prims = [];
    for (const [mat, nv, ni, ax, ay, az, ex, ey, ez] of p.pr) {
      const pos = new Float32Array(nv * 3), nor = new Int8Array(nv * 4), idx = new Uint16Array(ni), mn = [ax, ay, az], et = [ex, ey, ez];
      const c = [0, 0, 0];
      for (let k = 0; k < 3; k++) { const [a, b, d] = xyz[k]; let s = 0; for (let i = 0; i < nv; i++) { const j = vo + i, z = a[j] | b[j] << 8 | d[j] << 16; s += (z >>> 1) ^ -(z & 1); c[k] = s; const w = mn[k] + s / 65535 * et[k]; // mm -> m, repère three (X, Z, -Y)
        if (k === 0) pos[i * 3] = w / 1000; else if (k === 1) pos[i * 3 + 2] = -w / 1000; else pos[i * 3 + 1] = w / 1000; } }
      for (let i = 0; i < nv; i++) { let x = (nx[vo + i] << 24 >> 24) / 127, y = (ny[vo + i] << 24 >> 24) / 127, z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const t = x; x = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1); y = (1 - Math.abs(t)) * (y >= 0 ? 1 : -1); }
        const l = 127 / Math.hypot(x, y, z); nor[i * 4] = x * l; nor[i * 4 + 1] = z * l; nor[i * 4 + 2] = -y * l; }
      let s = 0; for (let i = 0; i < ni; i++) { const j = io + i, z = ix[0][j] | ix[1][j] << 8 | ix[2][j] << 16; s += (z >>> 1) ^ -(z & 1); idx[i] = s; }
      vo += nv; io += ni; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 4, true)); g.setIndex(new THREE.BufferAttribute(idx, 1)); prims.push([mat, g]);
    }
    pieces.set(p.id, { prims, bb: p.bb });
  }
  return pieces;
}

/** Applique à un maillage la symétrie / translation d'une pièce qui réutilise la géométrie d'une autre. */
export function poserRef(mesh, piece) {
  if (!piece.t) return mesh;
  mesh.scale.z = piece.my; mesh.position.set(piece.t[0] / 1000, piece.t[2] / 1000, -piece.t[1] / 1000); return mesh;
}
