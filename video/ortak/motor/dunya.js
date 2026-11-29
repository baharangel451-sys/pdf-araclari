// Isleyici, gokyuzu, isiklar ve son islem (alan derinligi, bloom, renk duzenleme, vinyet, film greni).
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const RENK_DUZENLE = {
  uniforms: {
    tDiffuse: { value: null }, uZaman: { value: 0 }, uVinyet: { value: 0.32 }, uDoygunluk: { value: 1.08 },
    uSicaklik: { value: 0.04 }, uGren: { value: 0.025 }, uSolma: { value: 0 }, uSolmaRenk: { value: new THREE.Color(0, 0, 0) },
    uSoluk: { value: 0 }, uOran: { value: 16 / 9 },
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float uZaman, uVinyet, uDoygunluk, uSicaklik, uGren, uSolma, uSoluk, uOran;
    uniform vec3 uSolmaRenk; varying vec2 vUv;
    float rnd(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uZaman*7.13) * 43758.5453); }
    void main(){
      vec3 c = texture2D(tDiffuse, vUv).rgb;
      float l = dot(c, vec3(0.299,0.587,0.114));
      c = mix(vec3(l), c, uDoygunluk * (1.0 - uSoluk*0.75));
      c += vec3(uSicaklik, uSicaklik*0.35, -uSicaklik*0.6) * (1.0 - l);   // sicak golgeler
      c = mix(c, c * vec3(0.92, 0.95, 1.02), uSoluk);                    // soluk/kasvetli ton
      vec2 d = (vUv - 0.5) * vec2(uOran, 1.0) / uOran * 1.7;
      c *= 1.0 - uVinyet * smoothstep(0.35, 1.25, length(d));
      c += (rnd(vUv * 1000.0) - 0.5) * uGren;
      c = mix(c, uSolmaRenk, uSolma);
      gl_FragColor = vec4(c, 1.0);
    }`,
};

export class Dunya {
  constructor(canvas, { genislik = 1920, yukseklik = 1080, pikselOrani = 1 } = {}) {
    this.g = genislik; this.y = yukseklik;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setPixelRatio(pikselOrani);
    r.setSize(genislik, yukseklik, false);
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.0;
    r.outputColorSpace = THREE.SRGBColorSpace;

    this.sahne = new THREE.Scene();
    this.kamera = new THREE.PerspectiveCamera(38, genislik / yukseklik, 0.05, 600);

    // gokyuzu
    this.gok = new Sky();
    this.gok.scale.setScalar(5000);
    const u = this.gok.material.uniforms;
    u.turbidity.value = 4.5; u.rayleigh.value = 1.4; u.mieCoefficient.value = 0.006; u.mieDirectionalG.value = 0.86;
    this.sahne.add(this.gok);
    this.gunesYon = new THREE.Vector3();

    // isiklar
    this.gunes = new THREE.DirectionalLight(0xffeccc, 4.2);
    this.gunes.castShadow = true;
    this.gunes.shadow.mapSize.set(2048, 2048);
    this.gunes.shadow.bias = -0.0004;
    this.gunes.shadow.normalBias = 0.03;
    this.gunes.shadow.radius = 3;
    this.sahne.add(this.gunes, this.gunes.target);
    this.gok_isik = new THREE.HemisphereLight(0xcfe6ff, 0x4a5a2a, 0.45);
    this.sahne.add(this.gok_isik);
    this.dolgu = new THREE.DirectionalLight(0xbfd8ff, 0.35); // karakter icin yumusak dolgu/kenar isigi
    this.sahne.add(this.dolgu, this.dolgu.target);

    this.sahne.fog = new THREE.FogExp2(0xa9c6d6, 0.0042);
    this.gunesAyarla(32, 215);

    // son islem
    const rt = new THREE.WebGLRenderTarget(genislik, yukseklik, { type: THREE.HalfFloatType, samples: 4 });
    const c = this.composer = new EffectComposer(r, rt);
    c.setPixelRatio(pikselOrani);
    c.setSize(genislik, yukseklik);
    c.addPass(new RenderPass(this.sahne, this.kamera));
    this.dof = new BokehPass(this.sahne, this.kamera, { focus: 8, aperture: 0.0025, maxblur: 0.008 });
    c.addPass(this.dof);
    this.bloom = new UnrealBloomPass(new THREE.Vector2(genislik / 2, yukseklik / 2), 0.32, 0.55, 0.92);
    c.addPass(this.bloom);
    c.addPass(new OutputPass());
    this.renk = new ShaderPass(RENK_DUZENLE);
    this.renk.uniforms.uOran.value = genislik / yukseklik;
    c.addPass(this.renk);
  }

  gunesAyarla(yukseklikDer, azimutDer) {
    const phi = THREE.MathUtils.degToRad(90 - yukseklikDer), th = THREE.MathUtils.degToRad(azimutDer);
    this.gunesYon.setFromSphericalCoords(1, phi, th);
    this.gok.material.uniforms.sunPosition.value.copy(this.gunesYon);
    this.ortamGuncel = false;
  }

  // ortam isigi (IBL) gokyuzunden uretilir
  ortamUret() {
    const pm = new THREE.PMREMGenerator(this.renderer);
    const s = new THREE.Scene();
    const gk = new Sky(); gk.scale.setScalar(1000);
    Object.entries(this.gok.material.uniforms).forEach(([k, v]) => { gk.material.uniforms[k].value = v.value.clone ? v.value.clone() : v.value; });
    s.add(gk);
    if (this.sahne.environment) this.sahne.environment.dispose();
    this.sahne.environment = pm.fromScene(s, 0.02).texture;
    this.sahne.environmentIntensity = 0.55;
    pm.dispose();
    this.ortamGuncel = true;
  }

  // golge kamerasini aksiyonun etrafina oturt
  golgeAlani(merkez, boyut = 30) {
    const g = this.gunes;
    g.target.position.copy(merkez);
    g.position.copy(merkez).addScaledVector(this.gunesYon, 80);
    const sc = g.shadow.camera;
    sc.left = -boyut; sc.right = boyut; sc.top = boyut; sc.bottom = -boyut; sc.near = 1; sc.far = 200;
    sc.updateProjectionMatrix();
    this.dolgu.position.copy(merkez).add(new THREE.Vector3(-this.gunesYon.x * 40, 20, -this.gunesYon.z * 40));
    this.dolgu.target.position.copy(merkez);
  }

  // kamera: konum, hedef, odak uzakligi (mm), alan derinligi
  kameraAyarla(konum, hedef, { lens = 35, odak = null, diyafram = 0.0025, bulanik = 0.008, yatma = 0 } = {}) {
    const k = this.kamera;
    k.position.copy(konum);
    k.up.set(Math.sin(yatma), Math.cos(yatma), 0);
    k.lookAt(hedef);
    k.setFocalLength(lens);
    k.updateProjectionMatrix();
    const u = this.dof.uniforms;
    u.focus.value = odak ?? konum.distanceTo(hedef);
    u.aperture.value = diyafram;
    u.maxblur.value = bulanik;
  }

  ciz(t) {
    if (!this.ortamGuncel) this.ortamUret();
    this.renk.uniforms.uZaman.value = t;
    this.composer.render();
  }
}
