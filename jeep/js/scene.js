// Vue 3D : rendu à la demande, caméra, coupe, mesure.
import * as THREE from 'three';
import { OrbitControls } from '../lib/OrbitControls.js';
import { Decor } from './decor.js';
import { chargerTrames, communs } from './materiaux.js';
export const VUES = { 'Trois quarts avant': [-1, .42, -.95], 'Trois quarts arrière': [1, .45, .95], 'Côté droit': [0, .08, -1], 'Côté gauche': [0, .08, 1], Face: [-1, .1, 0], Arrière: [1, .1, 0], Dessus: [0.001, 1, 0], Dessous: [-.25, -1, -.2] };
const reduit = matchMedia('(prefers-reduced-motion: reduce)');
export class Scene {
  constructor(hote, fin = true) {
    this.hote = hote; const r = this.rendu = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' }); r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.05; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.shadowMap.autoUpdate = false; r.setClearColor(0, 0); hote.prepend(r.domElement); this.toile = r.domElement; this.toile.tabIndex = 0; this.toile.setAttribute('aria-label', 'Modèle 3D du véhicule : glisser pour tourner, pincer ou molette pour zoomer, toucher une pièce pour ouvrir sa fiche');
    const s = this.scene = new THREE.Scene(), d = this.decor = new Decor(r, s); this.soleil = d.soleil; this.sol = d.sol; d.fin = fin; d.finEnv = !matchMedia('(pointer: coarse)').matches; d.auDetail = () => this.salir(); if (matchMedia('(pointer: coarse)').matches) d.soleil.shadow.mapSize.set(2048, 2048);
    this.cam = new THREE.PerspectiveCamera(32, 1, .03, 130); this.cam.position.set(-5.4, 2.5, -5.2); const c = this.ctrl = new OrbitControls(this.cam, this.toile); c.enableDamping = true; c.dampingFactor = .12; c.zoomToCursor = true; c.minDistance = .06; c.maxDistance = 24; c.target.set(1.3, .72, 0); c.addEventListener('change', () => this.salir()); c.addEventListener('start', () => { this.trajet = null; this.auClic?.(); }); this.sale = true; this.ombre = true; this.temps = 0; this.ticks = []; this.lent = 0; this.reel = 0;
    this.plan = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0); this.mes = new THREE.Group(); s.add(this.mes); new ResizeObserver(() => this.taille()).observe(hote); this.taille(); r.setAnimationLoop(t => this.boucle(t));
  }
  /** Trames de matière et décor ; à attendre avant la première image. */
  async preparer(nom, sombre) { await Promise.all([chargerTrames('decor/trames.webp', this.rendu), this.decor.choisir(nom, sombre)]); this.salir(true); }
  async changerDecor(nom, sombre) { await this.decor.choisir(nom, sombre); this.salir(true); }
  salir(ombre) { this.sale = true; if (ombre) this.ombre = true; }
  taille() { const w = this.hote.clientWidth, h = this.hote.clientHeight; if (!w || !h) return; const q = this.ratio = Math.min(devicePixelRatio || 1, 2); this.rendu.setPixelRatio(q); this.rendu.setSize(w, h, false); this.cam.aspect = w / h; this.cam.fov = w / h < 1 ? 38 : 32; const o = w >= 620 ? 74 : 24; this.cam.setViewOffset(w, h, -o, 0, w, h); this.cam.updateProjectionMatrix(); this.salir(); }
  boucle(t) {
    const dt = Math.min(.1, (t - this.temps) / 1000); const brut = t - this.temps; this.temps = t; let anim = false; for (const f of this.ticks) if (f(dt)) anim = true;
    if (this.trajet) { const j = this.trajet; j.k = Math.min(1, j.k + dt / j.d); const e = j.k < .5 ? 4 * j.k ** 3 : 1 - (-2 * j.k + 2) ** 3 / 2; this.ctrl.target.lerpVectors(j.t0, j.t1, e); const s = this.sph.set(j.s0.radius * (j.s1.radius / j.s0.radius) ** e, j.s0.phi + (j.s1.phi - j.s0.phi) * e, j.s0.theta + j.dth * e); this.cam.position.setFromSpherical(s).add(this.ctrl.target); if (j.k >= 1) this.trajet = null; anim = true; }
    this.ctrl.update(); if (!this.sale && !anim) { if (this.reel !== this.ratio && this.lent) { this.reel = this.ratio; this.rendu.setPixelRatio(this.ratio); this.peindre(); } return; }
    // sur un appareil lent, on allège la définition pendant le mouvement et on la rétablit à l'arrêt
    if (brut < 400) this.moy = (this.moy || 16) * .9 + brut * .1; this.lent = this.moy > 42; const vise = this.lent ? Math.min(1, this.ratio) : this.ratio; if (vise !== this.reel) { this.reel = vise; this.rendu.setPixelRatio(vise); }
    if (this.ombre && (!anim || !this.lent || (this.nb = (this.nb || 0) + 1) % 6 === 0)) { this.rendu.shadowMap.needsUpdate = true; this.ombre = false; } this.sale = false; this.peindre();
  }
  /** L'œil s'habitue à la pénombre de l'habitacle ; sous la voiture et en vue transparente, une lampe d'atelier suit la caméra. */
  exposer() {
    const p = this.cam.position, d = Math.max(.75 - p.x, p.x - 3.25, Math.abs(p.z) - .7, .55 - p.y, p.y - 1.56), k = Math.min(1, Math.max(0, .5 - d * 8)), e = k * k * (3 - 2 * k), v = Math.min(1, Math.max(0, (.34 - p.y) / .32)), b = Math.max(v * v * (3 - 2 * v) * (1 - e), this.fouille?.() ? .8 : 0);
    communs.uRebond.value = Math.max(.26 * e, .16 * (this.ouverture?.() || 0)) + .17 * b; this.rendu.toneMappingExposure = 1.05 * (this.decor.expo || 1) * (1 + e * (this.decor.nom === 'studio' ? 2.4 : .95) + b * .25); this.decor.dessous(b, p, this.ctrl.target);
  }
  peindre() { const haut = this.cam.position.y > this.sol.position.y + .02; this.exposer(); this.decor.ombre.visible = haut && !this.sansSol; this.decor.contact.material.opacity = Math.max(0, communs.uOcc.value * 2 - 1); this.decor.contact.visible = haut && !!this.decor.pretContact && this.decor.contact.material.opacity > 0; this.decor.fond.visible = haut; this.scene.background = haut ? null : this.decor.fosse; this.rendu.render(this.scene, this.cam); this.apres?.(); }
  sph = new THREE.Spherical();
  /** Amène la caméra vers une boîte, selon une direction (sinon la direction courante). */
  cadrer(boite, dir, { marge = 1.25, d = .9, min = .22 } = {}) {
    if (boite.isEmpty()) return; const b = boite.getBoundingSphere(new THREE.Sphere()), r = Math.max(b.radius, min), a = this.cam.fov * Math.PI / 360, h = Math.atan(Math.tan(a) * this.cam.aspect * (1 - (this.hote.clientWidth >= 620 ? 148 : 48) / this.hote.clientWidth)), dist = r * marge / Math.sin(Math.min(a, h)); const v = dir ? new THREE.Vector3(...(dir.isVector3 ? dir.toArray() : dir)) : this.cam.position.clone().sub(this.ctrl.target); v.normalize().multiplyScalar(Math.min(dist, 22));
    const s0 = new THREE.Spherical().setFromVector3(this.cam.position.clone().sub(this.ctrl.target)), s1 = new THREE.Spherical().setFromVector3(v); s1.makeSafe(); let dth = s1.theta - s0.theta; dth = Math.atan2(Math.sin(dth), Math.cos(dth)); this.trajet = { k: 0, d: reduit.matches ? .001 : d, t0: this.ctrl.target.clone(), t1: b.center.clone(), s0, s1, dth }; this.salir();
  }
  coupe(axe, v, inverse) { if (!axe) { this.rendu.clippingPlanes = []; this.salir(); return null; } const s = inverse ? -1 : 1, n = { x: [1, 0, 0], y: [0, 0, 1], z: [0, -1, 0] }[axe]; const p = v / 1000 * { x: 1, y: -1, z: 1 }[axe]; this.plan.normal.set(...n).multiplyScalar(s); const o = new THREE.Vector3({ x: 1, y: 0, z: 0 }[axe] * p, axe === 'z' ? p : 0, axe === 'y' ? p : 0); this.plan.constant = -this.plan.normal.dot(o); this.rendu.clippingPlanes = [this.plan]; this.salir(); return this.plan; }
  rayon(x, y) { const b = this.toile.getBoundingClientRect(), R = this.R || (this.R = new THREE.Raycaster()); R.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), this.cam); return R; }
  ecran(p) { const v = p.clone().project(this.cam); return { x: (v.x + 1) / 2 * this.hote.clientWidth, y: (1 - v.y) / 2 * this.hote.clientHeight, ok: v.z < 1 }; }
  mesures(pts) {
    for (const o of [...this.mes.children]) { o.geometry.dispose(); this.mes.remove(o); } const m = new THREE.MeshBasicMaterial({ color: '#e2261b', depthTest: false, transparent: true });
    for (const p of pts) { const s = new THREE.Mesh(new THREE.SphereGeometry(1, 12, 10), m); s.position.copy(p); s.renderOrder = 20; s.onBeforeRender = () => { const k = this.cam.position.distanceTo(p) * .0045; s.scale.setScalar(k); s.updateMatrixWorld(); }; s.scale.setScalar(this.cam.position.distanceTo(p) * .0045); this.mes.add(s); }
    if (pts.length === 2) { const L = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: '#e2261b', depthTest: false, transparent: true })); L.renderOrder = 19; this.mes.add(L); } this.salir();
  }
}
