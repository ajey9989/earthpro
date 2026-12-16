// WebGL planet backdrop.
// Decorative only: it does not display project data.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { DRACOLoader } from "three/examples/jsm/loaders/DRACOLoader.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { ShaderPass } from "three/examples/jsm/postprocessing/ShaderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { CopyShader } from "three/examples/jsm/shaders/CopyShader.js";
import { GammaCorrectionShader } from "three/examples/jsm/shaders/GammaCorrectionShader.js";

const ASSETS = "https://api.getlayers.ai/storage/v1/object/public/public/assets/ascend-d9857ad1f2";

const CONFIG = {
  rimColor: "#c1faff", rimPower: 2.4, nightLights: 10, terrainDepth: 0.33, terrainShade: 1.3,
  oceanGlint: 0.45, oceanDeep: 0.12, oceanFlow: 3, oceanFlowSpeed: 0.8, oceanFlowScale: 2.1,
  glowColor: "#3a6cff", glowIntensity: 3.35, planetRadius: 1.95, spin: 0.03, initRotation: 2.07,
  tilt: 0.37, autoRotate: 0,
  cloud1Height: 1.005, cloud1Opacity: 0.6, cloud1Spin: 0.06,
  cloud2Height: 1.03, cloud2Opacity: 0.5, cloud2Spin: 0.14,
  cloud3Height: 1.075, cloud3Opacity: 0.5, cloud3Spin: 0.1,
  bgColor: "#040a1e", flameColor: "#3a6cff", flameColor2: "#c1faff", flameAmt: 0.15,
  atmoColor: "#9fc4ff", atmoCount: 320, atmoSize: 22, atmoSpeed: 0.8,
  starColor: "#cfe0ff", starCount: 1400, starSize: 1.6, starFlicker: 1,
  markerColor: "#ffd27a", markerCount: 60, markerSize: 16, markerSpeed: 0.5,
};
const LAYERS = { NONE: 0, TORUS_SCENE: 1, BLOOM_SCENE: 2, ENTIRE_SCENE: 3 };

const STOPS_X = [{ p: 0, v: 0 }, { p: 0.32, v: -3.1 }, { p: 0.64, v: 3.2 }, { p: 1, v: 0 }];
const STOPS_Y = [{ p: 0, v: -4.5 }, { p: 0.32, v: 0.55 }, { p: 0.64, v: 0.45 }, { p: 1, v: 0.15 }];
const STOPS_S = [{ p: 0, v: 2.15 }, { p: 0.32, v: 1.0 }, { p: 0.64, v: 0.92 }, { p: 1, v: 1.12 }];

const Lerp = (a, b, t) => a + (b - a) * t;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const hexToVec3 = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return new THREE.Vector3((n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255);
};
const sample = (stops, p) => {
  if (p <= stops[0].p) return stops[0].v;
  for (let i = 1; i < stops.length; i++) {
    const a = stops[i - 1], b = stops[i];
    if (p <= b.p) {
      const t = (p - a.p) / (b.p - a.p);
      return Lerp(a.v, b.v, t * t * (3 - 2 * t));
    }
  }
  return stops[stops.length - 1].v;
};

const SNOISE = `
vec4 permute(vec4 x){return mod(((x*34.0)+1.0)*x, 289.0);}
vec4 taylorInvSqrt(vec4 r){return 1.79284291400159 - 0.85373472095314 * r;}
float snoise(vec3 v){
  const vec2 C = vec2(1.0/6.0, 1.0/3.0); const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);
  vec3 i = floor(v + dot(v, C.yyy)); vec3 x0 = v - i + dot(i, C.xxx);
  vec3 g = step(x0.yzx, x0.xyz); vec3 l = 1.0 - g;
  vec3 i1 = min(g.xyz, l.zxy); vec3 i2 = max(g.xyz, l.zxy);
  vec3 x1 = x0 - i1 + 1.0 * C.xxx; vec3 x2 = x0 - i2 + 2.0 * C.xxx; vec3 x3 = x0 - 1.0 + 3.0 * C.xxx;
  i = mod(i, 289.0);
  vec4 p = permute(permute(permute(i.z + vec4(0.0, i1.z, i2.z, 1.0)) + i.y + vec4(0.0, i1.y, i2.y, 1.0)) + i.x + vec4(0.0, i1.x, i2.x, 1.0));
  float n_ = 1.0/7.0; vec3 ns = n_ * D.wyz - D.xzx;
  vec4 j = p - 49.0 * floor(p * ns.z *ns.z);
  vec4 x_ = floor(j * ns.z); vec4 y_ = floor(j - 7.0 * x_);
  vec4 x = x_ *ns.x + ns.yyyy; vec4 y = y_ *ns.x + ns.yyyy; vec4 h = 1.0 - abs(x) - abs(y);
  vec4 b0 = vec4(x.xy, y.xy); vec4 b1 = vec4(x.zw, y.zw);
  vec4 s0 = floor(b0)*2.0 + 1.0; vec4 s1 = floor(b1)*2.0 + 1.0; vec4 sh = -step(h, vec4(0.0));
  vec4 a0 = b0.xzyw + s0.xzyw*sh.xxyy; vec4 a1 = b1.xzyw + s1.xzyw*sh.zzww;
  vec3 p0 = vec3(a0.xy,h.x); vec3 p1 = vec3(a0.zw,h.y); vec3 p2 = vec3(a1.xy,h.z); vec3 p3 = vec3(a1.zw,h.w);
  vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2, p2), dot(p3,p3)));
  p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;
  vec4 m = max(0.5 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0); m = m * m;
  return 42.0 * dot(m*m, vec4(dot(p0,x0), dot(p1,x1), dot(p2,x2), dot(p3,x3)));
}`;

const PLANET_FRAGMENT = `
#include <dithering_fragment>
vec3 normalizedNormal = normalize(vNormal);
vec3 viewDir = normalize(vViewPosition);
float rim = 1.0 - max(dot(viewDir, normalizedNormal), 0.0);
rim = pow(rim, rimPower); rim = pow(rim, 1.5); rim *= 0.7;
vec3 currentColor = gl_FragColor.rgb;
float blueDom = currentColor.b - max(currentColor.r, currentColor.g);
float waterMask = clamp(smoothstep(-0.005, 0.03, blueDom), 0.0, 1.0);
float shimmer = snoise(vec3(vCustomUv.x * noiseScale + time * speedX, vCustomUv.y * noiseScale - time * speedY, time * speedZ));
gl_FragColor.rgb += waterMask * shimmer * 0.025;
float fT = time * oceanFlowSpeed * 4.0;
float fS = 4.0 * oceanFlowScale;
float warp = snoise(vec3(vCustomUv.x * fS - fT * 0.5, vCustomUv.y * fS + fT * 0.4, fT * 0.5));
float flow = snoise(vec3(vCustomUv.x * fS * 2.0 + fT * 0.6 + warp, vCustomUv.y * fS * 2.0 - fT * 0.5, fT * 0.7));
flow = warp * 0.6 + flow * 0.4;
gl_FragColor.rgb += waterMask * flow * 0.12 * oceanFlow;
gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(0.01, 0.06, 0.16), waterMask * oceanDeep);
vec3 finalColor = mix(gl_FragColor.rgb, rimColor, rim);
gl_FragColor = vec4(finalColor, 1.0);
vec3 surfPos = -vViewPosition;
float terrH = dot(texture2D(map, vCustomUv).rgb, vec3(0.299, 0.587, 0.114));
vec3 sigX = dFdx(surfPos), sigY = dFdy(surfPos);
vec3 vR1 = cross(sigY, normalizedNormal), vR2 = cross(normalizedNormal, sigX);
float fDet = dot(sigX, vR1);
vec3 vGrad = sign(fDet) * (dFdx(terrH) * vR1 + dFdy(terrH) * vR2);
vec3 bumpedNormal = normalize(abs(fDet) * normalizedNormal - terrainDepth * vGrad);
vec3 shadeNormal = mix(bumpedNormal, normalizedNormal, waterMask);
vec3 cityLights = texture2D(nightBlendTexture, vCustomUv).rgb * gl_FragColor.rgb * nightLights;
vec3 viewSunDir = normalize(vec3(-0.9, 0.18, 0.4));
float ndl = dot(normalizedNormal, viewSunDir);
float dayAmt = smoothstep(-0.05, 0.35, ndl);
float relief = dot(shadeNormal, viewSunDir) - ndl;
gl_FragColor.rgb *= clamp(1.0 + relief * terrainShade * dayAmt, 0.55, 1.6);
float nightFactor  = smoothstep(0.18, -0.30, ndl);
float lightsFactor = smoothstep(0.30, -0.35, ndl);
gl_FragColor.rgb = mix(gl_FragColor.rgb, gl_FragColor.rgb * 0.08, nightFactor);
gl_FragColor.rgb += cityLights * lightsFactor;
vec3 halfDir = normalize(viewSunDir + viewDir);
float ripple = snoise(vec3(vCustomUv * 240.0, time * 4.0));
float ndh = max(dot(normalizedNormal, halfDir) + ripple * 0.02, 0.0);
float glint = pow(ndh, 140.0);
gl_FragColor.rgb += glint * waterMask * dayAmt * oceanGlint * vec3(1.0, 0.97, 0.88);
`;

const CLOUD_FRAGMENT = `
#include <dithering_fragment>
gl_FragColor.rgb = vec3(1.0);
float cloudNoise = snoise(vec3(vCloudUv.x * noiseScale + uTime * uSpeedX + uPhase, vCloudUv.y * noiseScale - uTime * uSpeedY + uPhase, uTime * uSpeedZ + uPhase));
float cloudNdv = max(dot(normalize(vNormal), normalize(vViewPosition)), 0.0);
float cloudEdge = pow(1.0 - cloudNdv, 3.0);
float cloudMod = mix(cloudNoise, 1.0, cloudEdge);
float cloudNdl = dot(normalize(vNormal), normalize(vec3(-0.9, 0.18, 0.4)));
float cloudDay = 1.0 - smoothstep(0.30, -0.30, cloudNdl) * 0.9;
gl_FragColor.a *= cloudMod * uOpacity * cloudDay;
`;

/** Mount the scene on a canvas. Returns a dispose function. */
export function mountPlanet(canvas) {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  } catch {
    return () => {}; // no WebGL: the page stays readable on its CSS background
  }
  let disposed = false;
  let frame = 0;
  let w = window.innerWidth, h = window.innerHeight;
  renderer.setPixelRatio(window.devicePixelRatio);
  renderer.setSize(w, h);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.VSMShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);
  const camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 200);
  camera.position.set(0, 0, 8);
  [LAYERS.TORUS_SCENE, LAYERS.BLOOM_SCENE, LAYERS.ENTIRE_SCENE].forEach((l) => camera.layers.enable(l));
  scene.add(camera);

  const ambient = new THREE.AmbientLight(0xffffff, 1.8 * Math.PI);
  const sun = new THREE.DirectionalLight(0xffffff, 0.8 * Math.PI);
  sun.position.set(0, 10, 2);
  ambient.layers.set(LAYERS.ENTIRE_SCENE);
  sun.layers.set(LAYERS.ENTIRE_SCENE);
  scene.add(ambient, sun);
  const entire = (o) => { o.layers.set(LAYERS.ENTIRE_SCENE); return o; };

  const FinalPass = {
    uniforms: {
      iTime: { value: 0 }, tDiffuse: { value: null }, torusTexture: { value: null },
      bloomTexture: { value: null }, haloTexture: { value: null },
      uBg: { value: hexToVec3(CONFIG.bgColor) }, uFlameA: { value: hexToVec3(CONFIG.flameColor) },
      uFlameB: { value: hexToVec3(CONFIG.flameColor2) }, uFlameAmt: { value: CONFIG.flameAmt },
    },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position, 1.0); }`,
    fragmentShader: `
      uniform float iTime; uniform sampler2D tDiffuse; uniform sampler2D bloomTexture; uniform sampler2D torusTexture; uniform sampler2D haloTexture;
      uniform vec3 uBg; uniform vec3 uFlameA; uniform vec3 uFlameB; uniform float uFlameAmt;
      varying vec2 vUv;
      vec3 warp3d(vec3 pos, float t){ float curv=.8,a=1.9,b=0.7; pos*=2.;
        pos.x+=curv*sin(t+a*pos.y)+t*b; pos.y+=curv*cos(t+a*pos.x);
        pos.y+=curv*sin(t+a*pos.z)+t*b; pos.z+=curv*cos(t+a*pos.y);
        pos.z+=curv*sin(t+a*pos.x)+t*b; pos.x+=curv*cos(t+a*pos.z);
        return 0.5+0.5*cos(pos.xyz+vec3(1,2,4)); }
      void main(){
        vec2 uv = 2.*vUv - 1.;
        vec3 w = pow(warp3d(vec3(uv.x, sin(uv.y), uv.y), iTime*1.5), vec3(1.5));
        vec3 flame = 1.5*uFlameA*w.x; flame*=w.y; flame += uFlameB*w.z;
        flame *= smoothstep(0.25, 1., abs(uv.y));
        float md = smoothstep(-0.7, 1., -uv.y*uv.x); flame *= md*md;
        vec3 bg = uBg * (1.0 - 0.4 * length(uv));
        vec3 halo = texture2D(haloTexture, vUv).xyz;
        gl_FragColor = vec4(bg + flame*uFlameAmt + texture2D(bloomTexture, vUv).xyz + texture2D(torusTexture, vUv).xyz + texture2D(tDiffuse, vUv).xyz + halo, 1.);
      }`,
  };

  const size = () => new THREE.Vector2(w, h);
  const dpr = window.devicePixelRatio;
  const makeComposer = () => {
    const composer = new EffectComposer(renderer,
      new THREE.WebGLRenderTarget(w * dpr, h * dpr, { type: THREE.UnsignedByteType }));
    composer.setPixelRatio(dpr);
    composer.setSize(w, h);
    return composer;
  };
  const torusComposer = makeComposer();
  torusComposer.renderToScreen = false;
  torusComposer.addPass(new RenderPass(scene, camera));
  torusComposer.addPass(new ShaderPass(GammaCorrectionShader));
  torusComposer.addPass(new UnrealBloomPass(size(), 0.22, 0.2, 0));
  torusComposer.addPass(new ShaderPass(CopyShader));
  const bloomComposer = makeComposer();
  bloomComposer.renderToScreen = false;
  bloomComposer.addPass(new RenderPass(scene, camera));
  bloomComposer.addPass(new UnrealBloomPass(size(), 0.5, 0.6, 0));
  bloomComposer.addPass(new ShaderPass(GammaCorrectionShader));
  const finalComposer = makeComposer();
  finalComposer.addPass(new RenderPass(scene, camera));
  const finalPass = new ShaderPass(FinalPass);
  finalPass.uniforms.bloomTexture.value = bloomComposer.renderTarget1.texture;
  finalPass.uniforms.torusTexture.value = torusComposer.renderTarget1.texture;
  finalComposer.addPass(finalPass);

  const controls = new OrbitControls(camera, renderer.domElement);
  Object.assign(controls, {
    enableDamping: true, dampingFactor: 0.06, enablePan: false, enabled: false,
    autoRotate: true, autoRotateSpeed: CONFIG.autoRotate, minDistance: 3.5, maxDistance: 16,
  });
  controls.target.set(0, 0, 0);
  renderer.domElement.style.touchAction = "auto";

  const planetTime = { value: 0 }, cloudTime = { value: 0 }, starTime = { value: 0 }, markerTime = { value: 0 };
  const res = { value: new THREE.Vector2(w * window.devicePixelRatio, h * window.devicePixelRatio) };

  const worldGroup = new THREE.Group();
  const planetGroup = new THREE.Group();
  const cloudGroup = new THREE.Group();
  planetGroup.rotation.z = CONFIG.tilt;
  cloudGroup.rotation.z = CONFIG.tilt;
  cloudGroup.visible = false;
  worldGroup.position.set(STOPS_X[0].v, STOPS_Y[0].v, 0);
  worldGroup.scale.setScalar(STOPS_S[0].v);
  worldGroup.add(planetGroup, cloudGroup);
  scene.add(worldGroup);

  const glowMesh = entire(new THREE.Mesh(
    new THREE.PlaneGeometry(2, 2),
    new THREE.ShaderMaterial({
      transparent: true, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uGlow: { value: hexToVec3(CONFIG.glowColor) }, uIntensity: { value: CONFIG.glowIntensity } },
      vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
      fragmentShader: `uniform vec3 uGlow; uniform float uIntensity; varying vec2 vUv;
        void main(){
          float d = length(vUv - 0.5) * 2.0;
          float a = pow(clamp(1.0 - d, 0.0, 1.0), 2.2);
          gl_FragColor = vec4(uGlow * a * uIntensity, a);
        }`,
    }),
  ));
  glowMesh.scale.setScalar(CONFIG.planetRadius * 2.3);
  worldGroup.add(glowMesh);

  const textureLoader = new THREE.TextureLoader();
  const cloudTex = textureLoader.load(`${ASSETS}/planet-clouds.png`);
  cloudTex.wrapS = cloudTex.wrapT = THREE.RepeatWrapping;
  cloudTex.repeat.set(5, 5);
  const clouds = [
    { h: "cloud1Height", o: "cloud1Opacity", s: "cloud1Spin", ry: 0.0, phase: 0.0 },
    { h: "cloud2Height", o: "cloud2Opacity", s: "cloud2Spin", ry: 2.2, phase: 13.0 },
    { h: "cloud3Height", o: "cloud3Opacity", s: "cloud3Spin", ry: 4.3, phase: 27.0 },
  ].map((layer) => {
    const material = new THREE.MeshStandardMaterial({ map: cloudTex, transparent: true, depthWrite: false });
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, {
        uTime: cloudTime, noiseScale: { value: 20 }, uSpeedX: { value: 1 }, uSpeedY: { value: 2 },
        uSpeedZ: { value: 2 }, uOpacity: { value: CONFIG[layer.o] }, uPhase: { value: layer.phase },
      });
      shader.vertexShader = "varying vec2 vCloudUv;\n" +
        shader.vertexShader.replace("void main() {", "void main() {\n vCloudUv = uv;");
      shader.fragmentShader =
        "uniform float uTime; uniform float noiseScale; uniform float uSpeedX; uniform float uSpeedY; uniform float uSpeedZ; uniform float uOpacity; uniform float uPhase; varying vec2 vCloudUv;\n" +
        SNOISE + "\n" + shader.fragmentShader.replace("#include <dithering_fragment>", CLOUD_FRAGMENT);
    };
    const mesh = entire(new THREE.Mesh(new THREE.SphereGeometry(CONFIG.planetRadius * CONFIG[layer.h], 64, 64), material));
    mesh.rotation.y = layer.ry;
    mesh.renderOrder = 2;
    mesh.userData.spinKey = layer.s;
    cloudGroup.add(mesh);
    return mesh;
  });

  // Ambient motes
  const atmoGeo = new THREE.BufferGeometry();
  const n = CONFIG.atmoCount;
  const pos = new Float32Array(n * 3), sizes = new Float32Array(n), seeds = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    for (let k = 0; k < 3; k++) pos[i * 3 + k] = Math.random() * 2 - 1;
    sizes[i] = CONFIG.atmoSize * (0.4 + Math.random());
    seeds[i] = Math.random() * 6.283;
  }
  atmoGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  atmoGeo.setAttribute("size", new THREE.BufferAttribute(sizes, 1));
  atmoGeo.setAttribute("seed", new THREE.BufferAttribute(seeds, 1));
  const atmoUniforms = { uTime: { value: 0 }, uRes: res, uColor: { value: hexToVec3(CONFIG.atmoColor) } };
  const atmo = entire(new THREE.Points(atmoGeo, new THREE.ShaderMaterial({
    uniforms: atmoUniforms, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float size; attribute float seed; uniform float uTime; uniform vec2 uRes;
      varying float vA;
      vec3 warp(vec3 p, float t){ float c=0.9,a=1.9,b=0.02,s=0.05; p*=2.;
        p.x+=c*sin(s*t+a*p.y)+t*b; p.y+=c*cos(s*t+a*p.x); p.y+=c*sin(s*t+a*p.z)+t*b;
        p.z+=c*cos(s*t+a*p.y); p.z+=c*sin(s*t+a*p.x)+t*b; p.x+=c*cos(s*t+a*p.z);
        return cos(p+vec3(1,2,4)); }
      void main(){
        vec3 v = position*4.0 + warp(position, uTime)*1.2;
        vec4 mv = modelViewMatrix * vec4(v, 1.0);
        float r = length(v); float farF = 1.0 - smoothstep(5.0, 6.5, r); float nearF = smoothstep(0.0, 0.5, -mv.z);
        vA = farF * nearF;
        gl_PointSize = size * uRes.y / 900.0 / -mv.z; gl_PointSize = max(gl_PointSize, 1.0);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `uniform vec3 uColor; varying float vA;
      void main(){ vec2 p = gl_PointCoord - 0.5; float l = length(p); if (l > 0.5) discard;
        float tex = smoothstep(0.5, 0.0, l); gl_FragColor = vec4(uColor * tex, tex * vA * 0.55); }`,
  })));
  atmo.frustumCulled = false;
  atmo.onBeforeRender = () => {
    const t = performance.now() / 1000;
    atmoUniforms.uTime.value = t * CONFIG.atmoSpeed * 8;
    atmo.position.copy(camera.position);
    finalPass.uniforms.iTime.value = t;
  };
  scene.add(atmo);

  // Starfield
  const starGeo = new THREE.BufferGeometry();
  const count = CONFIG.starCount;
  const sp = new Float32Array(count * 3), ss = new Float32Array(count), sb = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    const u = Math.random() * 2 - 1, th = Math.random() * Math.PI * 2, r = Math.sqrt(1 - u * u);
    sp.set([90 * r * Math.cos(th), 90 * u, 90 * r * Math.sin(th)], i * 3);
    ss[i] = Math.random() * 6.283;
    sb[i] = 0.35 + Math.random() * 0.65;
  }
  starGeo.setAttribute("position", new THREE.BufferAttribute(sp, 3));
  starGeo.setAttribute("seed", new THREE.BufferAttribute(ss, 1));
  starGeo.setAttribute("bright", new THREE.BufferAttribute(sb, 1));
  const stars = entire(new THREE.Points(starGeo, new THREE.ShaderMaterial({
    uniforms: {
      uTime: starTime, uSize: { value: CONFIG.starSize }, uFlicker: { value: CONFIG.starFlicker },
      uColor: { value: hexToVec3(CONFIG.starColor) }, uRes: res,
    },
    transparent: true, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float seed; attribute float bright;
      uniform float uTime; uniform float uSize; uniform float uFlicker; uniform vec2 uRes;
      varying float vTw;
      void main(){
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        float tw = 0.6 + 0.4 * sin(uTime * uFlicker + seed);
        vTw = bright * tw;
        gl_PointSize = max(uSize * uRes.y / 900.0 * (90.0 / max(-mv.z, 1.0)), 1.0);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `uniform vec3 uColor; varying float vTw;
      void main(){
        vec2 p = gl_PointCoord - 0.5; float l = length(p); if (l > 0.5) discard;
        float core = smoothstep(0.5, 0.0, l);
        gl_FragColor = vec4(uColor, core * vTw);
      }`,
  })));
  stars.frustumCulled = false;
  scene.add(stars);

  // Decorative land markers (random land points, not observations)
  function addMarkers(mesh) {
    const image = mesh.material.map?.image;
    if (!image) return;
    const c = document.createElement("canvas");
    c.width = image.width;
    c.height = image.height;
    const ctx = c.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(image, 0, 0);
    const pixels = ctx.getImageData(0, 0, c.width, c.height).data;
    const { position, uv } = mesh.geometry.attributes;
    const index = mesh.geometry.index;
    const tris = (index ? index.count : position.count) / 3;
    const vertex = (t, k) => (index ? index.getX(t * 3 + k) : t * 3 + k);
    const a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3();
    const cumulative = new Float32Array(tris);
    let total = 0;
    for (let t = 0; t < tris; t++) {
      a.fromBufferAttribute(position, vertex(t, 0));
      b.fromBufferAttribute(position, vertex(t, 1));
      d.fromBufferAttribute(position, vertex(t, 2));
      total += b.sub(a).cross(d.sub(a)).length() / 2;
      cumulative[t] = total;
    }
    const points = [], pointSeeds = [];
    for (let attempt = 0; attempt < 4000 && pointSeeds.length < CONFIG.markerCount; attempt++) {
      const r = Math.random() * total;
      let lo = 0, hi = tris - 1;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (cumulative[mid] < r) lo = mid + 1;
        else hi = mid;
      }
      const s = Math.sqrt(Math.random()), q = Math.random();
      const wts = [1 - s, s * (1 - q), s * q];
      let u = 0, v = 0;
      const p = new THREE.Vector3();
      wts.forEach((wt, k) => {
        const i = vertex(lo, k);
        u += uv.getX(i) * wt;
        v += uv.getY(i) * wt;
        p.addScaledVector(a.fromBufferAttribute(position, i), wt);
      });
      const px = clamp(Math.floor((((u % 1) + 1) % 1) * c.width), 0, c.width - 1);
      const py = clamp(Math.floor((((v % 1) + 1) % 1) * c.height), 0, c.height - 1);
      const o = (py * c.width + px) * 4;
      const cr = pixels[o], cg = pixels[o + 1], cb = pixels[o + 2];
      if (cb > cr + 6 && cb > cg + 6) continue;
      p.multiplyScalar(1.012);
      points.push(p.x, p.y, p.z);
      pointSeeds.push(Math.random());
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
    geo.setAttribute("seed", new THREE.Float32BufferAttribute(pointSeeds, 1));
    const markers = entire(new THREE.Points(geo, new THREE.ShaderMaterial({
      uniforms: {
        uTime: markerTime, uColor: { value: hexToVec3(CONFIG.markerColor) },
        uSize: { value: CONFIG.markerSize }, uSpeed: { value: CONFIG.markerSpeed }, uRes: res,
      },
      transparent: true, depthTest: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `attribute float seed; uniform float uSize; uniform vec2 uRes;
        varying float vSeed; varying float vFade;
        void main(){
          vSeed = seed;
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          vec3 vn = normalize(normalMatrix * normalize(position));
          vec3 vd = normalize(-mv.xyz);
          vFade = smoothstep(0.15, 0.5, dot(vn, vd));
          gl_PointSize = max(uSize * uRes.y / 900.0 * (7.0 / max(-mv.z, 1.0)), 2.0);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `uniform vec3 uColor; uniform float uTime; uniform float uSpeed;
        varying float vSeed; varying float vFade;
        void main(){
          if (vFade <= 0.001) discard;
          vec2 p = gl_PointCoord - 0.5;
          float d = length(p) * 2.0;
          if (d > 1.0) discard;
          float core = smoothstep(0.30, 0.0, d) * 1.2;
          float ph = fract(uTime * uSpeed + vSeed);
          float ring = smoothstep(0.07, 0.0, abs(d - ph)) * (1.0 - ph);
          gl_FragColor = vec4(uColor, clamp(core + ring, 0.0, 1.0) * vFade);
        }`,
    })));
    mesh.add(markers);
  }

  let entryStart = null;
  const draco = new DRACOLoader().setDecoderPath("https://www.gstatic.com/draco/versioned/decoders/1.5.5/");
  const gltf = new GLTFLoader().setDRACOLoader(draco);
  const firstMesh = (root) => {
    let found = null;
    root.traverse((o) => { if (!found && o.isMesh) found = o; });
    return found;
  };

  (async () => {
    const lights = await gltf.loadAsync(`${ASSETS}/planet-lights.glb`);
    const nightTex = firstMesh(lights.scene).material.map;
    const planet = firstMesh((await gltf.loadAsync(`${ASSETS}/planet.glb`)).scene);
    if (disposed) return;
    planet.geometry.computeBoundingSphere();
    planet.position.set(0, 0, 0);
    planet.scale.setScalar(CONFIG.planetRadius / planet.geometry.boundingSphere.radius);
    const material = planet.material.clone();
    Object.assign(material, { metalness: 0, roughness: 1, envMapIntensity: 0 });
    material.onBeforeCompile = (shader) => {
      const floats = {
        noiseScale: 30, speedX: 1.5, speedY: 2.0, speedZ: 2.5, rimPower: CONFIG.rimPower,
        nightLights: CONFIG.nightLights, terrainDepth: CONFIG.terrainDepth,
        terrainShade: CONFIG.terrainShade, oceanGlint: CONFIG.oceanGlint, oceanDeep: CONFIG.oceanDeep,
        oceanFlow: CONFIG.oceanFlow, oceanFlowSpeed: CONFIG.oceanFlowSpeed,
        oceanFlowScale: CONFIG.oceanFlowScale,
      };
      for (const [key, value] of Object.entries(floats)) shader.uniforms[key] = { value };
      shader.uniforms.time = planetTime;
      shader.uniforms.rimColor = { value: hexToVec3(CONFIG.rimColor) };
      shader.uniforms.nightBlendTexture = { value: nightTex };
      shader.vertexShader = "varying vec2 vCustomUv;\n" +
        shader.vertexShader.replace("void main() {", "void main() {\n vCustomUv = uv;");
      shader.fragmentShader =
        "uniform float time; uniform vec3 rimColor; uniform sampler2D nightBlendTexture; varying vec2 vCustomUv;\n" +
        Object.keys(floats).map((k) => `uniform float ${k};`).join(" ") + "\n" +
        SNOISE + "\n" + shader.fragmentShader.replace("#include <dithering_fragment>", PLANET_FRAGMENT);
    };
    planet.material = material;
    entire(planet);
    planetGroup.add(planet);
    addMarkers(planet);
    cloudGroup.visible = true;
    entryStart = performance.now();
  })().catch((error) => console.warn("Planet assets unavailable:", error));

  let last = performance.now();
  let curP = 0, curX = STOPS_X[0].v, curY = STOPS_Y[0].v, curS = STOPS_S[0].v, spinPhase = 0;
  const ENTRY_DUR = 1.9, ENTRY_START_Y = -6.5;

  function loop(now) {
    frame = requestAnimationFrame(loop);
    const dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    const max = document.documentElement.scrollHeight - window.innerHeight;
    const pTarget = max > 0 ? clamp(window.scrollY / max, 0, 1) : 0;
    curP += (pTarget - curP) * Math.min(1, dt * 4.5);
    const sideScale = clamp(window.innerWidth / 1200, 0.5, 1);
    const k = Math.min(1, dt * 3.2);
    curX += (sample(STOPS_X, curP) * sideScale - curX) * k;
    curY += (sample(STOPS_Y, curP) - curY) * k;
    curS += (sample(STOPS_S, curP) - curS) * k;
    let entryY = 0;
    if (!reduced) {
      const t = entryStart === null ? 0 : clamp((now - entryStart) / 1000 / ENTRY_DUR, 0, 1);
      entryY = ENTRY_START_Y * Math.pow(1 - t, 3);
      spinPhase += dt * CONFIG.spin;
      planetTime.value += dt / 12;
      cloudTime.value += dt / 20;
      starTime.value += dt;
      markerTime.value += dt;
      clouds.forEach((mesh) => { mesh.rotation.y += dt * CONFIG[mesh.userData.spinKey]; });
    }
    worldGroup.position.set(curX, curY + entryY, 0);
    worldGroup.scale.setScalar(curS);
    planetGroup.rotation.y = CONFIG.initRotation + spinPhase + curP * Math.PI * 1.6;
    glowMesh.quaternion.copy(camera.quaternion);
    controls.update();
    camera.layers.set(LAYERS.TORUS_SCENE);
    torusComposer.render();
    camera.layers.set(LAYERS.BLOOM_SCENE);
    bloomComposer.render();
    camera.layers.set(LAYERS.ENTIRE_SCENE);
    finalComposer.render();
  }
  frame = requestAnimationFrame(loop);

  function resize() {
    w = window.innerWidth;
    h = window.innerHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    for (const composer of [torusComposer, bloomComposer, finalComposer]) {
      composer.setPixelRatio(window.devicePixelRatio);
      composer.setSize(w, h);
    }
    res.value.set(w * window.devicePixelRatio, h * window.devicePixelRatio);
  }
  window.addEventListener("resize", resize);

  return () => {
    disposed = true;
    cancelAnimationFrame(frame);
    window.removeEventListener("resize", resize);
    controls.dispose();
    draco.dispose();
    scene.traverse((o) => {
      o.geometry?.dispose();
      o.material?.dispose?.();
    });
    renderer.dispose();
  };
}
