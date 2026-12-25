// Décors : une aire d'asphalte sous un ciel réel (HDR projeté au sol) et un studio à boîtes à lumière.
// Chaque décor fournit le fond, l'éclairage indirect (PMREM) et la lumière principale.
import * as THREE from 'three';
import { communs } from './materiaux.js';
const SOLEIL = [.60022, .32007], AZIMUT = -2.32, HAUTEUR = 1.7;   // position du soleil dans l'image, azimut voulu dans la scène, hauteur de prise de vue
const TOUR = SOLEIL[0] - (AZIMUT / (2 * Math.PI) + .5);
export const DECORS = { exterieur: 'Extérieur', studio: 'Studio' };
const PLEIN = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
export class Decor {
  constructor(rendu, scene, base = './') {
    this.r = rendu; this.s = scene; this.base = base; this.env = {}; this.nom = null; this.sombre = false; this.sol = new THREE.Group(); scene.add(this.sol);
    const l = this.soleil = new THREE.DirectionalLight('#ffffff', 3); l.target.position.set(1.3, .5, 0); l.castShadow = true; l.shadow.mapSize.set(4096, 4096); Object.assign(l.shadow.camera, { left: -4.3, right: 4.3, top: 4, bottom: -4, near: 1, far: 18 }); l.shadow.bias = -.00025; l.shadow.normalBias = .012; scene.add(l, l.target); this.appoint = new THREE.DirectionalLight('#ffffff', 0); scene.add(this.appoint);
    this.ombre = new THREE.Mesh(new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: .6, color: '#05070a' })); this.ombre.receiveShadow = true; this.ombre.renderOrder = -8; this.ombre.position.y = .001; this.sol.add(this.ombre);
    this.contact = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#000', transparent: true, opacity: 1, depthWrite: false })); this.contact.renderOrder = -9; this.contact.position.y = .0005; this.contact.visible = false; this.sol.add(this.contact);
    this.fond = new THREE.Mesh(this.#dome(), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, toneMapped: true, uniforms: { image: { value: null }, grain: { value: null }, h: { value: HAUTEUR }, tour: { value: TOUR }, mode: { value: 0 }, haut: { value: new THREE.Color() }, bas: { value: new THREE.Color() }, lueur: { value: 1 }, k: { value: 1 } },
      vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D image, grain; uniform float h, tour, k, lueur; uniform int mode; uniform vec3 haut, bas; varying vec3 vP;
void main(){ vec3 c; if (mode == 0) { vec3 d = normalize(vP - vec3(0., h, 0.)); vec2 uv = vec2(fract(atan(d.z, d.x) * .15915494 + .5 + tour), asin(clamp(d.y, -1., 1.)) * .31830989 + .5); c = textureLod(image, uv, 0.).rgb * k;
 if (vP.y < .01) { float r = length(vP.xz), f = 1. - smoothstep(3., 14., r); float g = texture2D(grain, vP.xz * .42).r * .7 + texture2D(grain, vP.xz * 1.31 + .4).r * .3; c *= mix(1., g * 2., f * .85); } }
 else { float r = length(vP.xz), y = vP.y; float t = y < .01 ? smoothstep(2.2, 15., r) : 1.; vec3 s = mix(bas, haut, t); c = y < .01 ? s : mix(haut, haut * .55, smoothstep(0., 14., y)); c *= lueur; }
 gl_FragColor = vec4(c, 1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` })); this.fond.renderOrder = -10; this.fond.frustumCulled = false; this.sol.add(this.fond);
  }
  /** Sol plat raccordé à une demi-sphère : une seule surface vue de l'intérieur. */
  #dome() { const R = 42, p = [], n = 96; for (const r of [0.001, 1.5, 3, 6, 12, 20, 28, 34]) p.push(new THREE.Vector2(r, 0)); for (let i = 1; i <= 24; i++) { const a = i / 24 * Math.PI / 2; p.push(new THREE.Vector2(Math.max(.001, 34 + 6 * Math.sin(Math.min(a * 4, Math.PI / 2)) - (i > 6 ? (i - 6) / 18 : 0) ** 2 * 40), i <= 6 ? 6 * (1 - Math.cos(i / 6 * Math.PI / 2)) : 6 + (R - 14) * Math.sin((i - 6) / 18 * Math.PI / 2))); } return new THREE.LatheGeometry(p, n); }
  async #image(f, srgb) { const bm = await createImageBitmap(await (await fetch(this.base + 'decor/' + f)).blob(), { imageOrientation: 'flipY', colorSpaceConversion: 'none' }), t = new THREE.Texture(bm); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = THREE.RepeatWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }
  /** Occlusion du véhicule sur le sol, calculée à la génération. */
  async contactSol(boite) { const t = await this.#image('ombre_sol.png'); t.wrapS = THREE.ClampToEdgeWrapping; const m = this.contact.material; m.alphaMap = t; m.needsUpdate = true; const [x0, y0, x1, y1] = boite; this.contact.scale.set((x1 - x0) / 1000, 1, (y1 - y0) / 1000); this.contact.position.x = (x0 + x1) / 2000; this.contact.position.z = -(y0 + y1) / 2000; communs.carteSol.value = t; communs.cadreSol.value.set(x0 / 1000, -y1 / 1000, 1000 / (x1 - x0), 1000 / (y1 - y0)); this.pretContact = true; }
  /** Éclairage de fosse : b de 0 (dehors) à 1 (sous la caisse). */
  dessous(b, oeil, cible) {
    const a = this.appoint, ext = this.nom === 'exterieur'; this.s.environmentIntensity = (ext ? 1 : this.sombre ? 1.15 : 1.25) * (1 + b * (ext ? .3 : .9)); if (b > 0) { a.position.copy(oeil).sub(cible).normalize(); a.position.y -= .25; a.color.set('#fff4e4'); } else { a.position.set(5, 3, 5); a.color.set('#e4ecff'); }
    a.intensity = (ext ? 0 : .8) * (1 - b) + 2.2 * b; this.fosse.set(this.sombre ? '#24282b' : '#c9cccd');
  }
  fosse = new THREE.Color();
  async choisir(nom, sombre = this.sombre) {
    this.sombre = sombre; const neuf = nom !== this.nom; this.nom = nom; const l = this.soleil, u = this.fond.material.uniforms, ext = nom === 'exterieur';
    if (ext && !this.env.exterieur) await this.#exterieur(); if (!ext && !this.env.studio) this.#studio(); if (this.nom !== nom) return;
    this.s.environment = this.env[nom]; u.mode.value = ext ? 0 : 1; this.s.environmentIntensity = ext ? 1 : sombre ? 1.15 : 1.25;
    if (ext) { const e = (.5 - SOLEIL[1]) * Math.PI; l.position.set(Math.cos(AZIMUT) * Math.cos(e), Math.sin(e), Math.sin(AZIMUT) * Math.cos(e)).multiplyScalar(9).add(l.target.position); l.color.set('#ffe9cf'); l.intensity = 5.2; l.shadow.radius = 1.6; this.ombre.material.opacity = .66; this.appoint.intensity = 0; }
    else { l.position.set(-1.2, 8.5, -3.2); l.color.set('#fff8f0'); l.intensity = 2.3; l.shadow.radius = 9; this.ombre.material.opacity = sombre ? .5 : .28; this.appoint.position.set(5, 3, 5); this.appoint.color.set('#e4ecff'); this.appoint.intensity = .5; u.haut.value.set(sombre ? '#15181b' : '#b9bdc0'); u.bas.value.set(sombre ? '#3a3f44' : '#e9ebec'); }
    this.lampe = ext ? 'soleil' : 'studio'; return neuf;
  }
  async #exterieur() {
    const [jpg, gain, grain] = await Promise.all([this.#image('exterieur.jpg', true), this.#image('exterieur_gain.png'), this.#image('asphalte.jpg')]); grain.wrapT = THREE.RepeatWrapping; grain.generateMipmaps = true; grain.minFilter = THREE.LinearMipmapLinearFilter; grain.anisotropy = 8; this.fond.material.uniforms.image.value = jpg; this.fond.material.uniforms.grain.value = grain;
    // l'éclairage indirect garde les hautes lumières du ciel, sans le disque solaire que la lumière principale remplace
    const rt = new THREE.WebGLRenderTarget(2048, 1024, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping }), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, uniforms: { a: { value: jpg }, b: { value: gain }, tour: { value: TOUR } }, vertexShader: PLEIN, fragmentShader: 'uniform sampler2D a, b; uniform float tour; varying vec2 vUv; void main(){ vec2 u = vec2(fract(vUv.x + tour), vUv.y); vec3 c = texture2D(a, u).rgb * min(exp2(texture2D(b, u).r * 12.), 4.); gl_FragColor = vec4(c, 1.); }' })), sc = new THREE.Scene(), cam = new THREE.Camera(); q.frustumCulled = false; sc.add(q);
    const r = this.r, tm = r.toneMapping, cible = r.getRenderTarget(), ac = r.autoClear; r.toneMapping = THREE.NoToneMapping; r.setRenderTarget(rt); r.render(sc, cam); r.setRenderTarget(cible); r.toneMapping = tm; r.autoClear = ac; rt.texture.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(r); this.env.exterieur = pm.fromEquirectangular(rt.texture).texture; pm.dispose(); rt.dispose(); q.geometry.dispose(); q.material.dispose();
  }
  /** Studio : grande boîte à lumière au plafond, deux bandes latérales, sol clair, murs sombres. */
  #studio() {
    const s = new THREE.Scene(), B = (w, h, d, x, y, z, c, k = 1) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); s.add(m); return m; };
    const mur = new THREE.Mesh(new THREE.SphereGeometry(16, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 p; void main(){ float y = p.y; vec3 c = mix(vec3(.30,.31,.32), vec3(.055,.058,.063), smoothstep(-.06, .16, y)); c = mix(c, vec3(.36), smoothstep(-.02, -.5, y)); gl_FragColor = vec4(c, 1.); }' })); s.add(mur);
    B(10.5, .1, 3.4, 0, 7.2, 0, '#fffdf8', 7.5); B(9, .1, .5, 0, 6.6, -4.4, '#eef4ff', 4); B(9, .1, .5, 0, 6.6, 4.4, '#eef4ff', 4); B(11, 1.1, .1, 0, 3.4, -8.6, '#fffaf0', 5); B(11, 1.1, .1, 0, 3.4, 8.6, '#fffaf0', 4.2); B(.1, 1.5, 6.5, -9, 3.2, 0, '#ffffff', 4.6); B(.1, 1.3, 5.5, 9.4, 3, 0, '#ffffff', 3.6);
    const r = this.r, tm = r.toneMapping; r.toneMapping = THREE.NoToneMapping; const pm = new THREE.PMREMGenerator(r); this.env.studio = pm.fromScene(s, .012, .1, 60, { size: 512, position: new THREE.Vector3(0, 1, 0) }).texture; pm.dispose(); r.toneMapping = tm;
  }
}
