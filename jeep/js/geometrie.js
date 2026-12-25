// Décodeur du format compact produit par generateur/reg.py : base64, gzip, plans d'octets, deltas zigzag.
import * as THREE from 'three';
const B64 = new Uint8Array(128); 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'.split('').forEach((c, i) => { B64[c.charCodeAt(0)] = i; });
function base64(morceaux, n) {
  const t = new Uint8Array(n); let o = 0; for (const m of morceaux) { t.set(m, o); o += m.length; } while (n && (t[n - 1] === 61 || t[n - 1] < 33)) n--;
  const s = new Uint8Array(Math.floor(n * 3 / 4)); for (let i = 0, j = 0; i < n; i += 4) { const v = B64[t[i]] << 18 | B64[t[i + 1]] << 12 | (i + 2 < n ? B64[t[i + 2]] << 6 : 0) | (i + 3 < n ? B64[t[i + 3]] : 0); s[j++] = v >> 16; if (j < s.length) s[j++] = v >> 8; if (j < s.length) s[j++] = v; } return s;
}
export async function chargerGeometrie(base, progres, leger = false) {
  const nom = leger ? 'geometrie_legere' : 'geometrie';
  const tete = await (await fetch(base + nom + '.json')).json();
  const total = tete.octets || 0; let recu = 0;
  const lire = async i => {      // le texte est réparti sur un ou plusieurs fichiers, lus ensemble
    const rep = await fetch(base + nom + (i ? '_' + (i + 1) : '') + '.txt'); if (!rep.ok) throw new Error('modèle introuvable (' + rep.status + ')');
    const lect = rep.body.getReader(), l = []; for (;;) { const { done, value } = await lect.read(); if (done) return l; l.push(value); recu += value.length; progres?.(recu, total); }
  };
  const morceaux = (await Promise.all(Array.from({ length: tete.n || 1 }, (_, i) => lire(i)))).flat();
  const gz = base64(morceaux, recu), brut = new Uint8Array(await new Response(new Blob([gz]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const { v: NV, i: NI, o: NO, f: NF } = tete; let o = 0; const plan = n => { const a = brut.subarray(o, o + n); o += n; return a; };
  const xyz = []; for (let k = 0; k < 3; k++) xyz.push([plan(NV), plan(NV), plan(NV)]);
  const nx = plan(NV), ny = plan(NV), nf = plan(NF), ix = [plan(NI), plan(NI), plan(NI)], oc = [plan(NO), plan(NO)]; let oo = 0, fo = 0;
  const zag = z => (z >>> 1) ^ -(z & 1);
  /** Occlusion (voiture montée, pièce seule) de nv sommets. */
  const occlusion = nv => { const a = new Uint8Array(nv * 2); for (let k = 0; k < 2; k++) { let s = 0; for (let i = 0; i < nv; i++) { s += zag(oc[k][oo + i]); a[i * 2 + k] = s * 255 / 63; } } oo += nv; return new THREE.BufferAttribute(a, 2, true); };
  let vo = 0, io = 0; const pieces = new Map();
  for (const p of tete.parts) {
    if (p.ref) {   // pièce identique ou symétrique : maillage recopié en place, avec sa propre occlusion
      const prims = pieces.get(p.ref).prims.map(([mat, g]) => { const q = new THREE.BufferGeometry(), A = g.attributes.position.array, B = g.attributes.normal.array, nv = A.length / 3, P = new Float32Array(A.length), N = new B.constructor(B.length), I = g.index.array, [tx, ty, tz] = [p.t[0] / 1000, p.t[2] / 1000, -p.t[1] / 1000], J = p.my < 0 ? new Uint16Array(I.length) : null;
        for (let i = 0; i < nv; i++) { P[i * 3] = A[i * 3] + tx; P[i * 3 + 1] = A[i * 3 + 1] + ty; P[i * 3 + 2] = A[i * 3 + 2] * p.my + tz; N[i * 4] = B[i * 4]; N[i * 4 + 1] = B[i * 4 + 1]; N[i * 4 + 2] = B[i * 4 + 2] * p.my; } if (J) for (let i = 0; i < I.length; i += 3) { J[i] = I[i]; J[i + 1] = I[i + 2]; J[i + 2] = I[i + 1]; }
        q.setAttribute('position', new THREE.BufferAttribute(P, 3)); q.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); q.setAttribute('ao', occlusion(nv)); q.setIndex(J ? new THREE.BufferAttribute(J, 1) : g.index); return [mat, q]; });
      pieces.set(p.id, { prims, bb: p.bb }); continue;
    }
    const prims = [];
    for (const [mat, nv, ni, ax, ay, az, ex, ey, ez, fine] of p.pr) {
      const pos = new Float32Array(nv * 3), nor = fine ? new Int16Array(nv * 4) : new Int8Array(nv * 4), M = fine ? 32767 : 127, idx = new Uint16Array(ni), mn = [ax, ay, az], et = [ex, ey, ez];
      const c = [0, 0, 0];
      for (let k = 0; k < 3; k++) { const [a, b, d] = xyz[k]; let s = 0; for (let i = 0; i < nv; i++) { const j = vo + i, z = a[j] | b[j] << 8 | d[j] << 16; s += (z >>> 1) ^ -(z & 1); c[k] = s; const w = mn[k] + s * et[k]; // mm -> m, repère three (X, Z, -Y)
        if (k === 0) pos[i * 3] = w / 1000; else if (k === 1) pos[i * 3 + 2] = -w / 1000; else pos[i * 3 + 1] = w / 1000; } }
      let sx = 0, sy = 0; for (let i = 0; i < nv; i++) { sx = (sx + zag(nx[vo + i])) << 24 >> 24; sy = (sy + zag(ny[vo + i])) << 24 >> 24; let x = sx / 127, y = sy / 127; if (fine) { const q = nf[fo + i]; x = (sx * 16 + (q & 15)) / 2047; y = (sy * 16 + (q >> 4)) / 2047; }
        const z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const t = x; x = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1); y = (1 - Math.abs(t)) * (y >= 0 ? 1 : -1); }
        const l = M / Math.hypot(x, y, z); nor[i * 4] = x * l; nor[i * 4 + 1] = z * l; nor[i * 4 + 2] = -y * l; } if (fine) fo += nv;
      let s = 0; for (let i = 0; i < ni; i++) { const j = io + i, z = ix[0][j] | ix[1][j] << 8 | ix[2][j] << 16; s += (z >>> 1) ^ -(z & 1); idx[i] = s; }
      vo += nv; io += ni; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 4, true)); g.setAttribute('ao', occlusion(nv)); g.setIndex(new THREE.BufferAttribute(idx, 1)); prims.push([mat, g]);
    }
    pieces.set(p.id, { prims, bb: p.bb });
  }
  pieces.sol = tete.sol; return pieces;
}
