// Orman ortami: arazi, nehir, ornekli bitki ortusu (ruzgar golgelendiricili), isik huzmeleri,
// toz parcaciklari ve hayvanlar. Varliklar Blender'dan gelen orman.glb'den alinir.
import * as THREE from 'three';
import { fbm2, rastgele, clamp, smooth, gurultu, fbm } from './zaman.js';

// ----------------------------------------------------------------- yardimcilar
export function tuvalDoku(w, h, ciz, { tekrar = false, srgb = true } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  ciz(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (tekrar) { t.wrapS = t.wrapT = THREE.RepeatWrapping; }
  t.anisotropy = 4;
  return t;
}

const RUZGAR_GLSL = /* glsl */`
  uniform float uZaman; uniform float uRuzgar;
  vec3 ruzgar(vec3 p, vec3 kok, float boy) {
    float faz = dot(kok.xz, vec2(0.13, 0.17));
    float s = sin(uZaman * 1.3 + faz) * 0.6 + sin(uZaman * 2.7 + faz * 2.3) * 0.25 + sin(uZaman * 0.6 + faz * 0.5) * 0.4;
    return vec3(s, 0.0, s * 0.6) * boy * uRuzgar;
  }
`;

// InstancedMesh malzemesine ruzgar ekle. kokY: koke gore yukseklik olcegi
export function ruzgarEkle(mat, zaman, { guc = 0.05, ust = 1.0, mod = 'yukseklik' } = {}) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uZaman = zaman;
    sh.uniforms.uRuzgar = { value: guc };
    sh.vertexShader = RUZGAR_GLSL + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      #ifdef USE_INSTANCING
        vec3 kokW = vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]);
      #else
        vec3 kokW = vec3(0.0);
      #endif
      float boyH = ${mod === 'uv' ? 'uv.y' : `max(0.0, position.y) / ${ust.toFixed(3)}`};
      transformed += ruzgar(transformed, kokW, boyH * boyH);`);
  };
  mat.customProgramCacheKey = () => 'ruzgar' + mod + ust;
  return mat;
}

// GLB'deki bir varligin (kok nesne) alt mesh'lerini kok uzayinda topla
export function varlikParcalari(glb, ad) {
  const kok = glb.getObjectByName(ad);
  if (!kok) throw new Error('varlik yok: ' + ad);
  kok.updateMatrixWorld(true);
  const ters = kok.matrixWorld.clone().invert();
  const out = [];
  kok.traverse((o) => {
    if (o.isMesh) {
      const g = o.geometry.clone();
      g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(ters, o.matrixWorld));
      out.push({ ad: o.name, geo: g, mat: o.material });
    }
  });
  return out;
}

// ----------------------------------------------------------------- arazi ve nehir
export class Arazi {
  constructor({ boyut = 260, bolum = 260, nehir }) {
    this.nehir = nehir; // { z(x), genislik, derinlik, suY }
    const geo = new THREE.PlaneGeometry(boyut, boyut, bolum, bolum);
    geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position;
    const renk = new Float32Array(pos.count * 3);
    const c = new THREE.Color();
    const cim1 = new THREE.Color('#4c7a2c'), cim2 = new THREE.Color('#6f9a36'), cim3 = new THREE.Color('#355f25');
    const toprak = new THREE.Color('#6b5235'), kum = new THREE.Color('#8f7a55'), yosun = new THREE.Color('#3f5f2a');
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i);
      const y = this.yukseklik(x, z);
      pos.setY(i, y);
      const n = fbm2(x * 0.08, z * 0.08);
      c.copy(cim1).lerp(cim2, clamp(0.5 + n));
      c.lerp(cim3, clamp(fbm2(x * 0.03 + 5, z * 0.03) * 1.5));
      const dn = this.nehirUzaklik(x, z);
      const kiyi = 1 - smooth((dn - nehir.genislik * 0.5) / 2.5);
      c.lerp(kum, kiyi * 0.45);
      if (dn < nehir.genislik * 0.5) c.copy(toprak).lerp(new THREE.Color('#1f4a44'), 0.6 + 0.2 * n);
      const ac = Math.hypot(x, z);
      c.lerp(new THREE.Color('#7c9a3e'), (1 - smooth((ac - 5) / 6)) * 0.35); // aciklik isigi
      renk.set([c.r, c.g, c.b], i * 3);
    }
    geo.setAttribute('color', new THREE.BufferAttribute(renk, 3));
    geo.computeVertexNormals();
    this.mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.96, metalness: 0 }));
    this.mesh.receiveShadow = true;
  }
  nehirUzaklik(x, z) { return Math.abs(z - this.nehir.z(x)); }
  yukseklik(x, z) {
    const r = Math.hypot(x, z);
    let h = fbm2(x * 0.018, z * 0.018) * 4.5 * smooth((r - 10) / 40) + fbm2(x * 0.08, z * 0.08) * 0.35;
    h += smooth((r - 70) / 60) * 10; // uzak tepeler
    h *= 1 - (1 - smooth((r - 6) / 10)) * 0.9; // aciklik duz
    const n = this.nehir, d = this.nehirUzaklik(x, z), w = n.genislik * 0.5;
    const yatak = 1 - smooth((d - w * 0.2) / (w * 1.6));
    h = h * (1 - yatak) + (n.suY - n.derinlik) * yatak;
    return h;
  }
}

export function nehirSu(nehir, zaman, { x0 = -140, x1 = 140, adim = 1 } = {}) {
  const N = Math.round((x1 - x0) / adim);
  const geo = new THREE.BufferGeometry();
  const pos = [], uv = [], idx = [];
  const w = nehir.genislik * 0.5 + 0.8;
  for (let i = 0; i <= N; i++) {
    const x = x0 + i * adim, z = nehir.z(x);
    const dz = (nehir.z(x + 0.1) - z) / 0.1;
    const nx = -dz, nz = 1, l = Math.hypot(nx, nz);
    for (const s of [-1, 1]) {
      pos.push(x + (nx / l) * w * s, nehir.suY, z + (nz / l) * w * s);
      uv.push(i * adim / 6, (s + 1) / 2 * (w * 2 / 6));
    }
    if (i < N) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  // akan su: iki kayan normal haritasi golgelendiricide karistirilir
  const nrm = tuvalDoku(256, 256, (ctx, W, H) => {
    const img = ctx.createImageData(W, H);
    const hgt = (x, y) => {
      let v = 0;
      for (let k = 1; k <= 4; k++) v += Math.sin((x * k * 2 + Math.sin(y * 0.05 * k) * 8) * Math.PI * 2 / W * (k + 1)) * Math.cos((y * k + x * 0.3) * Math.PI * 2 / H * k) / k;
      return v;
    };
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const dx = hgt(x + 1, y) - hgt(x - 1, y), dy = hgt(x, y + 1) - hgt(x, y - 1);
      const n = new THREE.Vector3(-dx * 0.8, -dy * 0.8, 1).normalize();
      const o = (y * W + x) * 4;
      img.data[o] = (n.x * 0.5 + 0.5) * 255; img.data[o + 1] = (n.y * 0.5 + 0.5) * 255; img.data[o + 2] = (n.z * 0.5 + 0.5) * 255; img.data[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  }, { tekrar: true, srgb: false });
  const mat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color('#2f7f86'), roughness: 0.03, metalness: 0, transparent: true, opacity: 0.93,
    normalMap: nrm, normalScale: new THREE.Vector2(0.3, 0.3), envMapIntensity: 1.6, clearcoat: 1.0, clearcoatRoughness: 0.02, specularIntensity: 1,
  });
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uZaman = zaman;
    sh.fragmentShader = 'uniform float uZaman;\n' + sh.fragmentShader.replace('#include <normal_fragment_maps>', `
      vec3 n1 = texture2D(normalMap, vNormalMapUv + vec2(-uZaman * 0.22, 0.0)).xyz * 2.0 - 1.0;
      vec3 n2 = texture2D(normalMap, vNormalMapUv * 1.7 + vec2(-uZaman * 0.31, uZaman * 0.05)).xyz * 2.0 - 1.0;
      vec3 mapN = normalize(vec3((n1.xy + n2.xy) * normalScale, n1.z * n2.z));
      normal = normalize(tbn * mapN);`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `
      float kenar = smoothstep(0.0, 0.18, vNormalMapUv.y) * smoothstep(0.0, 0.18, ${(w * 2 / 6).toFixed(3)} - vNormalMapUv.y);
      diffuseColor.a *= mix(0.35, 1.0, kenar);
      #include <opaque_fragment>`);
  };
  const m = new THREE.Mesh(geo, mat);
  m.receiveShadow = true;
  m.renderOrder = 2;
  return m;
}

// ----------------------------------------------------------------- ornekli bitki ortusu
export function yaprakDokusu() {
  return tuvalDoku(256, 256, (ctx, W, H) => {
    ctx.clearRect(0, 0, W, H);
    const r = rastgele(5);
    for (let i = 0; i < 9; i++) {
      const x = 40 + r() * 176, y = 40 + r() * 176, a = r() * Math.PI * 2, s = 30 + r() * 26;
      ctx.save(); ctx.translate(x, y); ctx.rotate(a);
      const g = ctx.createLinearGradient(-s, 0, s, 0);
      const l = 72 + r() * 22;
      g.addColorStop(0, `hsl(0,0%,${l - 18}%)`); g.addColorStop(1, `hsl(0,0%,${l + 10}%)`);
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.moveTo(-s, 0); ctx.quadraticCurveTo(0, -s * 0.55, s, 0); ctx.quadraticCurveTo(0, s * 0.55, -s, 0); ctx.fill();
      ctx.strokeStyle = 'rgba(60,60,60,0.35)'; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(-s, 0); ctx.lineTo(s * 0.9, 0); ctx.stroke();
      ctx.restore();
    }
  });
}

export function ornekle(parcalar, matrisler, { golge = true, alGolge = true, malzeme = null, renkler = null } = {}) {
  const grup = new THREE.Group();
  for (const p of parcalar) {
    const m = malzeme ? malzeme(p) : p.mat;
    const im = new THREE.InstancedMesh(p.geo, m, matrisler.length);
    matrisler.forEach((mx, i) => im.setMatrixAt(i, mx));
    if (renkler && renkler(p)) matrisler.forEach((_, i) => im.setColorAt(i, renkler(p)(i)));
    im.castShadow = golge; im.receiveShadow = alGolge;
    im.frustumCulled = false;
    im.userData.ad = p.ad;
    grup.add(im);
  }
  return grup;
}

export function matris(x, y, z, olcek = 1, donus = 0, egim = [0, 0]) {
  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(egim[0], donus, egim[1]));
  return m.compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(olcek, olcek, olcek));
}

// Cimen yapragi geometrisi (egrilmis, sivrilen serit)
export function cimenGeo() {
  const g = new THREE.BufferGeometry();
  const pos = [], uv = [], col = [], idx = [];
  const seg = 4;
  for (let i = 0; i <= seg; i++) {
    const v = i / seg, w = 0.045 * (1 - v * 0.92), bend = v * v * 0.25;
    for (const s of [-1, 1]) {
      pos.push(s * w, v, bend); uv.push((s + 1) / 2, v);
      const k = 0.35 + 0.65 * v;
      col.push(k, k, k);
    }
    if (i < seg) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  // aydinlatmayi yumusatmak icin normalleri yukari egdir
  const n = g.attributes.normal;
  for (let i = 0; i < n.count; i++) { const v = new THREE.Vector3(n.getX(i), n.getY(i) + 1.5, n.getZ(i)).normalize(); n.setXYZ(i, v.x, v.y, v.z); }
  return g;
}

// ----------------------------------------------------------------- isik huzmeleri ve toz
export function isikHuzmesi(zaman) {
  const mat = new THREE.ShaderMaterial({
    uniforms: { uZaman: zaman, uGuc: { value: 0.22 }, uRenk: { value: new THREE.Color('#fff1c8') }, uTohum: { value: 0 } },
    vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV; varying float vUz;
      void main(){ vUv = uv; vec4 wp = modelMatrix * vec4(position,1.0);
        vN = normalize(mat3(modelMatrix) * normal); vV = normalize(cameraPosition - wp.xyz); vUz = length(cameraPosition - wp.xyz);
        gl_Position = projectionMatrix * viewMatrix * wp; }`,
    fragmentShader: `uniform float uZaman, uGuc, uTohum; uniform vec3 uRenk; varying vec2 vUv; varying vec3 vN; varying vec3 vV; varying float vUz;
      void main(){
        float kenar = pow(abs(dot(vN, vV)), 1.6);
        float boy = smoothstep(0.0, 0.25, vUv.y) * smoothstep(1.0, 0.55, vUv.y);
        float titre = 0.75 + 0.25 * sin(uZaman * 0.9 + uTohum * 6.0 + vUv.x * 12.0);
        gl_FragColor = vec4(uRenk * uGuc * kenar * boy * titre * smoothstep(1.5, 7.0, vUz), 1.0);
      }`,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false,
  });
  return mat;
}

export function tozParcaciklari(zaman, { merkez = new THREE.Vector3(), yaricap = 14, yukseklik = 8, sayi = 2500, tohum = 3 } = {}) {
  const r = rastgele(tohum);
  const geo = new THREE.BufferGeometry();
  const p = new Float32Array(sayi * 3), s = new Float32Array(sayi);
  for (let i = 0; i < sayi; i++) {
    const a = r() * Math.PI * 2, d = Math.sqrt(r()) * yaricap;
    p.set([merkez.x + Math.cos(a) * d, merkez.y + r() * yukseklik, merkez.z + Math.sin(a) * d], i * 3);
    s[i] = r();
  }
  geo.setAttribute('position', new THREE.BufferAttribute(p, 3));
  geo.setAttribute('tohum', new THREE.BufferAttribute(s, 1));
  const mat = new THREE.ShaderMaterial({
    uniforms: { uZaman: zaman, uBoy: { value: 0.035 }, uGuc: { value: 0.9 } },
    vertexShader: `attribute float tohum; uniform float uZaman, uBoy; varying float vA;
      void main(){ vec3 q = position;
        q.x += sin(uZaman * 0.3 + tohum * 40.0) * 0.6; q.y += sin(uZaman * 0.21 + tohum * 23.0) * 0.4 + uZaman * 0.05 * (tohum - 0.5);
        q.z += cos(uZaman * 0.27 + tohum * 31.0) * 0.6;
        vec4 mv = modelViewMatrix * vec4(q, 1.0);
        gl_PointSize = uBoy * (1.0 + tohum) * 1080.0 / -mv.z;
        vA = 0.5 + 0.5 * sin(uZaman * 2.0 + tohum * 60.0);
        gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform float uGuc; varying float vA;
      void main(){ float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d);
        gl_FragColor = vec4(vec3(1.0, 0.92, 0.7) * a * vA * uGuc, 1.0); }`,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
  });
  const pts = new THREE.Points(geo, mat);
  pts.frustumCulled = false;
  return pts;
}

// ----------------------------------------------------------------- hayvanlar
export function kanatDokusu(renk1, renk2, tohum = 1) {
  return tuvalDoku(128, 128, (ctx, W, H) => {
    ctx.clearRect(0, 0, W, H);
    const g = ctx.createRadialGradient(10, H / 2, 5, 10, H / 2, W);
    g.addColorStop(0, renk1); g.addColorStop(0.75, renk2); g.addColorStop(1, '#1a1208');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(4, H * 0.5);
    ctx.bezierCurveTo(W * 0.4, -H * 0.05, W * 1.05, H * 0.05, W * 0.92, H * 0.42);
    ctx.bezierCurveTo(W * 0.85, H * 0.52, W * 0.95, H * 0.9, W * 0.55, H * 0.98);
    ctx.bezierCurveTo(W * 0.3, H, W * 0.1, H * 0.7, 4, H * 0.5);
    ctx.fill();
    ctx.strokeStyle = '#1a1208'; ctx.lineWidth = 5; ctx.stroke();
    ctx.fillStyle = 'rgba(255,255,255,0.85)';
    const r = rastgele(tohum);
    for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.arc(W * (0.75 + r() * 0.15), H * (0.2 + r() * 0.6), 3 + r() * 3, 0, 7); ctx.fill(); }
  });
}

// Bir hayvan varligini klonla; hareketli parcalari (kanat, bacak, kuyruk) adla bul
export function hayvan(glb, ad) {
  const src = glb.getObjectByName(ad);
  const k = src.clone(true);
  k.position.set(0, 0, 0);
  const parca = {};
  k.traverse((o) => {
    if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; }
    const n = o.name.replace(ad + '_', '');
    parca[n] = o;
  });
  const g = new THREE.Group(); g.add(k);
  g.userData.parca = parca;
  return g;
}

// Kanat cirpma (kus/ari/kelebek): kanatL/R yerel Z ekseninde doner
export function kanatCirp(h, aci) {
  const p = h.userData.parca;
  if (p['kanatL']) p['kanatL'].rotation.z = aci;
  if (p['kanatR']) p['kanatR'].rotation.z = -aci;
}

// Hayvani bir yol uzerinde ilerlet: yol(t) -> Vector3, bakis yonu turev ile
export function yolaYerlestir(h, yol, t, dt = 0.05, egim = true) {
  const a = yol(t), b = yol(t + dt);
  h.position.copy(a);
  const d = b.clone().sub(a);
  if (d.lengthSq() > 1e-8) {
    h.rotation.set(0, Math.atan2(d.x, d.z), 0, 'YXZ');
    if (egim) h.rotation.x = -Math.atan2(d.y, Math.hypot(d.x, d.z));
  }
}
