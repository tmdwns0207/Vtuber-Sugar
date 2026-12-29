// =====================================================================
//  각설탕 3D 엔진 — 조작 패널(gaksultang-vtuber/index.html)이 계산한 값(R)을 받아 VRM 모델을 움직임
//  패널·얼굴 추적·표정·마스코트·원격 조종은 2D와 같은 코드를 쓰고, 여기서는 그리기만 담당
//  좌표: 원화 1px = 0.0004m, 원화 (754, 712) = 턱끝
// =====================================================================
(() => {
const HERE = document.currentScript.src.replace(/[^/]*$/, ''), U = 0.0004, DEG = Math.PI / 180;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, ease = (c, t, r, dt) => c + (t - c) * (1 - Math.exp(-r * dt));
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
let THREE, rd, scene, cam, sun, vrm, chinY = 0, loading = null, cube = null, hd = null, springs0 = [];
const B1 = { yaw: 0, pitch: 0, roll: 0 }, B2 = { ...B1 };

// 손가락 [검지, 중지, 약지, 소지] × [첫째, 둘째, 끝 마디] 접기(라디안), sp = 옆으로 벌리기(+ = 엄지 쪽), tw = 검지 비틀기, sc = 굵기 [검지, 중지, 약지, 소지, 엄지]
// th = 엄지 3마디가 향할 방향 [손가락 끝 쪽, 손등 쪽, 엄지 쪽]. 왼손 기준(오른손은 좌우를 뒤집음)
const SC = [1.2, 1.2, 1.2, 1.28, 1.08], FIST = [1.45, 1.7, 1.0], O = [0, .04, 0], TH_IN = [[.62, -.74, .28], [.42, -.5, -.76], [.1, -.05, -1]], TH0 = [.80, -.18, .57];
const SHAPE = {
  down: { f: [0, 1, 2, 3].map(i => [.16 + i * .05, .24 + i * .05, .16]), sp: [0, 0, 0, 0], th: [TH0, TH0, TH0] },
  wave: { f: [O, O, O, O], sp: [.13, .03, -.08, -.2], th: [TH0, TH0, TH0] },
  v: { f: [O, O, FIST, FIST], sp: [.17, -.13, .03, .05], sc: [1, 1, 1.2, 1.28, 1.08], th: TH_IN },
  point: { f: [O, FIST, FIST, FIST], sp: [.02, .02, 0, .04], sc: [1, 1.2, 1.2, 1.28, 1.08], th: TH_IN },
  fist: { f: [FIST, FIST, FIST, FIST], sp: [-.03, 0, 0, .04], sc: SC, th: TH_IN },
  // 아래 두 자세는 손가락 마디 길이로 계산: 하트 = 엄지와 검지 끝마디가 X자로 교차, 집기 = 두 손끝이 각설탕의 마주 보는 면에 닿음
  heart: { f: [[1.41, .41, .05], FIST, FIST, FIST], sp: [-.09, 0, 0, .04], tw: .17, sc: [1.15, 1.2, 1.2, 1.28, 1.24], th: [[.61, -.7, .37], [.62, -.76, .2], [.95, -.15, .27]] },
  pinch: { f: [[.41, 1.18, .41], [.42, .5, .3], [.3, .4, .25], [.2, .3, .2]], sp: [.15, .02, -.1, -.22], tw: -1.01, sc: [1, 1, 1, 1, 1.03], th: [[.83, -.41, .38], [.67, -.03, .74], [.46, -.36, .81]] },
};
function thumbs() {   // 방향 → 마디별 회전
  { const W = new THREE.Matrix4().set(-.662, -.58, -.475, 0, .6, -.79, .128, 0, -.45, -.2, .87, 0, 0, 0, 0, 1), Q = a => new THREE.Quaternion().setFromEuler(new THREE.Euler(...a, 'ZYX')), h = UP.heart, e = new THREE.Euler().setFromQuaternion(Q(h[0]).multiply(Q(h[1])).invert().multiply(new THREE.Quaternion().setFromRotationMatrix(W)), 'ZYX'); h[2] = [e.x, e.y, e.z]; }   // 손하트는 손이 향할 방향을 먼저 정하고 손목 각도를 구함
  const V = a => new THREE.Vector3(...a).normalize(), r = V(TH0);
  for (const k in SHAPE) { let p = new THREE.Quaternion(); SHAPE[k].th = SHAPE[k].th.map(d => { const q = new THREE.Quaternion().setFromUnitVectors(r, V(d)), e = new THREE.Euler().setFromQuaternion(p.clone().invert().multiply(q), 'ZYX'); p = q; return [e.x, e.y, e.z]; }); }
}
// 든 팔 자세 [위팔, 아래팔, 손] (왼팔 기준)
const DOWN = [[0, 0, -1.197], [0, -.05, -.246], [0, 0, -.06]], UP = {
  wave: [[0, -.35, -.8], [-.5, 0, 2.12], [-.95, 0, 0]], v: [[0, -.38, -.86], [-.5, 0, 2.2], [-.95, 0, 0]], point: [[0, -.38, -.88], [-.5, 0, 2.2], [-.95, 0, .04]],
  fist: [[0, -.4, -.84], [-.5, 0, 2.24], [-.95, 0, 0]], heart: [[0, -.45, -.95], [-.4, 0, 2.3], [-.45, 0, .1]], pinch: [[0, -.4, -.9], [-.4, 0, 2.3], [-.45, 0, .1]],
};
const NAMES = Object.keys(UP), FN = ['Index', 'Middle', 'Ring', 'Little'], JN = ['Proximal', 'Intermediate', 'Distal'], TN = ['Metacarpal', 'Proximal', 'Distal'];
const ARM = { left: { g: 0, v: 0, w: {}, dx: 0, dy: 0 }, right: { g: 0, v: 0, w: {}, dx: 0, dy: 0 } };
for (const s in ARM) for (const n of NAMES) ARM[s].w[n] = 0;

const script = src => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('모델 파일(model.js)을 찾을 수 없습니다')); document.head.append(s); });
function load(canvas) {
  return loading || (loading = (async () => {
    let G, V;
    try { [THREE, G, V] = await Promise.all([import('three'), import('three/addons/loaders/GLTFLoader.js'), import('@pixiv/three-vrm')]); }
    catch (e) { throw new Error('3D 라이브러리를 받지 못했습니다. 인터넷 연결을 확인하세요'); }
    if (!window.VRM_B64) await script(HERE + 'model.js');
    const raw = await (await fetch('data:application/octet-stream;base64,' + window.VRM_B64)).arrayBuffer(); window.VRM_B64 = null;
    rd = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(22, 1, .05, 30);
    // 빛은 카메라가 아니라 공간에 고정: 돌려 보거나 고개를 돌리면 그늘이 따라 바뀜
    sun = new THREE.DirectionalLight(0xffffff, Math.PI); sun.position.set(-1.3, 2.9, 2.4); sun.target.position.set(0, .8, 0); scene.add(sun, sun.target);
    sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -.9, right: .9, top: 1.1, bottom: -1.1, near: .5, far: 7 }); sun.shadow.normalBias = .012; sun.shadow.bias = -.0006; sun.shadow.radius = 3;
    rd.shadowMap.enabled = true; rd.shadowMap.type = THREE.PCFSoftShadowMap;
    const ld = new G.GLTFLoader(); ld.register(p => new V.VRMLoaderPlugin(p));
    vrm = (await ld.parseAsync(raw, '')).userData.vrm;
    vrm.scene.traverse(o => { o.frustumCulled = false; if (o.isMesh) { const n = [].concat(o.material)[0].name || ''; o.castShadow = o.receiveShadow = !/^(blush|hatch|tear)/.test(n); } });
    scene.add(vrm.scene); vrm.scene.updateMatrixWorld(true);
    const h = vrm.humanoid.getRawBoneNode('head'), hp = h.getWorldPosition(new THREE.Vector3()); chinY = hp.y - 10 * U;
    const loc = (x, up, y) => h.worldToLocal(new THREE.Vector3(x * U, chinY + up * U, y * U));
    hd = { n: h, a: loc(0, 212, 150), b: loc(0, 312, 150) };   // 이펙트를 붙일 얼굴 기준점 (원화 높이 500, 400)
    thumbs(); seeThrough();
    // 집기 손동작의 각설탕
    const face = c => new THREE.MeshBasicMaterial({ color: c }), geo = new THREE.BoxGeometry(.0186, .0186, .0186);
    cube = new THREE.Group(); cube.add(new THREE.Mesh(geo, [face(0xe3dfea), face(0xf1eef4), face(0xffffff), face(0xd8d3e0), face(0xf8f6fa), face(0xe3dfea)]), new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({ color: 0x5b4d60 }))); cube.visible = false; scene.add(cube);
    const seen = new Set(); springs0 = [...vrm.springBoneManager.joints].filter(j => !seen.has(j) && seen.add(j)).map(j => ({ j, g: j.settings.gravityPower, hair: /^hair/.test(j.bone.name) }));
    // 첫 화면이 나오기 전에 재질을 미리 준비해 멈칫거림을 줄임
    await rd.compileAsync(scene, cam);
  })().catch(e => { loading = null; throw e; }));
}
const rot = (n, x, y, z) => { const b = vrm.humanoid.getNormalizedBoneNode(n); if (b) b.rotation.set(x, y, z, 'ZYX'); };

function arms(o, R, t, dt, br) {
  const L = o.life;
  for (const sd of ['left', 'right']) {
    const A = ARM[sd], m = sd === 'left' ? 1 : -1, want = o.hand && (o.side === 'L' ? 'right' : 'left') === sd ? o.hand : null;   // 화면 오른쪽 = 캐릭터의 왼팔
    const n = Math.max(1, Math.ceil(dt / .008)), h = dt / n; for (let i = 0; i < n; i++) { A.v += (95 * ((want ? 1 : 0) - A.g) - 16.5 * A.v) * h; A.g += A.v * h; }
    let sum = 0; for (const k of NAMES) { if (want) A.w[k] = ease(A.w[k], k === want ? 1 : 0, A.g < .15 ? 60 : 11, dt); sum += A.w[k]; }
    A.dx = ease(A.dx, want ? R.handDX : 0, 12, dt); A.dy = ease(A.dy, want ? R.handDY : 0, 12, dt);
    const g = clamp(A.g, 0, 1.06), mix = (get, d) => { if (!sum) return d; let v = 0; for (const k of NAMES) if (A.w[k] > .001) v += get(k) * A.w[k] / sum; return v; };
    const J = [0, 1, 2].map(b => [0, 1, 2].map(x => lerp(DOWN[b][x], mix(k => UP[k][b][x], DOWN[b][x]), g)));
    const wv = sum ? A.w.wave / sum * ss(.6, 1, g) : 0, fs = sum ? A.w.fist / sum * g : 0;
    J[0][2] += br * .012 * (1 - g) - A.dy / 300 * g; J[1][2] += wv * Math.sin(t * 8.5) * .15 + fs * Math.sin(t * 5) * .04 + (A.dy / 300 - A.dx * m / 330) * g; J[2][2] += wv * Math.sin(t * 8.5 - .5) * .2;
    rot(sd + 'Shoulder', 0, -B1.yaw * .06, m * (-br * .012 + g * .1)); ['UpperArm', 'LowerArm', 'Hand'].forEach((b, i) => rot(sd + b, J[i][0], m * J[i][1], m * J[i][2]));
    const gf = ss(.1, .75, g), D = SHAPE.down;
    FN.forEach((f, i) => JN.forEach((q, j) => rot(sd + f + q, i || j ? 0 : mix(k => SHAPE[k].tw || 0, 0) * gf, j ? 0 : -m * lerp(D.sp[i], mix(k => SHAPE[k].sp[i], 0), gf), -m * lerp(D.f[i][j], mix(k => SHAPE[k].f[i][j], D.f[i][j]), gf))));
    ['Index', 'Middle', 'Ring', 'Little', 'Thumb'].forEach((f, i) => vrm.humanoid.getRawBoneNode(sd + f + (i < 4 ? 'Proximal' : 'Metacarpal')).scale.setScalar(lerp(1, mix(k => (SHAPE[k].sc || [])[i] || 1, 1), gf)));   // 접은 손가락은 살이 눌려 두꺼워짐 → 틈이 없어짐
    TN.forEach((q, j) => { const v = [0, 1, 2].map(x => lerp(D.th[j][x], mix(k => SHAPE[k].th[j][x], 0), gf)); rot(sd + 'Thumb' + q, v[0], m * v[1], m * v[2]); });
  }
}
// 속눈썹·눈썹을 앞머리 위로 비치게: 깊이만 카메라 쪽으로 조금 당김 (옆이나 뒤에서 보면 끔)
const see = { lash: { value: 0 }, wing: { value: 0 }, brow: { value: 0 } }; const brow = [];
function seeThrough() {
  const done = new Set();
  vrm.scene.traverse(q => { if (q.isMesh) for (const m of [].concat(q.material)) if (see[m.name] && !done.has(m)) { done.add(m);
    m.uniforms.gakShift = see[m.name]; m.vertexShader = m.vertexShader.replace('void main() {', 'uniform float gakShift;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 gq = projectionMatrix * vec4(mvPosition.xyz + vec3(0., 0., gakShift), 1.); gl_Position.z = gq.z / gq.w * gl_Position.w; }'); m.needsUpdate = true;
    if (m.name === 'brow') brow.push([m, m.uniforms.litFactor.value.clone(), new THREE.Color(.34, .22, .29).convertSRGBToLinear()]); } });
}
function face(R, o) {
  const E = vrm.expressionManager, set = (n, v) => E.setValue(n, clamp(v || 0, 0, 1));
  // 화면 왼쪽 눈 = 캐릭터의 오른쪽 눈
  const eye = (open, style, S) => { const c = clamp(1 - open, 0, 1), h = style === 'happy' ? 1 : 0, A = face.h || (face.h = {}); A[S] = ease(A[S] || 0, h, 16, o.dt); set('blink' + S, c * (1 - A[S])); set('joy' + S, c * A[S]); return c; };
  const c = Math.max(eye(R.eyeLOpen, R.styleL, 'Right'), eye(R.eyeROpen, R.styleR, 'Left')), un = 1 - c;
  set('eyeWide', (Math.max(R.eyeLOpen, R.eyeROpen) - 1) / .2 + clamp(R.browRaise, 0, 1) * .25 * un); set('eyeSquint', R.squint * un); const X = o.ex || {}; set('pupilSmall', (1 - R.pupil) / .45 * (1 - .8 * (X.angry || 0)));
  const an = clamp(R.browAngry, 0, 1), sd = clamp(R.browSad, 0, 1); set('browAngry', an); set('browSad', sd * (1 - an)); set('browUp', R.browRaise * (1 - an)); set('lidAngry', an * un); set('lidSad', sd * un * (1 - an));
  // 입: 다문 모양(미소·찡그림·물결)과 벌린 모양(아·이·우·에·오·활짝)을 합이 1을 넘지 않게 섞음
  const vI = clamp(R.vI, 0, 1), vU = clamp(R.vU, 0, 1), vE = clamp(R.vE, 0, 1), vO = Math.max(clamp(R.vO, 0, 1), o.surprise), vs = Math.max(1, vI + vU + vE + vO), wavy = clamp(R.mouthWavy, 0, 1), puff = clamp(R.cheek, 0, 1);
  const op0 = clamp(Math.max((R.mouthOpen - .02) * 1.05, (vU + vO) / vs * .6 * (R.mouthOpen > .02 || vU > .5 ? 1 : 0)), 0, 1) * (1 - wavy) * (1 - puff * .8), sm = clamp((R.mouthForm - .35) / .6, 0, 1), fr = clamp((.35 - R.mouthForm) / 1.2, 0, 1), a = 1 - (vI + vU + vE + vO) / vs, talk = p => 1 - clamp((R.mouthOpen - p - .2) / .25, 0, 1), dg = (X.wink || 0) * talk(.3), da = (X.angry || 0) * talk(.3), ds = (X.sad || 0) * talk(.12), dt = Math.max(X.tease || 0, R.tongue) * talk(.32), dd = Math.max(1, dg + da + ds + dt), rest = 1 - Math.min(1, dg + da + ds + dt), op = op0 * rest, shut = (1 - op0) * (1 - puff) * rest;
  set('mouthGrin', dg / dd); set('mouthSnarl', da / dd); set('mouthSad', ds / dd); set('mouthTease', dt / dd);   // 표정 전용 입 (크게 말하면 보통 입으로 돌아감)
 
  set('aa', op * a * (1 - sm)); set('mouthLaugh', op * a * sm); set('ih', op * vI / vs); set('ou', op * vU / vs); set('ee', op * vE / vs); set('oh', op * vO / vs);
  set('mouthSmile', sm * shut * (1 - wavy)); set('mouthFrown', fr * shut * (1 - wavy)); set('mouthWavy', wavy * shut); set('cheekPuff', puff); set('tongueOut', R.tongue);
  vrm.lookAt.yaw = clamp(R.eyeBallX, -1, 1) * 28; vrm.lookAt.pitch = clamp(R.eyeBallY, -1, 1) * 26;
}
// 홍조·빗금·눈물: 표정 갱신이 투명도를 되돌리므로 vrm.update 뒤에 적용
function paint(R) {
  const show = { blush: clamp((R.blush - .22) * 1.05, 0, 1), hatch: Math.max(R.fx.hatch, clamp((R.blush - .55) * 1.2, 0, .6)), tear: R.fx.tears };
  if (!paint.m) { paint.m = {}; vrm.scene.traverse(q => { if (q.isMesh) for (const m of [].concat(q.material)) { const k = /^(blush|hatch|tear)/.exec(m.name); if (k) (paint.m[k[1]] ||= []).push([m, q]); } }); }
  for (const k in show) for (const [m, q] of paint.m[k] || []) { m.opacity = show[k]; if (m.uniforms && m.uniforms.opacity) m.uniforms.opacity.value = show[k]; if (!Array.isArray(q.material)) q.visible = show[k] > .01; }
}
// o: { R, t, dt, hand, side, life, surprise, ctm(원화 1px → 화면), W, H, dpr, shadow, cy(카메라 높이), dist, rot, tilt }
function render(o) {
  const { R, t } = o, dt = o.dt, L = clamp(o.life, 0, 1.5), C = { yaw: R.angleX * 1.1 * DEG, pitch: -R.angleY * .95 * DEG, roll: -R.angleZ * DEG };
  for (const k in B1) { B1[k] = ease(B1[k], C[k], 7, dt); B2[k] = ease(B2[k], B1[k], 5, dt); }   // 머리 → 목 → 가슴 → 허리 순서로 늦게 따라감
  const br = R.breath, sw = Math.sin(t * .6) * L, yw = C.yaw, ay = Math.abs(yw), lean = -R.posX;
  rot('head', C.pitch * .52 + ay * .03, yw * .46, C.roll * .5 - yw * .05); rot('neck', C.pitch * .32, yw * .28, C.roll * .28 - yw * .03);
  rot('upperChest', B1.pitch * .08 - br * .008, B1.yaw * .15, B1.roll * .12 + B1.yaw * .02); rot('chest', B1.pitch * .04, B1.yaw * .12, B1.roll * .10 + lean * .07); rot('spine', 0, B2.yaw * .10 + sw * .006, lean * .10 + B2.yaw * .015 + sw * .004); rot('hips', 0, B2.yaw * .05, 0);
  vrm.scene.position.set(R.posX * .10, -R.posY * .045, 0);
  arms(o, R, t, dt, br); face(R, { dt, surprise: o.surprise, ex: o.ex });
  const gust = L * (Math.sin(t * .9) * .5 + Math.sin(t * 2.3 + 1) * .3 + Math.sin(t * .37) * .4);   // 약한 바람: 패널의 '자연스러운 움직임' 크기를 따름
  for (const s of springs0) if (s.hair) { s.j.settings.gravityPower = s.g + .10 * L; s.j.settings.gravityDir.set(gust * .8, -1, gust * .25).normalize(); }
  vrm.update(dt); paint(R); scene.updateMatrixWorld(true);
  // 카메라: 2D와 같은 자리·크기에 오도록 초점 거리와 화면 이동을 맞춤 (크기·위치를 바꿔도 원근은 그대로)
  const m = o.ctm, cy = chinY + o.cy * U, f = m.a / U * (o.dist - .05), a = o.rot * DEG, p = o.tilt * DEG, cp = Math.cos(p);
  cam.position.set(Math.sin(a) * cp * o.dist, cy + Math.sin(p) * o.dist, Math.cos(a) * cp * o.dist); cam.lookAt(0, cy, 0);
  cam.fov = 2 * Math.atan(o.H / 2 / f) / DEG; cam.aspect = o.W / o.H; cam.setViewOffset(o.W, o.H, o.W / 2 - (m.a * 754 + m.e), o.H / 2 - (m.d * (712 - o.cy) + m.f), o.W, o.H); cam.updateMatrixWorld(true);
  const fw = new THREE.Vector3(0, 0, 1).transformDirection(hd.n.matrixWorld), fc = ss(.62, .82, fw.dot(cam.position.clone().sub(hd.n.getWorldPosition(new THREE.Vector3())).normalize())), bk = clamp(Math.max(R.browAngry, R.browSad * .55), 0, 1);
  see.lash.value = see.wing.value = .016 * fc; see.brow.value = .03 * fc * ss(.15, .6, bk); for (const [m, a, b] of brow) { m.uniforms.litFactor.value.lerpColors(a, b, bk); m.uniforms.shadeColorFactor.value.copy(m.uniforms.litFactor.value); }
  const pr = Math.min(window.devicePixelRatio || 1, o.dpr); if (render.k !== o.W + '|' + o.H + '|' + pr) { render.k = o.W + '|' + o.H + '|' + pr; rd.setPixelRatio(pr); rd.setSize(o.W, o.H, false); }
  if (sun.castShadow !== o.shadow) sun.castShadow = o.shadow;
  // 손끝: 엄지와 검지 사이 (각설탕·하트 자리)
  let tip = null; const heart = {}, tipOf = (sd, k) => { const w = n => vrm.humanoid.getRawBoneNode(sd + n).getWorldPosition(new THREE.Vector3()), e = (x, y) => { const d = w(y); return d.clone().add(d.clone().sub(w(x)).multiplyScalar(k)); }; return [e('IndexIntermediate', 'IndexDistal'), e('ThumbProximal', 'ThumbDistal')]; };
  cube.visible = false; let hw = 0;
  for (const sd of ['left', 'right']) { const A = ARM[sd], g = ss(.55, .95, A.g);
    if (A.w.pinch * g > .3) {   // 각설탕: 두 손끝 사이 한가운데, 마주 보는 두 면이 손끝에 닿게
      const [a, b] = tipOf(sd, .48), y = a.clone().sub(b).normalize(), z = new THREE.Vector3(sd === 'left' ? -.55 : .55, 0, 1); z.addScaledVector(y, -z.dot(y)).normalize(); cube.visible = true; cube.position.copy(a).lerp(b, .5); cube.scale.setScalar(ss(.3, .8, A.w.pinch * g)); cube.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z)); }
    if (A.w.heart * g > Math.max(hw, .02)) { hw = A.w.heart * g; const [a, b] = tipOf(sd, .75); tip = a.lerp(b, .5); } }
  rd.render(scene, cam);
  const art = v => { v.project(cam); return [((v.x + 1) / 2 * o.W - m.e) / m.a, ((1 - v.y) / 2 * o.H - m.f) / m.d]; };
  const P = art(hd.n.localToWorld(hd.a.clone())), Q = art(hd.n.localToWorld(hd.b.clone()));
  return { x: P[0], y: P[1], ang: Math.atan2(Q[0] - P[0], P[1] - Q[1]) / DEG, tip: tip && art(tip), hw };
}
window.Rig3D = { load, render, get vrm() { return vrm; }, get ready() { return !!vrm; }, SHAPE, UP };
})();
