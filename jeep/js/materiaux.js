// Matériaux physiques. Chaque matière combine une couleur, une trame de relief posée sans dépliage
// (projection triplanaire dans le repère de la pièce au repos) et l'occlusion ambiante calculée à la génération.
import * as THREE from 'three';
const NOIR = '#050607';
/** Réglages communs à tous les matériaux : trames, force de l'occlusion, encrassement. */
export const communs = { trames: { value: null }, uOcc: { value: 1 }, uSale: { value: .24 }, uPatine: { value: .85 }, uRebond: { value: 0 }, carteSol: { value: null }, cadreSol: { value: new THREE.Vector4(0, 0, 1, 1) } };
const TRAMES = ['grain', 'cuir', 'fonte', 'fin', 'tissu', 'maille', 'moquette', 'rouille', 'brosse', 'tache', 'laque', 'rayure', 'voile', 'salissure'];
/** État de la carrosserie : [patine de la peinture, encrassement des autres matières]. */
export const ETATS = { propre: ['Lavée', .3, .1], usage: ["D'usage", .85, .24], sale: ['Sale', 2.3, .75] };
/** trame : [nom, taille du motif en mm, relief, variation de brillance, variation de teinte] ; s : part de poussière dans les creux ; laque : peau d'orange du vernis ; usure : patine (rayures, voile, projections) ; roue : 1 pneu, 2 jante ; boue : projections autour des roues ; meca : vieillissement des pièces mécaniques (1 alliage, 2 fer et fonte, 3 zinc et acier, 4 caoutchouc, 5 plastique, 6 peinture, 7 plastique translucide, 8 alliage blanchi par la corrosion, 9 tube peint piqué) ; boulon : teinte et brillance propres à chaque vis. */
function habiller(m, { t, s = 0, laque = 0, vitre = 0, usure = 0, roue = 0, meca = 0, boulon = 0, boue = s >= .5, proj } = {}) {
  const n = t ? TRAMES.indexOf(t[0]) : -1, D = m.defines = { ...m.defines };
  if (n >= 0) { D.TRAME = n; D.T_ECH = (1000 / t[1]).toFixed(4); D.T_REL = (t[2] ?? 1).toFixed(3); D.T_BRI = (t[3] ?? .1).toFixed(3); D.T_TEI = (t[4] ?? 0).toFixed(3); }
  if (s) D.SALE = s.toFixed(3); if (laque) D.LAQUE = laque.toFixed(3); if (vitre) D.VITRE = 1; if (usure) D.USURE = usure.toFixed(3); if (roue) D.ROUE = roue; if (boue) D.BOUE = 1; if (meca) D.MECA = meca; if (boulon) D.BOULON = 1;
  m.userData.habit = { proj };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, communs); if (proj) { sh.uniforms.uProj = { value: proj.m }; sh.uniforms.uImage = proj.image; sh.uniforms.uEclat = proj.eclat || { value: 0 }; }
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 ao; varying vec2 vAo; varying vec3 vRepos; varying vec3 vNRepos; varying float vEcart; varying float vBas; varying float vLong; varying vec3 vMonde;\n#ifdef BOULON\nattribute vec2 alea; varying vec2 vAlea;\n#endif')
      .replace('#include <project_vertex>', `#include <project_vertex>
#if defined(ROUE) && ROUE == 1
{ // pneu posé : l'appui s'aplatit et le flanc gonfle ; rien ne bouge dès que la roue quitte sa place
  vec3 c0 = vec3(position.x > 1.3 ? 2.576 : 0., .354, position.z > 0. ? .739 : -.739); float pose = (1. - smoothstep(.002, .03, distance((modelMatrix * vec4(c0, 1.)).xyz, c0))) * step(.6, abs(position.z)) * step(length(position.xy - c0.xy), .37);
  vec4 pm = modelMatrix * vec4(transformed, 1.); float ap = 1. - smoothstep(.0, .17, pm.y); pm.z += (pm.z - c0.z) * .085 * ap * ap * pose; pm.y = mix(pm.y, .5 * (pm.y + sqrt(pm.y * pm.y + .00002)) , pose); mvPosition = viewMatrix * pm; gl_Position = projectionMatrix * mvPosition;
}
#endif`)
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvAo = ao; vNRepos = normal;\n#ifdef BOULON\nvAlea = alea;\n#endif\n#ifdef USE_INSTANCING\nvRepos = position * .012 + instanceMatrix[3].xyz * .7; vEcart = 0.; vBas = instanceMatrix[3].y; vLong = instanceMatrix[3].x; vMonde = (modelMatrix * instanceMatrix * vec4(position, 1.)).xyz;\n#else\nvRepos = position; vec3 pMonde = (modelMatrix * vec4(position, 1.)).xyz; vMonde = pMonde; vEcart = smoothstep(.012, .2, distance(pMonde, position)); vBas = position.y; vLong = position.x;\n#endif');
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
#ifdef BOULON
varying vec2 vAlea;
#endif
#if defined(USURE) || defined(BOUE) || defined(ROUE) || defined(MECA)
vec3 trameBrute(float couche, vec3 p) { vec3 w = pow(abs(normalize(vNRepos)), vec3(5.)); w /= w.x + w.y + w.z; return texture(trames, vec3(p.zy, couche)).rgb * w.x + texture(trames, vec3(p.xz + .37, couche)).rgb * w.y + texture(trames, vec3(p.xy + .71, couche)).rgb * w.z; }
#endif
float fBoue = 0., fRoue = 0., mPous = 0., mHuile = 0., mCor = 0., mBaie = 0.;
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
#if defined(MECA) || defined(BOUE) || defined(SALE)
mBaie = smoothstep(.62, .53, vRepos.x) * smoothstep(-.68, -.62, vRepos.x) * smoothstep(.34, .52, vRepos.y); // compartiment moteur
#endif
#ifdef SALE
float salete = (1. - mBaie * .8) * clamp(SALE * uSale * (1.15 - min(occ, mix(1., vAo.x, .8)) * .97) * (1.35 - smoothstep(.2, 1.1, vBas)), 0., .8); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.098, .086, .072), salete);
#endif
#ifdef MECA
{ // pièces mécaniques : poussière posée, suintements d'huile, alliage piqué, rouille, gomme blanchie
  float niv = min(uSale * 3.4, 1.8), k1 = min(niv, 1.2), hautN = smoothstep(.2, .95, normalize(vNRepos).y), creux = 1. - min(occ, vAo.x);
  float nu = clamp(.5 + (trameBrute(12., vRepos * 1.9).b - .5) * 2.6, 0., 1.), ta = clamp(.5 + (trameBrute(9., vRepos * 5.3).b - .5) * 2.4, 0., 1.), fi = clamp(.5 + (trameBrute(7., vRepos * 11.).b - .5) * 2.4, 0., 1.), go = trameBrute(13., vRepos * 3.7).g;
  mPous = mBaie * niv * (hautN * (.02 + .17 * nu * nu * (.35 + .65 * ta) + .06 * fi * nu) + .012 * nu + .05 * creux * fi + .20 * go * (.25 + hautN));
#if MECA == 1
  float bl = smoothstep(.52, .86, ta * .62 + fi * .24 + nu * .22), so = 1. - .40 * k1 * (.3 + .7 * nu) * (1. - .35 * ta);
  diffuseColor.rgb *= so * mix(vec3(1.), vec3(1.02, .985, .93), .7); mCor = clamp(bl * k1 * .34, 0., .6); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.29, .29, .278) * (.8 + .4 * fi), mCor);
  diffuseColor.rgb *= 1. - .30 * k1 * smoothstep(.62, .3, fi) * (1. - nu * .5); // crasse prise dans le grain de fonderie
#elif MECA == 2
  float ro = smoothstep(.40, .78, fi * .55 + nu * .45); mCor = clamp(ro * k1 * .75, 0., .85); diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(.085, .036, .017), vec3(.23, .092, .034), ta), mCor);
#elif MECA == 3
  float vo = smoothstep(.45, .85, ta * .7 + nu * .3); diffuseColor.rgb *= mix(vec3(1.), vec3(.54, .535, .52), k1 * (.5 + .5 * nu)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.33, .33, .32), vo * k1 * .28);
  float rs = smoothstep(.70, .92, fi * .7 + (1. - ta) * .34); mCor = clamp(max(vo * .45, rs * .8) * k1, 0., .8); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.17, .072, .03) * (.6 + .8 * ta), rs * k1 * .75);
#elif MECA == 4
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.054, .056, .058), mBaie * k1 * (.12 + .42 * nu * ta + .12 * hautN * fi)); mCor = mBaie * k1 * .25 * nu; mPous *= .42;
#elif MECA == 5
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.074, .075, .075), mBaie * k1 * (.14 + .34 * nu + .26 * hautN * (.4 + .6 * ta))); mCor = mBaie * k1 * .3 * nu * hautN; mPous *= .45 + 1.5 * smoothstep(.35, .75, trameBrute(16., vRepos * .9 + .4).b);
#elif MECA == 6
  mCor = mBaie * k1 * (.10 + .34 * nu * ta + .3 * hautN); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.066, .066, .062), mBaie * k1 * (.08 + .30 * hautN * (.35 + .65 * nu) + .14 * ta * fi)); mPous = mPous * 1.8 + mBaie * k1 * (.10 + .22 * nu * (.4 + .6 * ta));
#elif MECA == 7
  diffuseColor.rgb *= mix(vec3(1.), mix(vec3(.96, .91, .80), vec3(.62, .52, .36), clamp(nu * .7 + creux * .4, 0., 1.)), k1 * .85); float sal = smoothstep(.55, .80, trameBrute(8., vRepos * vec3(7., 2.6, 7.)).b * .6 + fi * .4), tr_ = smoothstep(.62, .74, trameBrute(6., vRepos * 23.).b * .55 + fi * .45); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.085, .066, .044), mBaie * k1 * (.42 * sal + .5 * tr_ * nu + .22 * creux)); mCor = mBaie * k1 * (.25 + .4 * sal); mPous *= 1.1;
#elif MECA == 8
  float ox = smoothstep(.36, .82, ta * .50 + fi * .34 + nu * .30 + .08 * hautN), cr = smoothstep(.50, .24, fi * .45 + ta * .30 + (1. - creux) * .25), pq = smoothstep(.60, .78, trameBrute(6., vRepos * 17.).b * .5 + fi * .5); // fleurs blanches d'oxyde, piqûres, fond terni
  diffuseColor.rgb *= 1. - .34 * k1 * (1. - ta * .6); mCor = clamp(ox * k1 * .92, 0., .94); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.40, .392, .372) * (.55 + .6 * fi), mCor); diffuseColor.rgb *= 1. - .5 * k1 * pq; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.052, .046, .038), cr * k1 * .62); mPous *= .5;
#elif MECA == 9
  float ec = smoothstep(.57, .66, fi * .34 + trameBrute(6., vRepos * 27.).b * .44 + trameBrute(9., vRepos * 5.3).g * .22), sa = nu * .5 + creux * .5; // éclats noirs et voile de poussière
  diffuseColor.rgb *= mix(vec3(1.), vec3(.80, .74, .64), k1 * sa); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.030, .024, .019), ec * k1 * .9); mCor = ec * k1 * .8; mPous *= .8;
#endif
  // huile : coulures sombres et brillantes sur les flancs du moteur, sous le couvre-culasse et autour de la pompe d'injection
#if MECA != 4 && MECA != 7 && MECA < 8
  float bloc = smoothstep(-.25, -.13, vRepos.x) * smoothstep(.42, .32, vRepos.x) * smoothstep(.33, .24, abs(vRepos.z)) * smoothstep(1.0, .93, vRepos.y) * smoothstep(.25, .4, vRepos.y);
  float co = trameBrute(12., vRepos * vec3(3.4, .42, 3.4) + .19).b, hu = smoothstep(.53, .70, co + .10 * (ta - .5) + .05 * smoothstep(-.02, .1, vRepos.z)) * (1. - .55 * hautN);
  mHuile = clamp(bloc * k1 * (hu * .95 + .22 * creux), 0., .92); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.20, .165, .13) + vec3(.006, .0045, .003), mHuile); mPous *= 1. - .7 * mHuile; mCor *= 1. - mHuile;
#endif
  mPous = clamp(mPous, 0., .82); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.142, .137, .128) * (.75 + .5 * fi), mPous); diffuseColor.rgb *= mix(vec3(1.), vec3(.95, 1., 1.06), mBaie); // sous le capot l'éclairage vient surtout du ciel : teintes neutres, comme sur la photo de référence
}
#endif
#if defined(BOUE) || defined(ROUE)
{ // les roues projettent : boue séchée, poussière et gouttes autour de chaque essieu
  float dx = min(abs(vLong), abs(vLong - 2.576)), niv = min(uSale * 3.2, 1.7), zone = (1. - .94 * mBaie * smoothstep(.70, .56, abs(vRepos.z))) * max((1. - smoothstep(.36, .7, dx)) * (1. - smoothstep(.62, .98, vBas)), .75 * (1. - smoothstep(.40, .62, vBas))); // et tout ce qui est bas sous la caisse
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
#ifdef BOULON
roughnessFactor = clamp(roughnessFactor * .3 + vAlea.x, .06, 1.);
#endif
roughnessFactor = mix(mix(mix(roughnessFactor, .88, mCor), .27, mHuile * .8), .96, mPous);
roughnessFactor = mix(roughnessFactor, .97, max(fBoue, fRoue * .7));
#ifdef USURE
roughnessFactor = clamp(roughnessFactor + uFilm * .5, .03, 1.);
#endif`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
#ifdef USE_CLEARCOAT
material.clearcoat *= (1. - max(fBoue, fRoue) * .9) * (1. - max(mPous, mCor * .8) * .95); material.clearcoatRoughness = clamp(material.clearcoatRoughness + max(fBoue, fRoue) * .5 + max(mPous, mCor) * .4, .0525, .9);
#endif
#if defined(USURE) && defined(USE_CLEARCOAT)
material.clearcoatRoughness = clamp(material.clearcoatRoughness + uMat + uFilm * .9 + uEclatP * .5, .0525, .9); material.clearcoat *= (1. - uFilm * .75) * (1. - uEclatP * .85);
#endif`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>
#ifdef SALE
metalnessFactor *= 1. - salete;
#endif
#ifdef BOULON
metalnessFactor *= vAlea.y;
#endif
metalnessFactor *= (1. - max(fBoue, fRoue * .9)) * (1. - mPous) * (1. - mCor * .85) * (1. - mHuile * .5);`)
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
const V = (color, op, rough = .04, o = {}, k = {}) => habiller(new THREE.MeshPhysicalMaterial({ color, roughness: rough, metalness: 0, transparent: true, opacity: op, side: THREE.FrontSide, depthWrite: false, ...o }), { vitre: 1, ...k });
export function creerMateriaux() {
  const M = {
    // carrosserie
    peinture: P(NOIR, .5, 0, { clearcoat: 1, clearcoatRoughness: .02, specularIntensity: .12 }, { laque: .1, usure: 1 }), peinture_int: P('#08090a', .42, 0, { clearcoat: .55, clearcoatRoughness: .22 }, { t: ['laque', 60, 1, .1], s: 1, meca: 6 }), peinture_noire: P('#0b0c0d', .5, .1, { clearcoat: .35, clearcoatRoughness: .3 }, { t: ['fonte', 90, .1, .18], s: 1.3, meca: 6 }), appret: S('#55595b', .7, .1, {}, { t: ['fonte', 60, .1, .1], s: 1 }), tole: S('#8f9498', .5, .55, {}, { t: ['tache', 120, 1, .25, .1], s: 1 }),
    fond_ambre: S('#e06a08', .22, .55), fond_rouge: S('#b0060c', .22, .55), fond_blanc: S('#e8ecee', .12, .95),
    chrome: S('#f0f2f3', .05, 1), reflecteur: S('#f4f6f7', .045, 1), miroir: S('#e9edf0', .015, 1), blanc_plaque: S('#d9d9d4', .35), jaune_plaque: S('#d9a900', .35), logo: S('#cfd3d6', .2, 1), enjoliveur: S('#b7bbbe', .26, .9, {}, { t: ['laque', 60, .6, .05] }),
    // plastiques, caoutchoucs
    plastique_noir: S('#101112', .56, 0, {}, { t: ['fonte', 26, .1, .12], s: 1, meca: 5 }), plastique_grain: S('#15181b', .54, 0, {}, { t: ['grain', 34, .3, .16], s: .25, boue: true }), plastique_mat: S('#141516', .78, 0, {}, { t: ['fin', 60, .5, .1], s: .8, meca: 5 }), plastique_gris: S('#33363a', .62, 0, {}, { t: ['grain', 34, .26, .12], s: .7, meca: 5 }), plastique_clair: S('#85837c', .62, 0, {}, { t: ['fonte', 40, .05, .1], s: .8 }), plastique_beige: S('#7c7364', .72, 0, {}, { t: ['grain', 34, .26, .1], s: .7 }), bakelite: S('#1c1917', .45, 0, {}, { t: ['fonte', 40, .08, .12], s: 1 }), plastique_translucide: V('#d9d8c6', .74, .42, { depthWrite: true }, { t: ['fonte', 40, .06, .1], meca: 7 }),
    planche: S('#2a2c2f', .7, 0, {}, { t: ['cuir', 46, .3, .14] }), garniture: S('#3a3c40', .74, 0, {}, { t: ['cuir', 40, .28, .12], s: .3 }), garniture_noire: S('#222427', .7, 0, {}, { t: ['cuir', 40, .3, .14], s: .3 }), bouton: S('#101113', .5, 0, {}, { t: ['fin', 40, .3, .08] }), laque_noire: P('#050506', .3, 0, { clearcoat: 1, clearcoatRoughness: .05 }),
    caoutchouc: S('#0c0c0c', .82, 0, {}, { t: ['fin', 70, .6, .1], s: 1, meca: 4 }), pneu: S('#0f1011', .82, 0, {}, { t: ['fin', 90, .5, .12, .12], s: .4, roue: 1 }), courroie: S('#131313', .8, 0, {}, { t: ['fin', 40, .6, .1], s: .5, meca: 4 }), joint_vitre: S('#0a0a0a', .66, 0, {}, { t: ['fin', 60, .35, .1] }),
    // optiques
    verre: V('#8fa89f', .1, .015), verre_teinte: V('#0a0e0d', .68, .012), verre_optique: V('#f2f6f7', .1, .03), rouge: V('#8c0009', .8, .07, { depthWrite: true }), ambre: V('#d25400', .84, .07, { depthWrite: true }), blanc_optique: V('#dfe2e2', .5, .1, { depthWrite: true }), verre_strie: V('#eef3f5', .16, .12), ampoule: V('#ffffff', .25, .03), catadioptre: P('#7a0108', .2, .15, { clearcoat: 1, clearcoatRoughness: .04 }, { t: ['maille', 30, 1.6, .1] }),
    // métaux
    acier: S('#a2a6a9', .38, .95, {}, { t: ['brosse', 60, .5, .16, .05], s: .6, meca: 3 }), acier_brut: S('#63666a', .5, .85, {}, { t: ['tache', 120, 1.4, .3, .22], s: 1.1, meca: 2 }), zinc: S('#b4b6b1', .36, .92, {}, { t: ['tache', 60, 1, .24, .1], s: .8, meca: 3 }), bichromate: S('#a88b45', .36, .9, {}, { t: ['tache', 60, 1, .24, .2], s: .7, meca: 3 }), alu: S('#a5a8ab', .42, .88, {}, { t: ['brosse', 60, .4, .14, .05], s: .8, meca: 1 }), alu_brut: S('#84878a', .52, .82, {}, { t: ['fonte', 44, .32, .16, .1], s: 1.1, meca: 1 }), alu_poli: S('#d4d7d9', .17, 1), jante: P('#aeb2b6', .33, .82, { clearcoat: .8, clearcoatRoughness: .1 }, { t: ['laque', 40, 1, .06], s: .5, roue: 2 }), fonte: S('#3b3937', .72, .5, {}, { t: ['fonte', 40, .42, .16, .2], s: 1.2, meca: 2 }), fonte_rouille: S('#5a3a28', .88, .25, {}, { t: ['rouille', 130, 2.4, .2, .8], s: .6, meca: 2 }), fonte_peinte: P('#0f1011', .5, .1, { clearcoat: .25, clearcoatRoughness: .4 }, { t: ['fonte', 44, .3, .14], s: 1.2, meca: 6 }), rouille: S('#653a22', .92, .12, {}, { t: ['rouille', 130, 2.4, .2, 1], s: .5 }), disque: S('#9a9c9e', .3, .95, {}, { t: ['brosse', 90, .5, .22, .1] }), cuivre: S('#a85f35', .34, .95, {}, { t: ['tache', 60, 1, .24, .2], s: .5 }), laiton: S('#b18c3f', .34, .95, {}, { t: ['tache', 60, 1, .24, .2], s: .5 }), plomb: S('#6c6f72', .58, .6, {}, { t: ['fonte', 40, .2, .1], s: .8 }), faisceau_alu: S('#9fa3a5', .5, .8, {}, { s: 1.3 }),
    // moteur : durites, tresses, tôles d'écran, vis
    durite: S('#0d0e0f', .56, 0, {}, { t: ['fin', 46, .28, .12], s: .7, meca: 4 }), tresse: S('#232426', .86, 0, {}, { t: ['tissu', 16, 1.3, .1, .8], s: .8, meca: 4 }), ruban: S('#0b0c0d', .42, 0, {}, { t: ['fin', 24, .35, .14], s: .7, meca: 4 }), alu_corrode: S('#8d8f8e', .62, .6, {}, { t: ['fonte', 34, .5, .2, .14], s: 1.1, meca: 8 }), tube_peint: S('#96917f', .5, 0, {}, { t: ['fin', 40, .3, .14], s: .8, meca: 9 }), moulure: S('#232424', .7, 0, {}, { t: ['grain', 40, .2, .14, .1], s: 1, meca: 5 }), rouille_vive: S('#74402a', .95, 0, {}, { t: ['rouille', 60, 2.2, .16, .9], s: .6 }), galva: S('#868d94', .55, .45, {}, { t: ['tache', 50, .6, .2, .12], s: .5, meca: 3 }), jauni: S('#a89f86', .5, 0, {}, { t: ['fonte', 40, .06, .1, .1], s: .9, meca: 7 }), laine: S('#6d675b', .97, 0, {}, { t: ['tissu', 14, 1.4, .1, .8], s: 1 }), colle_jaune: S('#b5930f', .5, 0, {}, { t: ['tache', 60, .2, .1, .16], s: 1 }), colle_bleue: S('#8fa9a8', .55, 0, {}, { t: ['tache', 60, .2, .1, .16], s: 1 }), colle_rouge: S('#8f1f17', .62, 0, {}, { t: ['tache', 30, .8, .2, .5], s: .9, meca: 5 }), colle_creme: S('#d3cfae', .55, 0, {}, { s: .8 }), encre_noire: S('#17181a', .6), tole_alu: S('#9b9d9c', .46, .86, {}, { t: ['tache', 90, .7, .26, .16], s: .8, meca: 1 }), bronze_tube: S('#7d7a6c', .42, .86, {}, { t: ['tache', 50, .8, .2, .14], s: .8, meca: 3 }), boulon: S('#ffffff', .4, .95, {}, { t: ['tache', 60, .8, .14, .12], s: .6, boulon: 1 }), encre: S('#a9a9a2', .7),
    // garnissage
    tissu: P('#3a3c40', 1, 0, { sheen: .22, sheenRoughness: .7, sheenColor: '#8a8d94', specularIntensity: .35 }, { t: ['tissu', 52, .85, .05, .95] }), tissu_fonce: P('#212327', 1, 0, { sheen: .16, sheenRoughness: .7, sheenColor: '#6b6e75', specularIntensity: .35 }, { t: ['maille', 48, .8, .05, .8] }), cuir: S('#1d1e20', .5, 0, {}, { t: ['cuir', 38, .34, .16] }), couture: S('#5a5d61', .8, 0, {}, { t: ['fin', 12, .8, .1] }), moquette: S('#1d1f21', 1, 0, {}, { t: ['moquette', 60, .6, .05, .7], s: .4 }), ciel: S('#a9a69d', 1, 0, {}, { t: ['fin', 50, .8, .05, .15] }), mousse: S('#1f1f20', 1, 0, {}, { t: ['moquette', 40, .7, .05, .5] }), feutre: S('#2a2926', 1, 0, {}, { t: ['moquette', 50, .6, .05, .7], s: 1, boue: false }), 
    joint: S('#2f4a63', .8, 0, {}, { s: .8 }), papier: S('#cbbf98', .95, 0, {}, { t: ['fin', 40, .8, .05, .2], s: .6 }), carton: S('#b07f2c', .9, 0, {}, { t: ['fin', 40, .8, .05, .3], s: .6 }), etiquette: S('#dcdcd6', .5), friction: S('#463a30', .95, 0, {}, { t: ['fonte', 30, .3, .1, .4], s: .6 }), graisse: S('#6b4e14', .3),
    cadran: S('#08090a', .7), blanc_cadran: S('#e4e6e0', .55, 0, { emissive: '#1c1d1a' }), afficheur: S('#4fd08a', .5, 0, { emissive: '#1f8a52', emissiveIntensity: .9 }), verre_combine: V('#ffffff', .02, .03), grille_hp: S('#101112', .7, 0, {}, { t: ['maille', 22, 1.6, .1, .6] }),
    fil: S('#141416', .62, 0, {}, { t: ['fin', 20, .3, .1], s: .7, meca: 4 }), gaine: S('#0f1011', .7, 0, {}, { s: .8, meca: 4 }), fil_rouge: S('#7a100d', .55, 0, {}, { s: .7 }), ecran: P('#07090a', .22, 0, { clearcoat: 1, clearcoatRoughness: .04 }), aiguille: S('#e04a08', .5, 0, { emissive: '#4a1200' }), jaune: S('#c99a10', .5, 0, {}, { s: .7 }), blanc: S('#d6d6d1', .5, 0, {}, { s: .7 }), bleu: S('#1c4f9c', .5, 0, {}, { s: .7 }), vert: S('#2d7a3c', .5, 0, {}, { s: .7 }), beton: S('#8a8a86', .95)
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
export { S as satin, P as verni, V as vitrage };
