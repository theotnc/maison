// Lecteur de dépose : applique au véhicule l'état correspondant à un instant t de la séquence.
import * as THREE from 'three';
const borne = x => x < 0 ? 0 : x > 1 ? 1 : x;
export class Lecteur {
  constructor(veh) { this.veh = veh; this.etapes = []; this.t = 0; this.duree = 0; this.joue = false; this.vitesse = 1; this.i = -1; }
  charger(etapes, { cible = null, ouvre = null } = {}) {   // ouvre : ouvrant à lever avant la première opération
    const long = etapes.length > 60; let t = ouvre ? 1.4 : .4; this.cible = cible; this.ouvre = ouvre; this.k0 = this.veh.ouvertures.get(ouvre) || 0; const deja = new Set();
    this.etapes = etapes.map(s => {
      const vis = s.ids.some(i => this.veh.parts.get(i)?.b.length), dur = (s.cible ? 5.5 : long ? 1.5 : etapes.length > 14 ? 1.7 : 2.6) + (vis ? (s.cible ? 1 : .5) : 0) + (s.proc.dep ? 3 : 0), e = { ...s, t0: t, dur, vis }; t += dur * .94; s.ids.forEach(i => deja.add(i));
      if (s.proc.dep) { const r = s.proc.dep[0].map(x => new RegExp('^(?:' + x + ')$')), v = s.proc.dep[1]; e.lift = { set: new Set([...this.veh.parts.keys()].filter(i => !deja.has(i) && r.some(x => x.test(i)))), v: new THREE.Vector3(v[0] / 1000, v[2] / 1000, -v[1] / 1000) }; s.ids.forEach(i => e.lift.set.add(i)); }
      return e;
    });
    this.duree = t + .6; this.aller(0);
  }
  vider() { this.etapes = []; this.joue = false; this.t = this.duree = 0; this.i = -1; this.cible = null; const v = this.veh; v.dep.clear(); v.dvis = null; v.lifts = []; if (this.ouvre) v.ouvertures.set(this.ouvre, this.k0); this.ouvre = null; }
  aller(t) {
    const v = this.veh; this.t = Math.max(0, Math.min(this.duree, t)); v.dep.clear(); v.dvis = new Map(); v.lifts = []; this.i = -1; if (this.ouvre) v.ouvertures.set(this.ouvre, Math.max(this.k0, borne((this.t - .2) / 1.1)));
    this.etapes.forEach((e, i) => {
      const k = (this.t - e.t0) / e.dur; if (k <= 0) return; if (k < 1 || i === this.etapes.length - 1) { if (this.i < 0 || k < .94) this.i = i; } const n = e.ids.length, d0 = e.vis ? .42 : .06, l = e.lift ? .3 : .4, et = 1 - d0 - l;
      e.ids.forEach((id, j) => { if (e.vis) v.dvis.set(id, borne(k / (d0 + .06))); v.dep.set(id, e.lift ? borne((k - .72) / .28) : borne((k - d0 - et * (n > 1 ? j / (n - 1) : 0)) / l)); });
      if (e.lift) v.lifts.push({ set: e.lift.set, v: e.lift.v, k: borne((k - .3) / .5) });
    });
    if (this.i < 0 && this.t >= this.duree - .7) this.i = this.etapes.length - 1;
  }
  avancer(dt) { if (!this.joue) return false; this.aller(this.t + dt * this.vitesse); if (this.t >= this.duree) this.joue = false; return true; }
  versEtape(i) { const e = this.etapes[Math.max(0, Math.min(this.etapes.length - 1, i))]; if (e) this.aller(e.t0 + .001); }
}
