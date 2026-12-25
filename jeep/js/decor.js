// Décors : trois lieux réels (HDRI Poly Haven, CC0, projetés au sol) et un studio. Chaque décor fournit le fond, l'éclairage
// indirect (PMREM) et la lumière principale. Un lieu tient en trois images, produites par generateur/ambiances.py : la sphère
// entière, une bande d'horizon trois fois plus fine et le sol vu de dessus. Codage : t = L / (1 + L), donc L = t / (1 - t).
import * as THREE from 'three';
import { communs } from './materiaux.js';
/** soleil : position dans l'image ; axe : abscisse de l'image placée devant la voiture ; lumiere, teinte et ombre : mesurées dans l'image HDR (adoucies pour la piste, dont le soleil rasant brunissait le noir). */
const LIEUX = {
  route: { nom: 'Route de campagne', soleil: [.60034, .24756], axe: .49, h: 1.65, lumiere: 13.65, teinte: [1, .804, .688], ombre: .8, expo: 1 },
  piste: { nom: 'Piste au soleil couchant', soleil: [.60034, .46533], axe: .468, h: 1.65, lumiere: 13, teinte: [1, .70, .42], ombre: .45, expo: 1 },
  londres: { nom: 'Londres, temps couvert', soleil: [.80, .2], axe: .25, h: 1.65, lumiere: .5, teinte: [.93, .97, 1], ombre: .1, expo: 1.35 }
};
export const DECORS = { ...Object.fromEntries(Object.entries(LIEUX).map(([k, l]) => [k, l.nom])), studio: 'Studio photo' };
const BANDE = [.38889, .62222], SOL = 10, DECODE = 'vec3 lire(vec3 t){ return t / max(1. - t, .012); }';
const PLEIN = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
export class Decor {
  constructor(rendu, scene, base = './') {
    this.r = rendu; this.s = scene; this.base = base; this.env = {}; this.nom = null; this.sombre = false; this.sol = new THREE.Group(); scene.add(this.sol);
    const l = this.soleil = new THREE.DirectionalLight('#ffffff', 3); l.target.position.set(1.3, .5, 0); l.castShadow = true; l.shadow.mapSize.set(4096, 4096); Object.assign(l.shadow.camera, { left: -4.3, right: 4.3, top: 4, bottom: -4, near: 1, far: 18 }); l.shadow.bias = -.00025; l.shadow.normalBias = .012; scene.add(l, l.target); this.appoint = new THREE.DirectionalLight('#ffffff', 0); scene.add(this.appoint);
    this.ombre = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: .6, color: '#05070a' })); this.ombre.receiveShadow = true; this.ombre.renderOrder = -8; this.ombre.position.y = .001; this.sol.add(this.ombre);
    this.contact = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#000', transparent: true, opacity: 1, depthWrite: false })); this.contact.renderOrder = -9; this.contact.position.y = .0005; this.contact.visible = false; this.sol.add(this.contact);
    this.fond = new THREE.Mesh(this.#dome(), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, toneMapped: true, uniforms: { image: { value: null }, bande: { value: null }, sol: { value: null }, fin: { value: new THREE.Vector2() }, h: { value: 1.65 }, tour: { value: 0 }, mode: { value: 0 }, haut: { value: new THREE.Color() }, bas: { value: new THREE.Color() }, lueur: { value: 1 } },
      vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D image, bande, sol; uniform vec2 fin; uniform float h, tour, lueur; uniform int mode; uniform vec3 haut, bas; varying vec3 vP; ${DECODE}
void main(){ vec3 c; if (mode == 0) { vec3 d = normalize(vP - vec3(0., h, 0.)); vec2 uv = vec2(fract(atan(d.z, d.x) * .15915494 + .5 + tour), asin(clamp(d.y, -1., 1.)) * .31830989 + .5); vec3 t = textureLod(image, uv, 0.).rgb;
 float v = (uv.y - ${BANDE[0]}) / ${BANDE[1] - BANDE[0]}, kb = fin.x * smoothstep(0., .06, v) * smoothstep(1., .94, v); if (kb > 0.) t = mix(t, textureLod(bande, vec2(uv.x, v), 0.).rgb, kb);
 float a = tour * 6.2831853; vec2 q = mat2(cos(a), sin(a), -sin(a), cos(a)) * vP.xz / ${SOL.toFixed(1)} + .5; vec3 g = texture2D(sol, vec2(q.x, 1. - q.y)).rgb; float r = length(vP.xz); if (vP.y < .01) t = mix(t, g, fin.y * smoothstep(4.9, 4.1, r)); c = lire(t); }
 else { float r = length(vP.xz), y = vP.y; float t = y < .01 ? smoothstep(2.2, 15., r) : 1.; vec3 s = mix(bas, haut, t); c = y < .01 ? s : mix(haut, haut * .55, smoothstep(0., 14., y)); c *= lueur; }
 gl_FragColor = vec4(c, 1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` })); this.fond.renderOrder = -10; this.fond.frustumCulled = false; this.sol.add(this.fond);
  }
  /** Sol plat raccordé à une demi-sphère : une seule surface vue de l'intérieur. */
  #dome() { const R = 42, p = [], n = 96; for (const r of [0.001, 1.5, 3, 6, 12, 20, 28, 34]) p.push(new THREE.Vector2(r, 0)); for (let i = 1; i <= 24; i++) { const a = i / 24 * Math.PI / 2; p.push(new THREE.Vector2(Math.max(.001, 34 + 6 * Math.sin(Math.min(a * 4, Math.PI / 2)) - (i > 6 ? (i - 6) / 18 : 0) ** 2 * 40), i <= 6 ? 6 * (1 - Math.cos(i / 6 * Math.PI / 2)) : 6 + (R - 14) * Math.sin((i - 6) / 18 * Math.PI / 2))); } return new THREE.LatheGeometry(p, n); }
  async #image(f, srgb, maxi = 0) { let bm = await createImageBitmap(await (await fetch(this.base + 'decor/' + f)).blob(), { imageOrientation: 'flipY', colorSpaceConversion: 'none' }); if (maxi && bm.width > maxi) { const g = bm; bm = await createImageBitmap(g, { resizeWidth: maxi, resizeHeight: Math.round(g.height * maxi / g.width), resizeQuality: 'high', colorSpaceConversion: 'none' }); g.close(); } const t = new THREE.Texture(bm); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = THREE.RepeatWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }
  /** Occlusion du véhicule sur le sol, calculée à la génération. */
  async contactSol(boite) { const t = await this.#image('ombre_sol.png'); t.wrapS = THREE.ClampToEdgeWrapping; const m = this.contact.material; m.alphaMap = t; m.needsUpdate = true; const [x0, y0, x1, y1] = boite; this.contact.scale.set((x1 - x0) / 1000, 1, (y1 - y0) / 1000); this.contact.position.x = (x0 + x1) / 2000; this.contact.position.z = -(y0 + y1) / 2000; communs.carteSol.value = t; communs.cadreSol.value.set(x0 / 1000, -y1 / 1000, 1000 / (x1 - x0), 1000 / (y1 - y0)); this.pretContact = true; }
  /** Éclairage de fosse : b de 0 (dehors) à 1 (sous la caisse). */
  dessous(b, oeil, cible) {
    const a = this.appoint, ext = !!LIEUX[this.nom]; this.s.environmentIntensity = (ext ? 1 : this.sombre ? 1.15 : 1.25) * (1 + b * (ext ? .3 : .9)); if (b > 0) { a.position.copy(oeil).sub(cible).normalize(); a.position.y -= .25; a.color.set('#fff4e4'); } else { a.position.set(5, 3, 5); a.color.set('#e4ecff'); }
    a.intensity = (ext ? 0 : .8) * (1 - b) + 2.2 * b; this.fosse.set(this.sombre ? '#24282b' : '#c9cccd');
  }
  fosse = new THREE.Color();
  async choisir(nom, sombre = this.sombre) {
    if (!DECORS[nom]) nom = 'route'; this.sombre = sombre; const neuf = nom !== this.nom; this.nom = nom; const l = this.soleil, u = this.fond.material.uniforms, L = LIEUX[nom];
    if (neuf) { const n = L ? await this.#lieu(nom) : { env: await this.#studio() }; if (this.nom !== nom) { n.env.userData.cible.dispose(); n.image?.dispose(); return; } this.s.environment?.userData.cible?.dispose(); for (const k of ['image', 'bande', 'sol']) { u[k].value?.dispose(); u[k].value = null; } u.fin.value.set(0, 0); this.s.environment = n.env; u.image.value = n.image || null; }
    u.mode.value = L ? 0 : 1; this.s.environmentIntensity = L ? 1 : sombre ? 1.15 : 1.25; this.expo = L?.expo ?? 1;
    if (L) { const az = (L.soleil[0] - .5 - L.axe) * 2 * Math.PI, e = (.5 - L.soleil[1]) * Math.PI; l.position.set(Math.cos(az) * Math.cos(e), Math.sin(e), Math.sin(az) * Math.cos(e)).multiplyScalar(9).add(l.target.position); l.color.setRGB(...L.teinte); l.intensity = L.lumiere; l.shadow.radius = L.doux || 1.6; this.ombre.material.opacity = L.ombre; this.appoint.intensity = 0; u.h.value = L.h; u.tour.value = L.axe; }
    else { l.position.set(-1.2, 8.5, -3.2); l.color.set('#fff8f0'); l.intensity = 2.3; l.shadow.radius = 9; this.ombre.material.opacity = sombre ? .5 : .28; this.appoint.position.set(5, 3, 5); this.appoint.color.set('#e4ecff'); this.appoint.intensity = .5; u.haut.value.set(sombre ? '#15181b' : '#b9bdc0'); u.bas.value.set(sombre ? '#3a3f44' : '#e9ebec'); }
    this.lampe = L ? 'soleil' : 'studio'; this.details = neuf && L ? this.#details(nom).catch(e => console.warn('détail du décor', e)) : this.details; return neuf;
  }
  /** Sphère entière : le fond en attendant mieux, et l'éclairage indirect. */
  async #lieu(nom) { const image = await this.#image(nom + '.webp', true); return { image, env: this.#eclairage(image, LIEUX[nom].axe) }; }
  /** Horizon et sol fins, chargés après la première image. */
  async #details(nom) {
    const u = this.fond.material.uniforms, m = Math.min(this.r.capabilities.maxTextureSize, this.fin ? 12288 : 8192), [b, s] = await Promise.all([this.#image(nom + '_horizon.webp', true, m), this.#image(nom + '_sol.webp', true, this.fin ? 0 : 2048)]); if (this.nom !== nom) { b.dispose(); s.dispose(); return; }
    s.wrapS = THREE.ClampToEdgeWrapping; s.generateMipmaps = true; s.minFilter = THREE.LinearMipmapLinearFilter; s.anisotropy = Math.min(8, this.r.capabilities.getMaxAnisotropy()); u.bande.value = b; u.sol.value = s; u.fin.value.set(1, 1); this.auDetail?.();
  }
  /** Éclairage indirect tiré d'une sphère : garde les hautes lumières jusqu'à 6, au-delà c'est le soleil direct qui les rend. */
  #eclairage(image, tour, plafond = 6, k = 1) {
    const W = this.finEnv ? 4096 : 2048, rt = new THREE.WebGLRenderTarget(W, W / 2, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping }), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, uniforms: { a: { value: image }, tour: { value: tour }, lim: { value: plafond }, k: { value: k } }, vertexShader: PLEIN, fragmentShader: `uniform sampler2D a; uniform float tour, lim, k; varying vec2 vUv; ${DECODE} void main(){ gl_FragColor = vec4(min(lire(textureLod(a, vec2(fract(vUv.x + tour), vUv.y), 0.).rgb), vec3(lim)) * k, 1.); }` })), sc = new THREE.Scene(), cam = new THREE.Camera(); q.frustumCulled = false; sc.add(q);
    const r = this.r, tm = r.toneMapping, cible = r.getRenderTarget(), ac = r.autoClear; r.toneMapping = THREE.NoToneMapping; r.setRenderTarget(rt); r.render(sc, cam); r.setRenderTarget(cible); r.toneMapping = tm; r.autoClear = ac; rt.texture.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(r), cible2 = pm.fromEquirectangular(rt.texture), t = cible2.texture; t.userData.cible = cible2; pm.dispose(); rt.dispose(); q.geometry.dispose(); q.material.dispose(); return t;
  }
  /** Studio photo réel (cyclorama blanc, boîtes à lumière) pour les reflets ; le fond reste un dégradé uni. */
  async #studio() { const i = await this.#image('studio.webp', true), t = this.#eclairage(i, .1, 40, 1.7); i.dispose(); return t; }
}
