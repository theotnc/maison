// Matériaux physiques. Chaque matière combine une couleur, une trame de relief posée sans dépliage
// (projection triplanaire dans le repère de la pièce au repos) et l'occlusion ambiante calculée à la génération.
import * as THREE from 'three';
const NOIR = '#050607';
/** Réglages communs à tous les matériaux : trames, force de l'occlusion, encrassement. */
export const communs = { trames: { value: null }, uOcc: { value: 1 }, uSale: { value: .22 }, uRebond: { value: 0 }, carteSol: { value: null }, cadreSol: { value: new THREE.Vector4(0, 0, 1, 1) } };
const TRAMES = ['grain', 'cuir', 'fonte', 'fin', 'tissu', 'maille', 'moquette', 'rouille', 'brosse', 'tache', 'laque'];
/** trame : [nom, taille du motif en mm, relief, variation de brillance, variation de teinte] ; s : part de poussière dans les creux ; laque : peau d'orange du vernis. */
function habiller(m, { t, s = 0, laque = 0, vitre = 0, proj } = {}) {
  const n = t ? TRAMES.indexOf(t[0]) : -1, D = m.defines = { ...m.defines };
  if (n >= 0) { D.TRAME = n; D.T_ECH = (1000 / t[1]).toFixed(4); D.T_REL = (t[2] ?? 1).toFixed(3); D.T_BRI = (t[3] ?? .1).toFixed(3); D.T_TEI = (t[4] ?? 0).toFixed(3); }
  if (s) D.SALE = s.toFixed(3); if (laque) D.LAQUE = laque.toFixed(3); if (vitre) D.VITRE = 1;
  m.userData.habit = { proj };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, communs); if (proj) { sh.uniforms.uProj = { value: proj.m }; sh.uniforms.uImage = proj.image; sh.uniforms.uEclat = proj.eclat || { value: 0 }; }
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 ao; varying vec2 vAo; varying vec3 vRepos; varying vec3 vNRepos; varying float vEcart; varying float vBas; varying vec3 vMonde;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvAo = ao; vNRepos = normal;\n#ifdef USE_INSTANCING\nvRepos = position * .012 + instanceMatrix[3].xyz * .7; vEcart = 0.; vBas = instanceMatrix[3].y; vMonde = (modelMatrix * instanceMatrix * vec4(position, 1.)).xyz;\n#else\nvRepos = position; vec3 pMonde = (modelMatrix * vec4(position, 1.)).xyz; vMonde = pMonde; vEcart = smoothstep(.012, .2, distance(pMonde, position)); vBas = position.y;\n#endif');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
precision highp sampler2DArray;
uniform sampler2DArray trames; uniform float uOcc, uSale, uRebond; uniform sampler2D carteSol; uniform vec4 cadreSol; varying vec3 vMonde; uniform mat4 modelViewMatrix;
varying vec2 vAo; varying vec3 vRepos; varying vec3 vNRepos; varying float vEcart; varying float vBas;
${proj ? 'uniform mat4 uProj; uniform sampler2D uImage; uniform float uEclat;' : ''}
vec3 tramePlis(float couche, float ech, out float var) {
  vec3 p = vRepos * ech, w = pow(abs(normalize(vNRepos)), vec3(5.)); w /= w.x + w.y + w.z;
  vec3 a = texture(trames, vec3(p.zy, couche)).rgb, b = texture(trames, vec3(p.xz + .37, couche)).rgb, c = texture(trames, vec3(p.xy + .71, couche)).rgb;
  var = a.b * w.x + b.b * w.y + c.b * w.z - .5; vec2 A = a.rg * 2. - 1., B = b.rg * 2. - 1., C = c.rg * 2. - 1.;
  return vec3(0., A.y, A.x) * w.x + vec3(B.x, 0., B.y) * w.y + vec3(C.x, C.y, 0.) * w.z;
}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
float occ = mix(vAo.y, vAo.x, (1. - vEcart) * uOcc);
occ += (1. - occ) * uRebond;
#ifdef VITRE
occ = 1.;
#endif
float tVar = 0.; vec3 tPlis = vec3(0.);
#ifdef TRAME
tPlis = tramePlis(float(TRAME), T_ECH, tVar) * T_REL; diffuseColor.rgb *= max(0., 1. + tVar * T_TEI * 2.);
#endif
#ifdef SALE
float salete = clamp(SALE * uSale * (1.15 - min(occ, mix(1., vAo.x, .8)) * .97) * (1.35 - smoothstep(.2, 1.1, vBas)), 0., .8); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.098, .086, .072), salete);
#endif
${proj ? 'vec4 iP = uProj * vec4(vRepos, 1.); vec4 iC = vec4(0.); if (iP.x > 0. && iP.x < 1. && iP.y > 0. && iP.y < 1. && abs(iP.z) < 1.) iC = texture2D(uImage, iP.xy); diffuseColor.rgb = mix(diffuseColor.rgb, iC.rgb, iC.a);' : ''}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor
#ifdef TRAME
 + tVar * T_BRI * 2.
#endif
 , .03, 1.);
#ifdef SALE
roughnessFactor = mix(roughnessFactor, .95, salete);
#endif`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
#ifdef SALE
metalnessFactor *= 1. - salete;
#endif`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
#ifdef TRAME
normal = normalize(normal + mat3(modelViewMatrix) * tPlis);
#endif`)
      .replace('#include <clearcoat_normal_fragment_maps>', `#include <clearcoat_normal_fragment_maps>
#if defined(LAQUE) && defined(USE_CLEARCOAT)
float lv; clearcoatNormal = normalize(clearcoatNormal + mat3(modelViewMatrix) * tramePlis(10., 22., lv) * LAQUE);
#endif`)
      .replace('#include <aomap_fragment>', `
reflectedLight.indirectDiffuse *= occ; reflectedLight.indirectDiffuse = mix(vec3(dot(reflectedLight.indirectDiffuse, vec3(.3, .59, .11))) * (diffuseColor.rgb + .02) / (dot(diffuseColor.rgb, vec3(.3, .59, .11)) + .02), reflectedLight.indirectDiffuse, smoothstep(.25, .95, occ) * .75); // à l'ombre, la lumière a déjà rebondi : elle perd le bleu du ciel
// ce que la surface reflète vers le bas est le sol proche, assombri par la voiture elle-même
vec3 rMonde = inverseTransformDirection(reflect(-geometryViewDir, geometryNormal), viewMatrix); float solR = 1.;
if (rMonde.y < -.01 && vMonde.y > 0.) { vec2 h = vMonde.xz - rMonde.xz * vMonde.y / rMonde.y, u = (h - cadreSol.xy) * cadreSol.zw; if (u.x > 0. && u.x < 1. && u.y > 0. && u.y < 1.) solR = 1. - texture2D(carteSol, vec2(u.x, 1. - u.y)).r * .92 * uOcc; }
reflectedLight.indirectSpecular *= mix(solR, 1., clamp(material.roughness * 1.6, 0., 1.));
#ifdef USE_CLEARCOAT
clearcoatSpecularIndirect *= smoothstep(0., .5, occ) * solR;
#endif
#ifdef USE_SHEEN
sheenSpecularIndirect *= occ;
#endif
#if defined(USE_ENVMAP) && defined(STANDARD)
reflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), occ, material.roughness);
#endif
${proj ? 'totalEmissiveRadiance += iC.rgb * iC.a * uEclat;' : ''}`);
    if (vitre) sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `vec3 refl = reflectedLight.directSpecular * .02 + reflectedLight.indirectSpecular; // le reflet du soleil sur une vitre est un point net, plus fin que la rugosité minimale du modèle
#ifdef USE_CLEARCOAT
refl = refl * (1. - material.clearcoat * Fcc) + (clearcoatSpecularDirect + clearcoatSpecularIndirect) * material.clearcoat;
#endif
float aV = clamp(diffuseColor.a + max(refl.r, max(refl.g, refl.b)) * 1.1, 0., 1.); gl_FragColor = vec4((totalDiffuse * diffuseColor.a + refl + totalEmissiveRadiance) / max(aV, .001), aV);`);
  };
  m.customProgramCacheKey = () => JSON.stringify(D) + !!proj; return m;
}
const S = (color, rough, metal = 0, o = {}, k) => habiller(new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, side: THREE.DoubleSide, ...o }), k);
const P = (color, rough, metal = 0, o = {}, k) => habiller(new THREE.MeshPhysicalMaterial({ color, roughness: rough, metalness: metal, side: THREE.DoubleSide, ...o }), k);
const V = (color, op, rough = .04, o = {}) => habiller(new THREE.MeshPhysicalMaterial({ color, roughness: rough, metalness: 0, transparent: true, opacity: op, side: THREE.FrontSide, depthWrite: false, ...o }), { vitre: 1 });
export function creerMateriaux() {
  const M = {
    // carrosserie
    peinture: P(NOIR, .5, 0, { clearcoat: 1, clearcoatRoughness: .02, specularIntensity: .25 }, { laque: .1, s: .22 }), peinture_int: P('#08090a', .42, 0, { clearcoat: .55, clearcoatRoughness: .22 }, { t: ['laque', 60, 1, .1], s: 1 }), peinture_noire: P('#0b0c0d', .5, .1, { clearcoat: .35, clearcoatRoughness: .3 }, { t: ['fonte', 90, .1, .18], s: 1.3 }), appret: S('#55595b', .7, .1, {}, { t: ['fonte', 60, .1, .1], s: 1 }), tole: S('#8f9498', .5, .55, {}, { t: ['tache', 120, 1, .25, .1], s: 1 }),
    fond_ambre: S('#e06a08', .22, .55), fond_rouge: S('#b0060c', .22, .55), fond_blanc: S('#e8ecee', .12, .95),
    chrome: S('#f0f2f3', .05, 1), reflecteur: S('#f4f6f7', .045, 1), miroir: S('#e9edf0', .015, 1), blanc_plaque: S('#d9d9d4', .35), jaune_plaque: S('#d9a900', .35), logo: S('#cfd3d6', .2, 1), enjoliveur: S('#b7bbbe', .26, .9, {}, { t: ['laque', 60, .6, .05] }),
    // plastiques, caoutchoucs
    plastique_noir: S('#101112', .56, 0, {}, { t: ['fonte', 26, .1, .12], s: 1 }), plastique_grain: S('#15181b', .54, 0, {}, { t: ['grain', 34, .3, .16], s: .25 }), plastique_mat: S('#141516', .78, 0, {}, { t: ['fin', 60, .5, .1], s: .8 }), plastique_gris: S('#33363a', .62, 0, {}, { t: ['grain', 34, .26, .12], s: .7 }), plastique_clair: S('#85837c', .62, 0, {}, { t: ['fonte', 40, .05, .1], s: .8 }), plastique_beige: S('#7c7364', .72, 0, {}, { t: ['grain', 34, .26, .1], s: .7 }), bakelite: S('#1c1917', .45, 0, {}, { t: ['fonte', 40, .08, .12], s: 1 }), plastique_translucide: V('#dcdfd2', .66, .4, { depthWrite: true }),
    planche: S('#2a2c2f', .7, 0, {}, { t: ['cuir', 46, .3, .14] }), garniture: S('#3a3c40', .74, 0, {}, { t: ['cuir', 40, .28, .12], s: .3 }), garniture_noire: S('#222427', .7, 0, {}, { t: ['cuir', 40, .3, .14], s: .3 }), bouton: S('#101113', .5, 0, {}, { t: ['fin', 40, .3, .08] }), laque_noire: P('#050506', .3, 0, { clearcoat: 1, clearcoatRoughness: .05 }),
    caoutchouc: S('#0c0c0c', .82, 0, {}, { t: ['fin', 70, .6, .1], s: 1 }), pneu: S('#0f1011', .82, 0, {}, { t: ['fin', 90, .5, .12, .12], s: .4 }), courroie: S('#131313', .8, 0, {}, { t: ['fin', 40, .6, .1], s: .5 }), joint_vitre: S('#0a0a0a', .66, 0, {}, { t: ['fin', 60, .35, .1] }),
    // optiques
    verre: V('#8fa89f', .1, .015), verre_teinte: V('#0a0e0d', .68, .012), verre_optique: V('#f2f6f7', .1, .03), rouge: V('#8c0009', .8, .07, { depthWrite: true }), ambre: V('#d25400', .84, .07, { depthWrite: true }), blanc_optique: V('#dfe2e2', .5, .1, { depthWrite: true }), verre_strie: V('#eef3f5', .16, .12), ampoule: V('#ffffff', .25, .03), catadioptre: P('#7a0108', .2, .15, { clearcoat: 1, clearcoatRoughness: .04 }, { t: ['maille', 30, 1.6, .1] }),
    // métaux
    acier: S('#a2a6a9', .38, .95, {}, { t: ['brosse', 60, .5, .16, .05], s: .6 }), acier_brut: S('#63666a', .5, .85, {}, { t: ['tache', 120, 1.4, .3, .22], s: 1.1 }), zinc: S('#b4b6b1', .36, .92, {}, { t: ['tache', 60, 1, .24, .1], s: .8 }), bichromate: S('#a88b45', .36, .9, {}, { t: ['tache', 60, 1, .24, .2], s: .7 }), alu: S('#a5a8ab', .42, .88, {}, { t: ['brosse', 60, .4, .14, .05], s: .8 }), alu_brut: S('#84878a', .52, .82, {}, { t: ['fonte', 44, .32, .16, .1], s: 1.1 }), alu_poli: S('#d4d7d9', .17, 1), jante: P('#aeb2b6', .33, .82, { clearcoat: .8, clearcoatRoughness: .1 }, { t: ['laque', 40, 1, .06], s: .5 }), fonte: S('#3b3937', .72, .5, {}, { t: ['fonte', 40, .42, .16, .2], s: 1.2 }), fonte_rouille: S('#5a3a28', .88, .25, {}, { t: ['rouille', 130, 2.4, .2, .8], s: .6 }), fonte_peinte: P('#0f1011', .5, .1, { clearcoat: .25, clearcoatRoughness: .4 }, { t: ['fonte', 44, .3, .14], s: 1.2 }), rouille: S('#653a22', .92, .12, {}, { t: ['rouille', 130, 2.4, .2, 1], s: .5 }), disque: S('#9a9c9e', .3, .95, {}, { t: ['brosse', 90, .5, .22, .1] }), cuivre: S('#a85f35', .34, .95, {}, { t: ['tache', 60, 1, .24, .2], s: .5 }), laiton: S('#b18c3f', .34, .95, {}, { t: ['tache', 60, 1, .24, .2], s: .5 }), plomb: S('#6c6f72', .58, .6, {}, { t: ['fonte', 40, .2, .1], s: .8 }), faisceau_alu: S('#9fa3a5', .5, .8, {}, { s: 1.3 }),
    // garnissage
    tissu: P('#3a3c40', 1, 0, { sheen: .22, sheenRoughness: .7, sheenColor: '#8a8d94', specularIntensity: .35 }, { t: ['tissu', 52, .85, .05, .95] }), tissu_fonce: P('#212327', 1, 0, { sheen: .16, sheenRoughness: .7, sheenColor: '#6b6e75', specularIntensity: .35 }, { t: ['maille', 48, .8, .05, .8] }), cuir: S('#1d1e20', .5, 0, {}, { t: ['cuir', 38, .34, .16] }), couture: S('#5a5d61', .8, 0, {}, { t: ['fin', 12, .8, .1] }), moquette: S('#1d1f21', 1, 0, {}, { t: ['moquette', 60, .6, .05, .7], s: .4 }), ciel: S('#a9a69d', 1, 0, {}, { t: ['fin', 50, .8, .05, .15] }), mousse: S('#1f1f20', 1, 0, {}, { t: ['moquette', 40, .7, .05, .5] }), feutre: S('#2a2926', 1, 0, {}, { t: ['moquette', 50, .6, .05, .7], s: 1 }), 
    joint: S('#2f4a63', .8, 0, {}, { s: .8 }), papier: S('#cbbf98', .95, 0, {}, { t: ['fin', 40, .8, .05, .2], s: .6 }), carton: S('#b07f2c', .9, 0, {}, { t: ['fin', 40, .8, .05, .3], s: .6 }), etiquette: S('#dcdcd6', .5), friction: S('#463a30', .95, 0, {}, { t: ['fonte', 30, .3, .1, .4], s: .6 }), graisse: S('#6b4e14', .3),
    cadran: S('#08090a', .7), blanc_cadran: S('#e4e6e0', .55, 0, { emissive: '#1c1d1a' }), afficheur: S('#4fd08a', .5, 0, { emissive: '#1f8a52', emissiveIntensity: .9 }), verre_combine: V('#ffffff', .02, .03), grille_hp: S('#101112', .7, 0, {}, { t: ['maille', 22, 1.6, .1, .6] }),
    fil: S('#141416', .62, 0, {}, { t: ['fin', 20, .3, .1], s: .7 }), gaine: S('#0f1011', .7, 0, {}, { s: .8 }), fil_rouge: S('#7a100d', .55, 0, {}, { s: .7 }), ecran: P('#07090a', .22, 0, { clearcoat: 1, clearcoatRoughness: .04 }), aiguille: S('#e04a08', .5, 0, { emissive: '#4a1200' }), jaune: S('#c99a10', .5, 0, {}, { s: .7 }), blanc: S('#d6d6d1', .5, 0, {}, { s: .7 }), bleu: S('#1c4f9c', .5, 0, {}, { s: .7 }), vert: S('#2d7a3c', .5, 0, {}, { s: .7 }), beton: S('#8a8a86', .95)
  };
  for (const k in M) M[k].name = k; return M;
}
/** Copie d'un matériau : clone() ne reprend pas l'habillage. */
export function copie(m) { const c = m.clone(); c.onBeforeCompile = m.onBeforeCompile; c.customProgramCacheKey = m.customProgramCacheKey; c.defines = { ...m.defines }; return c; }
/** Charge les trames (images empilées de 512 px) dans une texture en couches. */
export async function chargerTrames(url, renderer) {
  const bm = await createImageBitmap(await (await fetch(url)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), n = bm.height / bm.width, w = bm.width, c = document.createElement('canvas'); c.width = w; c.height = bm.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(bm, 0, 0); const d = x.getImageData(0, 0, w, bm.height).data;
  const t = new THREE.DataArrayTexture(new Uint8Array(d.buffer), w, w, n); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; communs.trames.value = t; return t;
}
