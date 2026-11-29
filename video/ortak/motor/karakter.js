// Karakter denetleyicisi: Blender'dan gelen iskeletli GLB'yi yukler, malzemeleri iyilestirir,
// kemikleri "karakter uzayi" eksenlerinde dondurur (Y yukari, +Z on, +X karakterin solu).
// Her poz bir sozluk: { kemikAdi: [x, y, z] radyan } -- katmanlar toplanarak birlestirilir.
import * as THREE from 'three';
import { gurultu, fbm, clamp, smooth } from './zaman.js';

const ad = (s) => s.replace(/[.\s:/[\]]/g, '');

// --- orgu kazak + ten icin ucduzlemli (triplanar) yordamsal kabartma -------------------------
const KABARTMA_GLSL = /* glsl */`
  varying vec3 vRestPos; varying vec3 vRestNrm;
  uniform float uDesen; uniform float uDesenOlcek; uniform float uDesenGuc;
  float orgu(vec2 p) {
    // V bicimli orgu ilmekleri
    vec2 q = p * uDesenOlcek;
    float x = fract(q.x) - 0.5;
    float y = fract(q.y + abs(x) * 1.15);
    float ilmek = sin(y * 3.14159) * (1.0 - 3.2 * x * x);
    float sira = 0.5 + 0.5 * sin(q.x * 6.2831);
    return ilmek * 0.85 + sira * 0.15;
  }
  float pursuz(vec2 p) { // ten / sac icin ince gurultu
    vec2 i = floor(p * uDesenOlcek), f = fract(p * uDesenOlcek);
    float a = fract(sin(dot(i, vec2(12.9898, 78.233))) * 43758.5453);
    float b = fract(sin(dot(i + vec2(1, 0), vec2(12.9898, 78.233))) * 43758.5453);
    float c = fract(sin(dot(i + vec2(0, 1), vec2(12.9898, 78.233))) * 43758.5453);
    float d = fract(sin(dot(i + vec2(1, 1), vec2(12.9898, 78.233))) * 43758.5453);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
  }
  float desen(vec2 p) { return uDesen > 0.5 ? orgu(p) : pursuz(p); }
  float yukseklik() {
    vec3 w = abs(normalize(vRestNrm)); w = pow(w, vec3(4.0)); w /= (w.x + w.y + w.z);
    return desen(vRestPos.zy) * w.x + desen(vRestPos.xz) * w.y + desen(vRestPos.xy) * w.z;
  }
  vec3 kabartNormal(vec3 surf_pos, vec3 surf_norm, float h) {
    vec2 dHdxy = vec2(dFdx(h), dFdy(h)) * uDesenGuc;
    vec3 vSigmaX = normalize(dFdx(surf_pos)); vec3 vSigmaY = normalize(dFdy(surf_pos));
    vec3 vN = surf_norm; vec3 R1 = cross(vSigmaY, vN); vec3 R2 = cross(vN, vSigmaX);
    float fDet = dot(vSigmaX, R1);
    vec3 vGrad = sign(fDet) * (dHdxy.x * R1 + dHdxy.y * R2);
    return normalize(abs(fDet) * surf_norm - vGrad);
  }
`;

function kabartmaEkle(mat, { orgu = false, olcek = 80, guc = 0.004 } = {}) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uDesen = { value: orgu ? 1 : 0 };
    sh.uniforms.uDesenOlcek = { value: olcek };
    sh.uniforms.uDesenGuc = { value: guc };
    sh.vertexShader = 'varying vec3 vRestPos; varying vec3 vRestNrm;\n' + sh.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\n vRestPos = position; vRestNrm = normal;');
    sh.fragmentShader = KABARTMA_GLSL + sh.fragmentShader.replace(
      '#include <normal_fragment_maps>',
      `#include <normal_fragment_maps>
       { float h = yukseklik(); float sinir = clamp(1.0 - fwidth(h) * 1.5, 0.0, 1.0);
         normal = kabartNormal(-vViewPosition, normal, h * sinir); }`);
  };
  mat.customProgramCacheKey = () => 'kabartma' + (orgu ? 1 : 0) + olcek;
}

function malzemeler(eski) {
  const n = eski.name;
  const renk = eski.color ? eski.color.clone() : new THREE.Color(1, 1, 1);
  let m;
  if (n.startsWith('kazak')) {
    m = new THREE.MeshPhysicalMaterial({ color: renk, roughness: 0.92, sheen: 1.0, sheenRoughness: 0.55,
      sheenColor: new THREE.Color('#c25a5a') });
    kabartmaEkle(m, { orgu: true, olcek: 70, guc: 0.0035 });
  } else if (n.startsWith('ten')) {
    m = new THREE.MeshPhysicalMaterial({ color: renk.clone().multiplyScalar(0.92), roughness: 0.5, sheen: 0.25, sheenRoughness: 0.45,
      sheenColor: new THREE.Color('#ff7a5a'), clearcoat: 0.06, clearcoatRoughness: 0.5 });
    kabartmaEkle(m, { olcek: 420, guc: 0.0006 });
  } else if (n.startsWith('sac') || n.startsWith('sakal') || n.startsWith('kas')) {
    m = new THREE.MeshPhysicalMaterial({ color: renk, roughness: 0.55, sheen: 0.7, sheenRoughness: 0.35,
      sheenColor: new THREE.Color('#8a5a40') });
    kabartmaEkle(m, { olcek: 260, guc: 0.0025 });
  } else if (n.startsWith('goz_beyaz')) {
    m = new THREE.MeshPhysicalMaterial({ color: renk, roughness: 0.12, clearcoat: 1, clearcoatRoughness: 0.03 });
  } else if (n.startsWith('iris') || n.startsWith('gozbebek')) {
    m = new THREE.MeshPhysicalMaterial({ color: renk, roughness: 0.2, clearcoat: 1, clearcoatRoughness: 0.02 });
  } else if (n.startsWith('pantolon')) {
    m = new THREE.MeshPhysicalMaterial({ color: renk, roughness: 0.85, sheen: 0.5, sheenColor: new THREE.Color('#5a6a90') });
    kabartmaEkle(m, { olcek: 300, guc: 0.0012 });
  } else {
    m = new THREE.MeshStandardMaterial({ color: renk, roughness: eski.roughness ?? 0.6, metalness: 0 });
  }
  m.name = n;
  return m;
}

export class Karakter {
  static async yukle(loader, url) {
    const gltf = await loader.loadAsync(url);
    return new Karakter(gltf.scene);
  }

  constructor(sahne) {
    this.grup = new THREE.Group();
    this.ic = new THREE.Group(); // govde ofseti (ziplama, yururken inip kalkma)
    this.grup.add(this.ic);
    this.ic.add(sahne);
    this.kemik = {};
    this.sira = [];
    this.agizlar = [];
    const cache = new Map();
    sahne.traverse((o) => {
      if (o.isBone) { this.kemik[ad(o.name)] = o; this.sira.push(o); }
      if (o.isMesh) {
        o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        const yeni = mats.map((m) => { if (!cache.has(m)) cache.set(m, malzemeler(m)); return cache.get(m); });
        o.material = Array.isArray(o.material) ? yeni : yeni[0];
        if (o.morphTargetDictionary && 'ac' in o.morphTargetDictionary) {
          this.agizlar.push(o);
          const kl = yeni.map((m) => { const c = m.clone(); c.polygonOffset = true; c.polygonOffsetFactor = -2; c.polygonOffsetUnits = -2; return c; });
          o.material = Array.isArray(o.material) ? kl : kl[0];
        }
      }
    });
    sahne.updateMatrixWorld(true);
    const kokTers = sahne.matrixWorld.clone().invert();
    const tmp = new THREE.Matrix4(), p = new THREE.Vector3(), s = new THREE.Vector3();
    for (const b of this.sira) {
      b.userData.dinlenQ = b.quaternion.clone();
      b.userData.dinlenP = b.position.clone();
      const dq = new THREE.Quaternion();
      tmp.multiplyMatrices(kokTers, b.matrixWorld).decompose(p, dq, s);
      b.userData.dunyaQ = dq;
      b.userData.dunyaQt = dq.clone().invert();
    }
    for (const b of this.sira) {
      const par = b.parent && b.parent.isBone ? b.parent : null;
      b.userData.ebeveynQt = par ? par.userData.dunyaQt : new THREE.Quaternion();
    }
    this._e = new THREE.Euler(); this._q = new THREE.Quaternion(); this._q2 = new THREE.Quaternion();
    this.kum = new Map();
  }

  // durum: { poz, ofset:{kemik:[x,y,z]}, bakis:Vector3|null, kirp:0..1, kapakAcik:0..1, agiz:{ac,o,genis,gulumse,uzgun}, govde:[x,y,z] }
  uygula(d) {
    const poz = d.poz || {};
    this.ic.position.set(...(d.govde || [0, 0, 0]));
    for (const b of this.sira) {
      const n = ad(b.name);
      const r = poz[n];
      const parentKum = b.parent && b.parent.isBone ? this.kum.get(b.parent) : null;
      const delta = new THREE.Quaternion();
      if (r) delta.setFromEuler(this._e.set(r[0], r[1], r[2], 'YXZ'));
      this.kum.set(b, parentKum ? parentKum.clone().multiply(delta) : delta.clone());
      // yerel = dinlen * (dunya^-1 * delta * dunya)
      this._q.copy(b.userData.dunyaQt).multiply(delta).multiply(b.userData.dunyaQ);
      b.quaternion.copy(b.userData.dinlenQ).multiply(this._q);
      b.position.copy(b.userData.dinlenP);
      const of = d.ofset && d.ofset[n];
      if (of) b.position.add(new THREE.Vector3(...of).applyQuaternion(b.userData.ebeveynQt));
    }
    // goz kapaklari
    const kirp = clamp(d.kirp || 0);
    const acik = d.kapakAcik ?? 0; // + daha acik (sasirma), - yari kapali
    for (const s of ['L', 'R']) {
      const lid = this.kemik['lid' + s];
      if (!lid) continue;
      const a = -0.18 * acik + kirp * 1.25;
      this._q.setFromAxisAngle(new THREE.Vector3(1, 0, 0), a);
      const q = this._q2.copy(lid.userData.dunyaQt).multiply(this._q).multiply(lid.userData.dunyaQ);
      lid.quaternion.copy(lid.userData.dinlenQ).multiply(q);
    }
    // bakis
    this.grup.updateMatrixWorld(true);
    if (d.bakis) {
      const bas = this.kemik.head;
      const gq = new THREE.Quaternion(); this.ic.getWorldQuaternion(gq);
      const cq = gq.multiply(this.kum.get(bas));
      for (const s of ['L', 'R']) {
        const g = this.kemik['eye' + s];
        const gp = new THREE.Vector3(); g.getWorldPosition(gp);
        const dir = d.bakis.clone().sub(gp).applyQuaternion(cq.clone().invert());
        const yaw = clamp(Math.atan2(dir.x, dir.z), -0.55, 0.55);
        const pitch = clamp(-Math.atan2(dir.y, Math.hypot(dir.x, dir.z)), -0.4, 0.4);
        this._q.setFromEuler(this._e.set(pitch, yaw, 0, 'YXZ'));
        const q = this._q2.copy(g.userData.dunyaQt).multiply(this._q).multiply(g.userData.dunyaQ);
        g.quaternion.copy(g.userData.dinlenQ).multiply(q);
      }
    }
    // agiz sekil anahtarlari
    for (const m of this.agizlar) {
      const a = d.agiz || {};
      const dict = m.morphTargetDictionary, inf = m.morphTargetInfluences;
      for (const k of ['ac', 'o', 'genis', 'gulumse', 'uzgun']) inf[dict[k]] = clamp(a[k] || 0, 0, 1.2);
    }
    this.grup.updateMatrixWorld(true);
  }
}

// ----------------------------------------------------------------- poz kutuphanesi
// Her fonksiyon bir poz sozlugu dondurur; topla() ile birlestirilir.
export function topla(...pozlar) {
  const out = {};
  for (const p of pozlar) {
    if (!p) continue;
    for (const [k, v] of Object.entries(p)) {
      out[k] = out[k] ? out[k].map((x, i) => x + v[i]) : v.slice();
    }
  }
  return out;
}
export function olcekle(p, w) {
  const out = {};
  for (const [k, v] of Object.entries(p)) out[k] = v.map((x) => x * w);
  return out;
}

// Dogal duruş: kollar govdeye yakin, dirsekler hafif bukuk
export const DURUS = {
  upperarmL: [0.05, 0, -0.30], upperarmR: [0.05, 0, 0.30],
  forearmL: [-0.22, 0, 0.02], forearmR: [-0.22, 0, -0.02],
  handL: [0, 0.2, 0], handR: [0, -0.2, 0],
  fingersL: [0, 0, -0.35], fingersR: [0, 0, 0.35],
  indexL: [0, 0, -0.2], indexR: [0, 0, 0.2],
  thumbL: [0, 0, -0.2], thumbR: [0, 0, 0.2],
};

// Nefes + kucuk agirlik kaymasi (tekrarsiz, gurultu tabanli)
export function nefes(t, seed = 0) {
  const n = Math.sin(t * 1.6) * 0.5 + 0.5;
  return {
    chest: [-0.018 * n, 0, 0], spine: [0.006 * n, fbm(t * 0.15, seed) * 0.03, fbm(t * 0.12, seed + 3) * 0.015],
    neck: [fbm(t * 0.3, seed + 5) * 0.03, fbm(t * 0.25, seed + 7) * 0.05, 0],
    head: [fbm(t * 0.4, seed + 9) * 0.035, fbm(t * 0.35, seed + 11) * 0.06, fbm(t * 0.3, seed + 13) * 0.03],
    upperarmL: [0.02 * n, 0, -0.012 * n], upperarmR: [0.02 * n, 0, 0.012 * n],
  };
}

// Yuruyus dongusu. faz radyan, g 0..1 siddet. Govde ofseti de dondurur.
export function yuruyus(faz, g = 1) {
  const s = Math.sin(faz), c = Math.cos(faz);
  const sw = 0.42 * g;
  const diz = (x) => 0.08 + 0.75 * Math.max(0, Math.sin(x)) ** 1.5;
  const poz = {
    thighL: [-sw * s, 0, 0], thighR: [sw * s, 0, 0],
    shinL: [diz(faz + 1.9) * g, 0, 0], shinR: [diz(faz + 1.9 + Math.PI) * g, 0, 0],
    footL: [(sw * s * 0.5 - 0.2 * Math.max(0, -c)) * g, 0, 0], footR: [(-sw * s * 0.5 - 0.2 * Math.max(0, c)) * g, 0, 0],
    hips: [0, 0.09 * s * g, -0.03 * c * g],
    spine: [0.04 * g, -0.05 * s * g, 0.02 * c * g],
    chest: [0, -0.06 * s * g, 0],
    upperarmL: [0.32 * s * g, 0, 0], upperarmR: [-0.32 * s * g, 0, 0],
    forearmL: [-0.18 * g * (1 + s * 0.6), 0, 0], forearmR: [-0.18 * g * (1 - s * 0.6), 0, 0],
    head: [0.03 * Math.abs(c) * g, 0.03 * s * g, 0],
  };
  const bob = (Math.abs(c) * 0.03 - 0.015) * g;
  return { poz, govde: [0, bob, 0] };
}

// Isaret etme: taraf 'R' ya da 'L', yon karakter uzayinda [yaw, pitch] (radyan), g 0..1
export function isaret(taraf, yaw, pitch, g = 1) {
  const sgn = taraf === 'R' ? 1 : -1;
  const p = {};
  p['upperarm' + taraf] = [(-1.35 - pitch) * g, 0, (sgn * 0.15 + -yaw * 0.9) * g];
  p['forearm' + taraf] = [-0.12 * g, 0, 0];
  p['hand' + taraf] = [0.05 * g, 0, 0];
  p['index' + taraf] = [0, 0, sgn * -0.2 * g];          // isaret parmagi duz (durus kivrimini iptal)
  p['fingers' + taraf] = [0, 0, sgn * 1.1 * g];          // diger parmaklar kivrik
  p['thumb' + taraf] = [0, 0, sgn * 0.6 * g];
  p['chest'] = [0, -sgn * 0.06 * g + yaw * 0.15 * g, 0];
  return p;
}

// Konusurken el jestleri: iki el hafifce acilir, gurultuyle oynar
export function konusmaJesti(t, g = 1, seed = 0) {
  const a = 0.5 + 0.5 * fbm(t * 0.9, seed);
  const b = 0.5 + 0.5 * fbm(t * 0.8, seed + 20);
  return {
    upperarmL: [(-0.35 - 0.25 * a) * g, 0, (0.12 + 0.1 * a) * g],
    forearmL: [(-0.9 - 0.35 * a) * g, (-0.25 - 0.2 * a) * g, 0],
    handL: [0.1 * g, -0.5 * g * a, 0.25 * g],
    upperarmR: [(-0.3 - 0.3 * b) * g, 0, (-0.12 - 0.1 * b) * g],
    forearmR: [(-0.85 - 0.4 * b) * g, (0.25 + 0.2 * b) * g, 0],
    handR: [0.1 * g, 0.5 * g * b, -0.25 * g],
    fingersL: [0, 0, 0.2 * g], fingersR: [0, 0, -0.2 * g],
    head: [0.05 * fbm(t * 2.2, seed + 4) * g, 0.06 * fbm(t * 1.3, seed + 6) * g, 0.03 * fbm(t * 1.1, seed + 8) * g],
  };
}

// Sasirma: geri cekilme, eller hafif yukari, kaslar kalkar
export function sasirma(g = 1) {
  return {
    spine: [0.06 * g, 0, 0], chest: [0.05 * g, 0, 0], head: [0.08 * g, 0, 0], neck: [-0.04 * g, 0, 0],
    upperarmL: [-0.25 * g, 0, 0.25 * g], upperarmR: [-0.25 * g, 0, -0.25 * g],
    forearmL: [-0.9 * g, -0.4 * g, 0], forearmR: [-0.9 * g, 0.4 * g, 0],
    handL: [0.4 * g, 0, 0], handR: [0.4 * g, 0, 0],
    fingersL: [0, 0, 0.35 * g], fingersR: [0, 0, -0.35 * g],
  };
}

// Dusunme: bas yana egilir, bir el cenede
export function dusunme(g = 1) {
  return {
    head: [0.05 * g, 0.1 * g, 0.12 * g], neck: [0, 0, 0.05 * g],
    upperarmR: [-0.85 * g, 0, -0.35 * g], forearmR: [-1.9 * g, 0.4 * g, 0], handR: [0.3 * g, 0, 0.2 * g],
    fingersR: [0, 0, 0.6 * g], indexR: [0, 0, 0.3 * g],
    upperarmL: [-0.2 * g, 0, 0.2 * g], forearmL: [-1.2 * g, -0.6 * g, 0],
  };
}

// Goz kirpma: dogal, duzensiz araliklarla (deterministik)
export function kirpma(t, seed = 0) {
  const araliklar = [];
  let x = 0.8 + seed * 0.37;
  while (x < 120) { araliklar.push(x); x += 2.2 + 2.6 * (0.5 + 0.5 * Math.sin(x * 12.9898 + seed)); }
  let v = 0;
  for (const a of araliklar) {
    const d = t - a;
    if (d > 0 && d < 0.2) v = Math.max(v, d < 0.07 ? d / 0.07 : 1 - (d - 0.07) / 0.13);
  }
  return smooth(v);
}

// Dudak senkronu: kare basina { a: aciklik, o: yuvarlaklik, e: genislik } izinden agiz degerleri
export function agizIzi(iz, t, fps = 30) {
  if (!iz || !iz.length) return {};
  const f = t * fps, i = Math.floor(f), u = f - i;
  const A = iz[Math.max(0, Math.min(iz.length - 1, i))], B = iz[Math.max(0, Math.min(iz.length - 1, i + 1))];
  const m = (k) => A[k] + (B[k] - A[k]) * u;
  return { ac: m('a'), o: m('o'), genis: m('e') };
}
