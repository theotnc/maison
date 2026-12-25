// Matériaux physiques. Chaque matière combine une couleur, une trame de relief posée sans dépliage
// (projection triplanaire dans le repère de la pièce au repos) et l'occlusion ambiante calculée à la génération.
import * as THREE from 'three';
const NOIR = '#050607';
/** Réglages communs à tous les matériaux : trames, force de l'occlusion, encrassement. */
export const communs = { trames: { value: null }, uOcc: { value: 1 }, uSale: { value: .24 }, uPatine: { value: .85 }, uRebond: { value: 0 }, carteSol: { value: null }, cadreSol: { value: new THREE.Vector4(0, 0, 1, 1) } };
const TRAMES = ['grain', 'cuir', 'fonte', 'fin', 'tissu', 'maille', 'moquette', 'rouille', 'brosse', 'tache', 'laque', 'rayure', 'voile', 'salissure'];
/** État de la carrosserie : [patine de la peinture, encrassement des autres matières]. */
export const ETATS = { propre: ['Lavée', .3, .1], usage: ["D'usage", .85, .24], sale: ['Sale', 2.3, .75] };
/** trame : [nom, taille du motif en mm, relief, variation de brillance, variation de teinte] ; s : part de poussière dans les creux ; laque : peau d'orange du vernis ; usure : patine (rayures, voile, projections) ; roue : 1 pneu, 2 jante ; boue : projections autour des roues. */
function habiller(m, { t, s = 0, laque = 0, vitre = 0, usure = 0, roue = 0, boue = s >= .5, proj } = {}) {
  const n = t ? TRAMES.indexOf(t[0]) : -1, D = m.defines = { ...m.defines };
  if (n >= 0) { D.TRAME = n; D.T_ECH = (1000 / t[1]).toFixed(4); D.T_REL = (t[2] ?? 1).toFixed(3); D.T_BRI = (t[3] ?? .1).toFixed(3); D.T_TEI = (t[4] ?? 0).toFixed(3); }
  if (s) D.SALE = s.toFixed(3); if (laque) D.LAQUE = laque.toFixed(3); if (vitre) D.VITRE = 1; if (usure) D.USURE = usure.toFixed(3); if (roue) D.ROUE = roue; if (boue) D.BOUE = 1;
  m.userData.habit = { proj };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, communs); if (proj) { sh.uniforms.uProj = { value: proj.m }; sh.uniforms.uImage = proj.image; sh.uniforms.uEclat = proj.eclat || { value: 0 }; }
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 ao; varying vec2 vAo; varying vec3 vRepos; varying vec3 vNRepos; varying float vEcart; varying float vBas; varying float vLong; varying vec3 vMonde;')
      .replace('#include <project_vertex>', `#include <project_vertex>
#if defined(ROUE) && ROUE == 1
{ // pneu posé : l'appui s'aplatit et le flanc gonfle ; rien ne bouge dès que la roue quitte sa place
  vec3 c0 = vec3(position.x > 1.3 ? 2.576 : 0., .354, position.z > 0. ? .739 : -.739); float pose = (1. - smoothstep(.002, .03, distance((modelMatrix * vec4(c0, 1.)).xyz, c0))) * step(.6, abs(position.z)) * step(length(position.xy - c0.xy), .37);
  vec4 pm = modelMatrix * vec4(transformed, 1.); float ap = 1. - smoothstep(.0, .17, pm.y); pm.z += (pm.z - c0.z) * .085 * ap * ap * pose; pm.y = mix(pm.y, .5 * (pm.y + sqrt(pm.y * pm.y + .00002)) , pose); mvPosition = viewMatrix * pm; gl_Position = projectionMatrix * mvPosition;
}
#endif`)
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvAo = ao; vNRepos = normal;\n#ifdef USE_INSTANCING\nvRepos = position * .012 + instanceMatrix[3].xyz * .7; vEcart = 0.; vBas = instanceMatrix[3].y; vLong = instanceMatrix[3].x; vMonde = (modelMatrix * instanceMatrix * vec4(position, 1.)).xyz;\n#else\nvRepos = position; vec3 pMonde = (modelMatrix * vec4(position, 1.)).xyz; vMonde = pMonde; vEcart = smoothstep(.012, .2, distance(pMonde, position)); vBas = position.y; vLong = position.x;\n#endif');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
precision highp sampler2DArray;
uniform sampler2DArray trames; uniform float uOcc, uSale, uRebond, uPatine; uniform sampler2D carteSol; uniform vec4 cadreSol; varying vec3 vMonde; uniform mat4 modelViewMatrix;
varying vec2 vAo; varying vec3 vRepos; varying vec3 vNRepos; varying float vEcart; varying float vBas; varying float vLong;
${proj ? 'uniform mat4 uProj; uniform sampler2D uImage; uniform float uEclat;' : ''}
vec3 tramePlis(float couche, float ech, out float var) {
  vec3 p = vRepos * ech, w = pow(abs(normalize(vNRepos)), vec3(5.)); w /= w.x + w.y + w.z;
  vec3 a = texture(trames, vec3(p.zy, couche)).rgb, b = texture(trames, vec3(p.xz + .37, couche)).rgb, c = texture(trames, vec3(p.xy + .71, couche)).rgb;
  var = a.b * w.x + b.b * w.y + c.b * w.z - .5; vec2 A = a.rg * 2. - 1., B = b.rg * 2. - 1., C = c.rg * 2. - 1.;
  return vec3(0., A.y, A.x) * w.x + vec3(B.x, 0., B.y) * w.y + vec3(C.x, C.y, 0.) * w.z;
}
#if defined(USURE) || defined(BOUE) || defined(ROUE)
vec3 trameBrute(float couche, vec3 p) { vec3 w = pow(abs(normalize(vNRepos)), vec3(5.)); w /= w.x + w.y + w.z; return texture(trames, vec3(p.zy, couche)).rgb * w.x + texture(trames, vec3(p.xz + .37, couche)).rgb * w.y + texture(trames, vec3(p.xy + .71, couche)).rgb * w.z; }
#endif
float fBoue = 0., fRoue = 0.;
#ifdef USURE
float uFilm = 0., uMat = 0., uEclatP = 0.; vec3 uPlis = vec3(0.);
#endif`)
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
#if defined(BOUE) || defined(ROUE)
{ // les roues projettent : boue séchée, poussière et gouttes autour de chaque essieu
  float dx = min(abs(vLong), abs(vLong - 2.576)), niv = min(uSale * 3.2, 1.7), zone = max((1. - smoothstep(.36, .7, dx)) * (1. - smoothstep(.62, .98, vBas)), .75 * (1. - smoothstep(.40, .62, vBas))); // et tout ce qui est bas sous la caisse
  if (zone * niv > .01) {
    vec3 g1 = trameBrute(13., vRepos * 2.1), g2 = trameBrute(13., vRepos.yzx * .83 + .31); float nu = clamp(.5 + (trameBrute(12., vRepos * 1.3).b - .5) * 2.4, 0., 1.), creux = 1. - min(occ, vAo.x);
#if !defined(ROUE)
    diffuseColor.rgb *= 1. - .5 * zone * min(niv, 1.) * (.35 + .65 * nu); // les métaux clairs se ternissent
    fBoue = zone * niv * (.14 + .38 * nu * nu + .5 * g1.g + .2 * g2.g + .22 * creux);
#elif ROUE == 1
    vec2 d = vRepos.xy - vec2(vRepos.x > 1.3 ? 2.576 : 0., .354); float r = length(d), zz = abs(abs(vRepos.z) - .739), haut = zz < .0776 ? .359 - .0055 * pow(zz / .0776, 2.) : .3535 - .0265 * pow((zz - .0776) / .0278, 2.4);
    float route = step(.6, abs(vRepos.z)), bande = smoothstep(.326, .338, r), fond = bande * smoothstep(.0022, .0062, haut - r), raies = texture(trames, vec3(d / max(r, .01) * .85 + .13, 12.)).b - .5, cercles = texture(trames, vec3(r * 4.3, .37 + vRepos.x * .02, 12.)).b - .5;
    float fin = clamp(.5 + (trameBrute(9., vRepos * 7.).b - .5) * 2.2, 0., 1.), flancP = (1. - bande) * (.02 + .20 * nu * fin + .09 * fin * fin + max(raies, 0.) * .42 * (.3 + fin) + max(cercles, 0.) * .5 * (.3 + fin) + smoothstep(.285, .328, r) * (.05 + .24 * nu) + (1. - smoothstep(.206, .226, r)) * .24 + .34 * g1.g + .12 * g2.g);
    fBoue = niv * route * (flancP + fond * (.42 + .6 * nu) + bande * (1. - fond) * (.05 + .16 * nu * fin + .3 * g1.g)); fBoue = clamp(fBoue, 0., .93);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.036, .034, .031), route * min(niv, 1.) * (.35 + .5 * bande * (1. - fond))); // gomme passée, grisée par la route
    float lourd; tPlis = mix(tPlis, tramePlis(7., 13., lourd) * 1.5, clamp(fBoue * 1.1, 0., 1.)); fBoue *= 1. + lourd * .5;
#else
    vec2 d = vRepos.xy - vec2(vRepos.x > 1.3 ? 2.576 : 0., .354); float r = length(d), avant = step(vRepos.x, 1.3), raies = texture(trames, vec3(d / max(r, .01) * .7 + .41, 12.)).b - .5, face = smoothstep(.742, .77, abs(vRepos.z)), champ = 1. - abs(normalize(vNRepos).z);
    float frein = clamp(niv * (.5 + .22 * avant) * (creux * 1.8 + (1. - face) * .95 + champ * .4 + .02 + max(raies, 0.) * .5 + .35 * nu * (1. - smoothstep(.06, .17, r))), 0., .88); // poussière de frein : brune, dans les creux et contre le moyeu
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.052, .042, .034), frein); fBoue = clamp(niv * (.02 + .09 * nu * nu + .5 * g1.g + .3 * g2.g + .22 * creux * nu), 0., .85);
    float bord = smoothstep(.197, .2, r) * smoothstep(.55, .75, texture(trames, vec3(d * 1.9 + vRepos.x * .37 + step(0., vRepos.z) * .5, 12.)).b) * min(niv, 1.); // frottements de trottoir
    float gr; tPlis = mix(tPlis, tramePlis(8., 26., gr) * 2.2, bord * .8); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.24, .245, .25) * (1. + gr), bord * .7); fRoue = max(frein, bord * .8);
#endif
    fBoue = clamp(fBoue, 0., .92); diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(.115, .095, .073), vec3(.185, .16, .127), nu), fBoue);
  }
}
#endif
#ifdef USURE
{ // patine : le vernis perd son poli par plaques, la route se dépose en bas de caisse, à l'arrière et derrière les roues
  float hautP = smoothstep(.45, .97, normalize(vNRepos).y), flanc = 1. - abs(normalize(vNRepos).y), v1, v2, v3;
  vec3 onde = tramePlis(12., .714, v1), fines = tramePlis(11., 6.4, v2); vec3 sal = trameBrute(13., vRepos * 1.43), sal2 = trameBrute(13., vRepos.zyx * .61 + .23);
  float nap = trameBrute(12., vRepos * .27 + .4).b - .5, coule = trameBrute(12., vRepos * vec3(2.6, .22, 2.6)).b - .5; v3 = clamp(.5 + v1 * 1.1 + nap * 1.3, 0., 1.);
  float roue = max(exp(-pow((vRepos.x - .62) / .30, 2.)), exp(-pow((vRepos.x - 3.12) / .26, 2.))), bas = 1. - smoothstep(.30, .74 + .22 * roue + coule * .5, vBas), ar = smoothstep(3.2, 3.36, vRepos.x) * (1. - smoothstep(.75, 1.5, vBas));
  float rr = length(vec2(min(abs(vRepos.x), abs(vRepos.x - 2.576)), vBas - .354)), arc = (1. - smoothstep(.44, .66, rr + v1 * .25)) * (1. - smoothstep(.62, 1., vBas)); // lèvre des passages de roue
  uFilm = USURE * uPatine * (arc * (.14 + .42 * v3 + .55 * sal.g + .12 * sal2.g + .5 * trameBrute(13., vRepos * 3.1).g) + bas * (.10 + .34 * v3) + ar * (.05 + .12 * v3) + flanc * max(coule, 0.) * .07 * (.35 + bas) + hautP * (.012 + .05 * v3) + sal.g * (.10 + .55 * bas + .16 * ar) + sal2.g * .5 * bas);
  uMat = USURE * uPatine * (.018 + .15 * v3 * v3 + max(v2, 0.) * .035 + sal.r * (.10 + .16 * hautP));
  float nez = max(hautP * (1. - smoothstep(-.52, -.12, vRepos.x)), (1. - hautP) * (1. - smoothstep(-.72, -.56, vRepos.x))) + .3 * bas * roue; uEclatP = clamp(smoothstep(.45, .7, sal2.b * step(.0, vRepos.y)) * nez * min(uPatine, 1.4), 0., 1.);
  uPlis = onde * .010 * USURE + fines * .028 * USURE * min(uPatine, 1.3); uFilm = clamp(uFilm, 0., .9);
  diffuseColor.rgb = mix(mix(diffuseColor.rgb, vec3(.21, .185, .15), uFilm * uFilm * .42 + uFilm * .05), vec3(.23, .235, .23), uEclatP);
}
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
#endif
roughnessFactor = mix(roughnessFactor, .97, max(fBoue, fRoue * .7));
#ifdef USURE
roughnessFactor = clamp(roughnessFactor + uFilm * .5, .03, 1.);
#endif`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
#ifdef USE_CLEARCOAT
material.clearcoat *= 1. - max(fBoue, fRoue) * .9; material.clearcoatRoughness = clamp(material.clearcoatRoughness + max(fBoue, fRoue) * .5, .0525, .9);
#endif
#if defined(USURE) && defined(USE_CLEARCOAT)
material.clearcoatRoughness = clamp(material.clearcoatRoughness + uMat + uFilm * .9 + uEclatP * .5, .0525, .9); material.clearcoat *= (1. - uFilm * .75) * (1. - uEclatP * .85);
#endif`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
#ifdef SALE
metalnessFactor *= 1. - salete;
#endif
metalnessFactor *= 1. - max(fBoue, fRoue * .9);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
#ifdef TRAME
normal = normalize(normal + mat3(modelViewMatrix) * tPlis);
#endif`)
      .replace('#include <clearcoat_normal_fragment_maps>', `#include <clearcoat_normal_fragment_maps>
#if defined(LAQUE) && defined(USE_CLEARCOAT)
float lv; clearcoatNormal = normalize(clearcoatNormal + mat3(modelViewMatrix) * tramePlis(10., 22., lv) * LAQUE);
#endif
#if defined(USURE) && defined(USE_CLEARCOAT)
clearcoatNormal = normalize(clearcoatNormal + mat3(modelViewMatrix) * uPlis);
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
    peinture: P(NOIR, .5, 0, { clearcoat: 1, clearcoatRoughness: .02, specularIntensity: .12 }, { laque: .1, usure: 1 }), peinture_int: P('#08090a', .42, 0, { clearcoat: .55, clearcoatRoughness: .22 }, { t: ['laque', 60, 1, .1], s: 1 }), peinture_noire: P('#0b0c0d', .5, .1, { clearcoat: .35, clearcoatRoughness: .3 }, { t: ['fonte', 90, .1, .18], s: 1.3 }), appret: S('#55595b', .7, .1, {}, { t: ['fonte', 60, .1, .1], s: 1 }), tole: S('#8f9498', .5, .55, {}, { t: ['tache', 120, 1, .25, .1], s: 1 }),
    fond_ambre: S('#e06a08', .22, .55), fond_rouge: S('#b0060c', .22, .55), fond_blanc: S('#e8ecee', .12, .95),
    chrome: S('#f0f2f3', .05, 1), reflecteur: S('#f4f6f7', .045, 1), miroir: S('#e9edf0', .015, 1), blanc_plaque: S('#d9d9d4', .35), jaune_plaque: S('#d9a900', .35), logo: S('#cfd3d6', .2, 1), enjoliveur: S('#b7bbbe', .26, .9, {}, { t: ['laque', 60, .6, .05] }),
    // plastiques, caoutchoucs
    plastique_noir: S('#101112', .56, 0, {}, { t: ['fonte', 26, .1, .12], s: 1 }), plastique_grain: S('#15181b', .54, 0, {}, { t: ['grain', 34, .3, .16], s: .25, boue: true }), plastique_mat: S('#141516', .78, 0, {}, { t: ['fin', 60, .5, .1], s: .8 }), plastique_gris: S('#33363a', .62, 0, {}, { t: ['grain', 34, .26, .12], s: .7 }), plastique_clair: S('#85837c', .62, 0, {}, { t: ['fonte', 40, .05, .1], s: .8 }), plastique_beige: S('#7c7364', .72, 0, {}, { t: ['grain', 34, .26, .1], s: .7 }), bakelite: S('#1c1917', .45, 0, {}, { t: ['fonte', 40, .08, .12], s: 1 }), plastique_translucide: V('#dcdfd2', .66, .4, { depthWrite: true }),
    planche: S('#2a2c2f', .7, 0, {}, { t: ['cuir', 46, .3, .14] }), garniture: S('#3a3c40', .74, 0, {}, { t: ['cuir', 40, .28, .12], s: .3 }), garniture_noire: S('#222427', .7, 0, {}, { t: ['cuir', 40, .3, .14], s: .3 }), bouton: S('#101113', .5, 0, {}, { t: ['fin', 40, .3, .08] }), laque_noire: P('#050506', .3, 0, { clearcoat: 1, clearcoatRoughness: .05 }),
    caoutchouc: S('#0c0c0c', .82, 0, {}, { t: ['fin', 70, .6, .1], s: 1 }), pneu: S('#0f1011', .82, 0, {}, { t: ['fin', 90, .5, .12, .12], s: .4, roue: 1 }), courroie: S('#131313', .8, 0, {}, { t: ['fin', 40, .6, .1], s: .5 }), joint_vitre: S('#0a0a0a', .66, 0, {}, { t: ['fin', 60, .35, .1] }),
    // optiques
    verre: V('#8fa89f', .1, .015), verre_teinte: V('#0a0e0d', .68, .012), verre_optique: V('#f2f6f7', .1, .03), rouge: V('#8c0009', .8, .07, { depthWrite: true }), ambre: V('#d25400', .84, .07, { depthWrite: true }), blanc_optique: V('#dfe2e2', .5, .1, { depthWrite: true }), verre_strie: V('#eef3f5', .16, .12), ampoule: V('#ffffff', .25, .03), catadioptre: P('#7a0108', .2, .15, { clearcoat: 1, clearcoatRoughness: .04 }, { t: ['maille', 30, 1.6, .1] }),
    // métaux
    acier: S('#a2a6a9', .38, .95, {}, { t: ['brosse', 60, .5, .16, .05], s: .6 }), acier_brut: S('#63666a', .5, .85, {}, { t: ['tache', 120, 1.4, .3, .22], s: 1.1 }), zinc: S('#b4b6b1', .36, .92, {}, { t: ['tache', 60, 1, .24, .1], s: .8 }), bichromate: S('#a88b45', .36, .9, {}, { t: ['tache', 60, 1, .24, .2], s: .7 }), alu: S('#a5a8ab', .42, .88, {}, { t: ['brosse', 60, .4, .14, .05], s: .8 }), alu_brut: S('#84878a', .52, .82, {}, { t: ['fonte', 44, .32, .16, .1], s: 1.1 }), alu_poli: S('#d4d7d9', .17, 1), jante: P('#aeb2b6', .33, .82, { clearcoat: .8, clearcoatRoughness: .1 }, { t: ['laque', 40, 1, .06], s: .5, roue: 2 }), fonte: S('#3b3937', .72, .5, {}, { t: ['fonte', 40, .42, .16, .2], s: 1.2 }), fonte_rouille: S('#5a3a28', .88, .25, {}, { t: ['rouille', 130, 2.4, .2, .8], s: .6 }), fonte_peinte: P('#0f1011', .5, .1, { clearcoat: .25, clearcoatRoughness: .4 }, { t: ['fonte', 44, .3, .14], s: 1.2 }), rouille: S('#653a22', .92, .12, {}, { t: ['rouille', 130, 2.4, .2, 1], s: .5 }), disque: S('#9a9c9e', .3, .95, {}, { t: ['brosse', 90, .5, .22, .1] }), cuivre: S('#a85f35', .34, .95, {}, { t: ['tache', 60, 1, .24, .2], s: .5 }), laiton: S('#b18c3f', .34, .95, {}, { t: ['tache', 60, 1, .24, .2], s: .5 }), plomb: S('#6c6f72', .58, .6, {}, { t: ['fonte', 40, .2, .1], s: .8 }), faisceau_alu: S('#9fa3a5', .5, .8, {}, { s: 1.3 }),
    // garnissage
    tissu: P('#3a3c40', 1, 0, { sheen: .22, sheenRoughness: .7, sheenColor: '#8a8d94', specularIntensity: .35 }, { t: ['tissu', 52, .85, .05, .95] }), tissu_fonce: P('#212327', 1, 0, { sheen: .16, sheenRoughness: .7, sheenColor: '#6b6e75', specularIntensity: .35 }, { t: ['maille', 48, .8, .05, .8] }), cuir: S('#1d1e20', .5, 0, {}, { t: ['cuir', 38, .34, .16] }), couture: S('#5a5d61', .8, 0, {}, { t: ['fin', 12, .8, .1] }), moquette: S('#1d1f21', 1, 0, {}, { t: ['moquette', 60, .6, .05, .7], s: .4 }), ciel: S('#a9a69d', 1, 0, {}, { t: ['fin', 50, .8, .05, .15] }), mousse: S('#1f1f20', 1, 0, {}, { t: ['moquette', 40, .7, .05, .5] }), feutre: S('#2a2926', 1, 0, {}, { t: ['moquette', 50, .6, .05, .7], s: 1, boue: false }), 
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
