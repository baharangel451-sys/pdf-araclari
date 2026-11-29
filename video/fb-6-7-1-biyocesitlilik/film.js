// "Doğanın Gizli Dengesi" — FB.6.7.1 Biyoçeşitlilik. Deterministik 60 sn film.
// kur() dunyayi bir kez kurar; kare(t) verilen saniyedeki tum durumu hesaplar ve cizer.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Dunya } from '../ortak/motor/dunya.js';
import { iz, aralik, smooth, smoother, easeInOut, easeOut, clamp, lerp, fbm, rastgele } from '../ortak/motor/zaman.js';
import {
  Karakter, topla, olcekle, DURUS, nefes, yuruyus, isaret, konusmaJesti, sasirma, kirpma, agizIzi,
} from '../ortak/motor/karakter.js';
import {
  Arazi, nehirSu, varlikParcalari, ornekle, matris, cimenGeo, yaprakDokusu, ruzgarEkle, isikHuzmesi,
  tozParcaciklari, hayvan, kanatCirp, yolaYerlestir, kanatDokusu,
} from '../ortak/motor/doga.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const NEHIR = { z: (x) => 15 + 4 * Math.sin(x / 16), genislik: 7, derinlik: 1.1, suY: -0.55 };

export async function kur(canvas, { genislik = 1920, yukseklik = 1080, temel = '.' } = {}) {
  const zam = await (await fetch(`${temel}/zamanlama.json`)).json();
  const D = new Dunya(canvas, { genislik, yukseklik });
  D.gunesAyarla(40, 35);
  const zaman = { value: 0 };
  const yuk = new GLTFLoader();
  const [orman, konak] = await Promise.all([
    yuk.loadAsync(`${temel}/../ortak/varliklar/orman.glb`),
    Karakter.yukle(yuk, `${temel}/../ortak/varliklar/mr_konak.glb`),
  ]);
  const glb = orman.scene;

  // dudak izleri
  const agiz = {};
  await Promise.all(zam.anlatim.map(async (a) => {
    agiz[a.id] = await (await fetch(`${temel}/ses/anlatim/${a.id}.agiz.json`)).json();
  }));

  // ------------------------------------------------------------- arazi + nehir
  const arazi = new Arazi({ nehir: NEHIR });
  const H = (x, z) => arazi.yukseklik(x, z);
  D.sahne.add(arazi.mesh);
  D.sahne.add(nehirSu(NEHIR, zaman));

  // kamera yolu (Sahne 1 hava cekimi) -- agaclar bu yoldan uzak tutulur
  const ucusYolu = new THREE.CatmullRomCurve3([
    V(-78, 26, 26), V(-55, 15, 14), V(-34, 6.5, 10.5), V(-18, 3.6, 12.0), V(-7, 2.6, 9.5), V(-1.2, 1.9, 5.2), V(0.4, 1.75, 4.2),
  ], false, 'catmullrom', 0.4);
  const yolOrnek = ucusYolu.getSpacedPoints(200);
  const yolaUzak = (x, z, y, pay) => yolOrnek.every((p) => p.y > y + 3 || Math.hypot(p.x - x, p.z - z) > pay);

  // ------------------------------------------------------------- agaclar
  const r = rastgele(42);
  const yapTex = yaprakDokusu();
  const mats = new Map();
  const agacMalzeme = (p) => {
    const k = p.ad.includes('yaprak') ? 'yaprak' : p.ad.includes('tac') ? 'tac' : 'govde';
    if (!mats.has(k)) {
      let m;
      if (k === 'yaprak') m = new THREE.MeshStandardMaterial({ map: yapTex, alphaTest: 0.45, side: THREE.DoubleSide, vertexColors: true, roughness: 0.8 });
      else m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: k === 'tac' ? 0.85 : 0.95 });
      if (k !== 'govde') ruzgarEkle(m, zaman, { guc: 0.12, ust: 11 });
      mats.set(k, m);
    }
    return mats.get(k);
  };
  const turler = ['agac_mese_1', 'agac_mese_2', 'agac_mese_3', 'agac_cam_1', 'agac_cam_2'];
  const yer = Object.fromEntries(turler.map((t) => [t, []]));
  let n = 0;
  for (let i = 0; i < 4000 && n < 260; i++) {
    const a = r() * Math.PI * 2, d = 11 + Math.pow(r(), 0.8) * 115;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    if (arazi.nehirUzaklik(x, z) < 6.5) continue;
    const s = 0.95 + r() * 0.7;
    if (!yolaUzak(x, z, 9 * s, 6.5)) continue;
    let ok = true;
    for (const t of turler) for (const m of yer[t]) if (Math.hypot(m.x - x, m.z - z) < 4.2) ok = false;
    if (!ok) continue;
    const cam = d > 55 ? r() < 0.55 : r() < 0.15;
    const tur = cam ? turler[3 + (r() < 0.5 ? 0 : 1)] : turler[Math.floor(r() * 3)];
    yer[tur].push({ x, z, s, rot: r() * 6.28 });
    n++;
  }
  // aciklik cevresinde kahraman agaclar (cerceve icin)
  for (const [x, z, s, t] of [[-9, -7, 1.55, 1], [9.5, -5, 1.4, 0], [-12, 3, 1.3, 2], [13, 4.5, 1.45, 1], [3, -13, 1.6, 0], [-4.5, -12.5, 1.35, 3]]) {
    yer[turler[t]].push({ x, z, s, rot: x * 0.3 });
  }
  const tonlar = ['#ffffff', '#ffffff', '#f2ffe0', '#e0f0c8', '#fff0b0', '#d8ffd0', '#ffe08a'];
  for (const t of turler) {
    const mx = yer[t].map((p) => matris(p.x, H(p.x, p.z) - 0.15, p.z, p.s, p.rot));
    const ton = yer[t].map(() => new THREE.Color(t.includes('cam') ? '#ffffff' : tonlar[Math.floor(r() * tonlar.length)]));
    D.sahne.add(ornekle(varlikParcalari(glb, t), mx, { malzeme: agacMalzeme, renkler: (p) => (p.ad.includes('govde') ? null : (i) => ton[i]) }));
  }
  const agacVar = (x, z, pay) => turler.some((t) => yer[t].some((m) => Math.hypot(m.x - x, m.z - z) < pay));

  // ------------------------------------------------------------- calilar, kayalar, kutuk, egrelti, mantar
  const serpistir = (ad, sayi, fn, ol = [0.8, 1.3], golge = true, malz = null) => {
    const mx = [];
    for (let i = 0; i < sayi * 30 && mx.length < sayi; i++) {
      const p = fn();
      if (!p) continue;
      mx.push(matris(p[0], H(p[0], p[1]) - 0.05, p[1], ol[0] + r() * (ol[1] - ol[0]), r() * 6.28));
    }
    D.sahne.add(ornekle(varlikParcalari(glb, ad), mx, { golge, malzeme: malz }));
  };
  const halka = (r0, r1, nehirPay = 4.2) => () => {
    const a = r() * Math.PI * 2, d = r0 + r() * (r1 - r0), x = Math.cos(a) * d, z = Math.sin(a) * d;
    return arazi.nehirUzaklik(x, z) > nehirPay && yolaUzak(x, z, 1.5, 2.2) ? [x, z] : null;
  };
  const calMalz = (p) => { const meyve = p.ad.endsWith('_meyve'); const m = new THREE.MeshStandardMaterial({ vertexColors: !meyve, color: meyve ? 0xc8202e : 0xffffff, roughness: meyve ? 0.3 : 0.85 }); if (!meyve) ruzgarEkle(m, zaman, { guc: 0.04, ust: 1.5 }); return m; };
  serpistir('cali_yesil', 90, halka(8, 60), [0.8, 1.6], true, calMalz);
  serpistir('cali_meyveli', 24, halka(8, 40), [0.9, 1.3], true, calMalz);
  serpistir('kaya_1', 18, halka(10, 70), [0.5, 1.2]);
  serpistir('kaya_2', 40, () => { const x = -60 + r() * 100; const z = NEHIR.z(x) + (r() < 0.5 ? -1 : 1) * (3.2 + r() * 1.5); return [x, z]; }, [0.5, 1.1]);
  serpistir('kutuk', 6, halka(9, 30), [0.9, 1.2]);
  serpistir('egrelti', 160, halka(7, 50), [0.8, 1.6], false, () => ruzgarEkle(new THREE.MeshStandardMaterial({ color: 0x3f8a34, roughness: 0.8, side: THREE.DoubleSide }), zaman, { guc: 0.05, ust: 0.4 }));
  serpistir('mantar_kirmizi', 30, halka(6, 25), [0.8, 1.5]);
  serpistir('mantar_kahve', 40, halka(6, 25), [0.8, 1.6]);

  // ------------------------------------------------------------- cimen
  {
    const geo = cimenGeo();
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, side: THREE.DoubleSide });
    ruzgarEkle(mat, zaman, { guc: 0.12, mod: 'uv' });
    const N = 70000;
    const im = new THREE.InstancedMesh(geo, mat, N);
    const c = new THREE.Color();
    let k = 0;
    const rr = rastgele(9);
    for (let i = 0; i < N * 3 && k < N; i++) {
      // yogunluk: aciklik + ucus yolu cevresi
      let x, z;
      if (rr() < 0.55) { const a = rr() * 6.28, d = Math.sqrt(rr()) * 22; x = Math.cos(a) * d; z = Math.sin(a) * d; }
      else { const p = yolOrnek[Math.floor(rr() * yolOrnek.length)]; x = p.x + (rr() - 0.5) * 24; z = p.z + (rr() - 0.5) * 24; }
      if (arazi.nehirUzaklik(x, z) < NEHIR.genislik * 0.5 + 0.3) continue;
      const ac = Math.hypot(x, z);
      const boy = (0.22 + rr() * 0.35) * (ac < 3 ? 0.55 : 1);
      im.setMatrixAt(k, matris(x, H(x, z) - 0.02, z, 1, rr() * 6.28).multiply(new THREE.Matrix4().makeScale(1 + rr(), boy, 1)));
      c.setHSL(0.24 + rr() * 0.06, 0.55 + rr() * 0.2, 0.28 + rr() * 0.14);
      im.setColorAt(k, c);
      k++;
    }
    im.count = k;
    im.receiveShadow = true;
    im.frustumCulled = false;
    D.sahne.add(im);
  }

  // ------------------------------------------------------------- cicekler (renkli tac yapraklari)
  const cicekRenk = ['#ffffff', '#ffd23f', '#ff7eb6', '#b48cff', '#5fb8ff', '#ff8c42', '#ffffff'];
  for (const [ad, sayi] of [['cicek_papatya', 700], ['cicek_genis', 500], ['cicek_kucuk', 600]]) {
    const mx = [], renkler = [];
    for (let i = 0; i < sayi * 20 && mx.length < sayi; i++) {
      const a = r() * 6.28, d = 3.5 + Math.pow(r(), 1.4) * 24;
      let x = Math.cos(a) * d, z = Math.sin(a) * d;
      if (r() < 0.3) { x = -40 + r() * 60; z = NEHIR.z(x) + (r() < 0.5 ? -1 : 1) * (4.2 + r() * 3); }
      if (arazi.nehirUzaklik(x, z) < 4) continue;
      if (Math.hypot(x, z) < 2.6) continue;
      mx.push(matris(x, H(x, z) - 0.02, z, 1.0 + r() * 0.9, r() * 6.28, [(r() - 0.5) * 0.3, (r() - 0.5) * 0.3]));
      renkler.push(new THREE.Color(cicekRenk[Math.floor(r() * cicekRenk.length)]));
    }
    D.sahne.add(ornekle(varlikParcalari(glb, ad), mx, {
      golge: false,
      malzeme: (p) => ruzgarEkle(new THREE.MeshStandardMaterial({ color: p.ad.includes('tac') ? 0xffffff : p.mat.color, roughness: 0.55, side: THREE.DoubleSide, emissive: p.ad.includes('orta') ? 0x3a2200 : 0 }), zaman, { guc: 0.05, ust: 0.35 }),
      renkler: (p) => (p.ad.includes('tac') ? (i) => renkler[i] : null),
    }));
  }

  // ------------------------------------------------------------- isik huzmeleri + toz
  const huzmeler = [];
  const huzmeGeo = new THREE.CylinderGeometry(1, 1.6, 1, 24, 1, true);
  huzmeGeo.translate(0, -0.5, 0);
  const sunDir = D.gunesYon.clone();
  const huzmeKoy = (x, z, yar, boy, guc, tohum) => {
    const m = isikHuzmesi(zaman);
    m.uniforms.uGuc.value = guc; m.uniforms.uTohum.value = tohum;
    const mesh = new THREE.Mesh(huzmeGeo, m);
    const alt = V(x, H(x, z), z);
    const ust = alt.clone().addScaledVector(sunDir, boy);
    mesh.position.copy(ust);
    mesh.quaternion.setFromUnitVectors(V(0, -1, 0), alt.clone().sub(ust).normalize());
    mesh.scale.set(yar, boy, yar);
    mesh.renderOrder = 5;
    D.sahne.add(mesh);
    huzmeler.push(mesh);
  };
  huzmeKoy(0.6, 0.4, 1.7, 22, 0.3, 0.1);   // aciklik: karakterin uzerine dusen isik
  for (let i = 0; i < 18; i++) {
    const p = yolOrnek[20 + Math.floor(r() * 150)];
    huzmeKoy(p.x + (r() - 0.5) * 18, p.z + (r() - 0.5) * 14 - 5, 0.6 + r() * 1.1, 18 + r() * 8, 0.16 + r() * 0.14, r());
  }
  const toz = tozParcaciklari(zaman, { merkez: V(0, 0.3, 0), yaricap: 12, yukseklik: 6, sayi: 1800 });
  D.sahne.add(toz);

  // ------------------------------------------------------------- hayvanlar
  const kelebekler = [];
  const kTex = [kanatDokusu('#ffb347', '#e8571c', 1), kanatDokusu('#9fe8ff', '#2d6bd6', 2), kanatDokusu('#fff6a8', '#e0b81c', 3)];
  for (let i = 0; i < 14; i++) {
    const h = hayvan(glb, 'kelebek');
    const tex = kTex[i % 3];
    for (const s of ['kanatL', 'kanatR']) {
      h.userData.parca[s].material = new THREE.MeshStandardMaterial({ map: tex, alphaTest: 0.4, side: THREE.DoubleSide, roughness: 0.6 });
    }
    h.scale.setScalar(2.2);
    const a = r() * 6.28, d = 3 + r() * 12;
    h.userData.m = V(Math.cos(a) * d, 0, Math.sin(a) * d);
    if (i > 9) h.userData.m = V(-26 + i * 3, 0, NEHIR.z(-26 + i * 3) - 5);
    h.userData.s = r() * 100;
    D.sahne.add(h); kelebekler.push(h);
  }
  const kuslar = [];
  for (let i = 0; i < 7; i++) {
    const h = hayvan(glb, i % 2 ? 'kus_kizil' : 'kus_mavi');
    h.scale.setScalar(2.4);
    h.userData.s = i;
    D.sahne.add(h); kuslar.push(h);
  }
  const baliklar = [];
  for (let i = 0; i < 8; i++) {
    const h = hayvan(glb, i % 2 ? 'balik_1' : 'balik_2');
    h.scale.setScalar(1.6 + (i % 3) * 0.3);
    h.userData.s = i * 1.7;
    D.sahne.add(h); baliklar.push(h);
  }

  // ------------------------------------------------------------- Mr. Konak
  D.sahne.add(konak.grup);
  const konakYer = V(0, H(0, 0), 0);

  // ------------------------------------------------------------- altyazi bilgisi
  const satirlar = zam.anlatim;

  // ============================================================= kare
  function anlatimAktif(t) {
    for (const a of satirlar) {
      const iz_ = agiz[a.id];
      if (t >= a.bas && t < a.bas + iz_.length / 30) return { a, yerel: t - a.bas };
    }
    return null;
  }

  function hayvanlar(t) {
    kelebekler.forEach((h, i) => {
      const s = h.userData.s, m = h.userData.m;
      const yol = (u) => V(m.x + Math.sin(u * 0.45 + s) * 2.2 + Math.sin(u * 1.3 + s * 2) * 0.5,
        H(m.x, m.z) + 0.7 + 0.5 * Math.sin(u * 0.9 + s) + 0.15 * Math.sin(u * 4.1 + s),
        m.z + Math.cos(u * 0.38 + s) * 2.2 + Math.cos(u * 1.7 + s) * 0.5);
      yolaYerlestir(h, yol, t, 0.05, false);
      kanatCirp(h, 0.25 + 1.05 * (0.5 + 0.5 * Math.sin(t * 17 + s * 3)));
    });
    kuslar.forEach((h, i) => {
      const s = h.userData.s;
      // suru, ucus yolunun onunden saga dogru kesisir
      const yol = (u) => {
        const k = (u - 0.6 - s * 0.12) * 9;
        return V(-52 + k + Math.sin(s * 2.1) * 2.5, 13 + Math.sin(s * 1.3) * 1.6 + Math.sin(u * 2 + s) * 0.5 + (u > 6 ? (u - 6) * 2 : 0), -14 + k * 1.4 + Math.cos(s * 1.7) * 2.5);
      };
      yolaYerlestir(h, yol, t, 0.04, true);
      const fl = Math.sin(t * 14 + s * 2);
      kanatCirp(h, (s % 3 === 0 && Math.sin(t * 0.7 + s) > 0.4 ? 0.1 : 0.85 * fl));
    });
    baliklar.forEach((h) => {
      const s = h.userData.s;
      const yol = (u) => { const x = -38 + s * 3.2 + u * (0.9 + 0.1 * (s % 3)); return V(x, NEHIR.suY - 0.35 - 0.12 * Math.sin(s), NEHIR.z(x) + Math.sin(u * 0.8 + s) * 1.6); };
      yolaYerlestir(h, yol, t, 0.05, false);
      const p = h.userData.parca;
      if (p.kuyruk) p.kuyruk.rotation.y = Math.sin(t * 9 + s) * 0.45;
    });
  }

  // yuruyus: 2.0 - 5.0 sn arasi acikliga girer, sonra kameraya doner
  const yA = V(-3.2, 0, -2.6), yB = V(0, 0, 0);
  function konakYer1(t) {
    const u = smoother(aralik(t, 2.0, 5.0));
    const yerX = lerp(yA.x, yB.x, u), yerZ = lerp(yA.z, yB.z, u);
    const yurumeYaw = Math.atan2(yB.x - yA.x, yB.z - yA.z);
    const yaw = lerp(yurumeYaw, 0, smoother(aralik(t, 4.6, 5.5)));
    konak.grup.position.set(yerX, H(yerX, yerZ), yerZ);
    konak.grup.rotation.y = yaw;
    return { u, yaw };
  }
  function konakSahne1(t) {
    const { u, yaw } = konakYer1(t);
    const yurumeAgirlik = smooth(aralik(t, 1.8, 2.3)) * (1 - smooth(aralik(t, 4.7, 5.2)));
    const faz = (lerp(0, 1, u) * 3.4) * Math.PI * 2 / 1.0;
    const yur = yuruyus(faz, yurumeAgirlik);

    const sas = smooth(aralik(t, 5.0, 5.35)) * (1 - smooth(aralik(t, 6.2, 7.0)));
    const konus = anlatimAktif(t);
    const konusG = smooth(aralik(t, 5.6, 6.3)) * (1 - smooth(aralik(t, 9.4, 10)));
    // "binlerce canli" -- kollar acilir, ormani gosterir (7.2-8.6)
    const genis = smooth(aralik(t, 7.0, 7.5)) * (1 - smooth(aralik(t, 8.5, 9.2)));
    const genisPoz = {
      upperarmL: [-0.65 * genis, 0, 0.75 * genis], upperarmR: [-0.65 * genis, 0, -0.75 * genis],
      forearmL: [-0.75 * genis, -0.5 * genis, 0.15 * genis], forearmR: [-0.75 * genis, 0.5 * genis, -0.15 * genis],
      handL: [-0.3 * genis, -0.9 * genis, 0.2 * genis], handR: [-0.3 * genis, 0.9 * genis, -0.2 * genis],
      fingersL: [0, 0, 0.3 * genis], fingersR: [0, 0, -0.3 * genis],
      chest: [0.05 * genis, 0, 0], head: [-0.05 * genis, 0, 0],
    };
    const poz = topla(DURUS, nefes(t, 1), yur.poz, olcekle(sasirma(1), sas), olcekle(konusmaJesti(t, 1, 3), konusG * (1 - genis) * 0.8), genisPoz);
    // bas kameraya doner
    const kam = D.kamera.position;
    let agizD = { gulumse: 0.35 };
    if (konus) {
      const a = agizIzi(agiz[konus.a.id], konus.yerel);
      agizD = { ac: a.ac * 0.95, o: a.o, genis: a.genis, gulumse: 0.25 };
    }
    agizD.o = Math.max(agizD.o || 0, sas * 0.7);
    agizD.ac = Math.max(agizD.ac || 0, sas * 0.45);
    konak.uygula({
      poz, govde: yur.govde,
      bakis: t > 4.4 ? kam.clone() : V(konak.grup.position.x + Math.sin(yaw) * 5, 1.6, konak.grup.position.z + Math.cos(yaw) * 5),
      kirp: kirpma(t, 1), kapakAcik: sas * 1.0 + genis * 0.4,
      ofset: { browL: [0, 0.012 * sas + 0.006 * genis + 0.004 * konusG * Math.max(0, fbm(t * 2, 4)), 0], browR: [0, 0.012 * sas + 0.006 * genis + 0.004 * konusG * Math.max(0, fbm(t * 2.1, 5)), 0] },
      agiz: agizD,
    });
  }

  function sahne1(t) {
    // hava cekimi -> aciklikta Mr. Konak
    konakYer1(t);
    const u = easeInOut(aralik(t, 0, 5.8));
    const yolU = lerp(0, 1, u);
    const p = ucusYolu.getPointAt(yolU);
    const ileri = ucusYolu.getPointAt(Math.min(1, yolU + 0.06));
    const kafa = V(konak.grup.position.x, 1.62, konak.grup.position.z);
    const bakisK = smoother(aralik(t, 3.4, 5.6));
    const hedef = ileri.clone().lerp(kafa, bakisK);
    // 5.8 sonrasi yavas itme (push-in) ve hafif yay
    const it = smoother(aralik(t, 5.8, 10));
    const son = V(0.4 - 0.35 * it, 1.75 - 0.08 * it, 4.2 - 1.25 * it);
    const konum = t < 5.8 ? p : son;
    if (t >= 5.8) hedef.copy(kafa).add(V(0.12 * it, -0.05, 0));
    const yatma = Math.sin(t * 0.8) * 0.03 * (1 - bakisK) - 0.12 * Math.sin(u * Math.PI) * (1 - bakisK);
    const lens = lerp(24, 40, smooth(aralik(t, 3.5, 6.0)));
    const odak = konum.distanceTo(kafa);
    D.kameraAyarla(konum, hedef, { lens, odak: t > 3.8 ? odak : 30, diyafram: lerp(0.0004, 0.0035, smooth(aralik(t, 4, 6))), bulanik: 0.009, yatma });
    D.golgeAlani(t < 4 ? p.clone().setY(0).lerp(V(0, 0, 0), smooth(aralik(t, 1, 4))) : V(0, 0, 0), t < 4 ? 45 : 14);
    konakSahne1(t);
  }

  function kare(t) {
    zaman.value = t;
    hayvanlar(t);
    if (t < 10) sahne1(t);
    else sahne1(10); // sonraki sahneler onaydan sonra eklenecek
    // acilis: siyahtan acilma
    D.renk.uniforms.uSolma.value = 1 - smooth(aralik(t, 0, 0.9));
    D.ciz(t);
  }

  return { kare, zam, dunya: D, altyazi: (t) => { const a = anlatimAktif(t); return a ? a.a.id : null; } };
}
