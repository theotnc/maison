// Matériaux physiques. Les teintes de carrosserie sont celles du nuancier Jeep 2000.
import * as THREE from 'three';
export const TEINTES = { 'Bleu Patriot (PBT)': '#0c1c3c', 'Vert Forest (PGT)': '#10291d', 'Rouge Flame (PR4)': '#a30d12', 'Noir (PX8)': '#08090a', 'Blanc Stone (PW1)': '#e4e3da', 'Argent Bright (PS2)': '#9da2a6', 'Champagne (PTK)': '#a3957c', 'Rouge Sienna (PMT)': '#4a1210' };
const S = (color, rough, metal = 0, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, side: THREE.DoubleSide, ...o });
const V = (color, op, rough = .06, o = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: rough, metalness: 0, transparent: true, opacity: op, side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 1.6, ...o });
export function creerMateriaux() {
  const M = {
    peinture: new THREE.MeshPhysicalMaterial({ color: '#0c1c3c', metalness: .35, roughness: .42, clearcoat: 1, clearcoatRoughness: .04, side: THREE.DoubleSide }),
    peinture_int: S('#101b30', .55, .1), peinture_noire: S('#101112', .45, .2), appret: S('#6d7174', .7, .1), tole: S('#8f9498', .5, .55),
    plastique_noir: S('#17181a', .62), plastique_gris: S('#4a4c4f', .7), plastique_clair: S('#b9b6ad', .6), plastique_beige: S('#8c8272', .8), bakelite: S('#25211e', .5), plastique_translucide: V('#dfe3dc', .72, .45, { depthWrite: true }), 
    caoutchouc: S('#121212', .88), pneu: S('#151516', .93), courroie: S('#1b1b1c', .85),
    verre: V('#cfe3dc', .2), verre_teinte: V('#26302e', .55), verre_optique: V('#eef4f6', .34, .1), rouge: V('#b00812', .86, .15, { depthWrite: true }), ambre: V('#e8720c', .88, .15, { depthWrite: true }),
    chrome: S('#e9ecee', .08, 1), acier: S('#a9adb1', .36, .95), acier_brut: S('#6f7275', .52, .85), zinc: S('#c0c2bd', .34, .95), bichromate: S('#b59a4e', .38, .9), alu: S('#b8bbbe', .42, .85), alu_brut: S('#a3a6a8', .62, .7), alu_poli: S('#d4d7d9', .2, 1), jante: S('#c4c7c9', .3, .85), fonte: S('#4d4b49', .74, .55), fonte_rouille: S('#5d4436', .85, .4), fonte_peinte: S('#1a1b1d', .5, .25), rouille: S('#6b4632', .9, .3), cuivre: S('#b0683a', .35, .95), laiton: S('#b99444', .35, .95), plomb: S('#77797b', .6, .6),
    joint: S('#2f4a63', .8), papier: S('#d9cda8', .95), carton: S('#c98b2e', .9), mousse: S('#3a3a3c', 1), tissu: S('#5a5b5f', .96), tissu_fonce: S('#33353a', .97), cuir: S('#6d6455', .62), moquette: S('#2f3134', 1), ciel: S('#c3bfb4', 1), etiquette: S('#e9e9e4', .6), fil: S('#1c1c1e', .7), fil_rouge: S('#8e1512', .6), ecran: S('#0b0d0f', .25), aiguille: S('#e05212', .5, 0, { emissive: '#5a1800' }), friction: S('#5a4d43', .95), graisse: S('#7b5b18', .4), jaune: S('#d8a712', .5), blanc: S('#e6e6e2', .5), bleu: S('#1c4f9c', .5), vert: S('#2d7a3c', .5), beton: S('#8a8a86', .95)
  };
  for (const k in M) M[k].name = k; return M;
}
