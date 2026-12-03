// 결과 점검: out/index.html을 브라우저로 열어 여러 자세·표정·손동작을 찍고 오류·그물망 접힘을 검사
// 사용: node check.js PROJ   (Playwright 필요: npm i playwright && npx playwright install chromium)
const path = require('path'), fs = require('fs');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.log('Playwright가 없어 점검을 건너뜁니다 (npm i playwright)'); process.exit(0); }
const proj = path.resolve(process.argv[2] || '.'), out = path.join(proj, 'out'), shots = path.join(proj, 'work', 'check');
fs.mkdirSync(shots, { recursive: true });
(async () => {
  const exe = fs.existsSync('/opt/pw-browsers/chromium') ? undefined : undefined;
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1000, height: 1000 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/XNNPACK|GPU stall|GL Driver/.test(m.text())) errs.push(m.text().slice(0, 200)); });
  await p.goto('file://' + path.join(out, 'index.html') + '?ui=0&bg=green&perf=low'); await p.waitForTimeout(3500);
  const info = await p.evaluate(() => ({ face: !!window.ART_FACE, layers: window.ART_FACE ? window.ART_FACE.layers.length : 0, bangs: !!window.ART_BANGS, pose: !!window.ART_POSE, poseL: !!window.ART_POSE_L, mascot: window.RIG_CFG && window.RIG_CFG.mascot }));
  const base = { angleX: 0, angleY: 0, angleZ: 0, posX: 0, posY: 0, eyeLOpen: 1, eyeROpen: 1, mouthOpen: 0, eyeBallX: 0, eyeBallY: 0 };
  const set = async (f, ms = 1800) => { await p.evaluate(f => { window.rig.force = f; }, f); await p.waitForTimeout(ms); };
  const list = [];
  const shot = async (n, clip = { x: 220, y: 0, width: 560, height: 560 }) => { const f = path.join(shots, n + '.png'); await p.screenshot({ path: f, clip }); list.push([n, f]); };
  await set(base, 2500); await shot('기본');
  await set({ ...base, eyeLOpen: 0.4, eyeROpen: 0.4 }); await shot('반눈');
  await set({ ...base, eyeLOpen: 0, eyeROpen: 0 }); await shot('감은눈');
  await set({ ...base, mouthOpen: 0.6 }); await shot('입벌림');
  await set({ ...base, angleX: 28, angleY: 10 }); await shot('오른쪽돌림');
  await set({ ...base, angleX: -28, angleY: -10 }); await shot('왼쪽돌림');
  await set({ ...base, angleX: 18, angleZ: -28 }); await shot('기울이기');
  await set({ ...base, browRaise: 1, eyeBallX: 1 }); await shot('눈썹·시선');
  await set(base, 600);
  if (info.face) for (const e of ['smile', 'laugh', 'angry', 'sad', 'surprise', 'tease']) { await p.evaluate(id => window.rig.setExpr(id), e); await p.waitForTimeout(1500); await shot('표정_' + e); await p.evaluate(id => window.rig.setExpr(id), e); await p.waitForTimeout(500); }
  if (info.pose) for (const [h, sd] of [['wave', 'R'], ['heart', 'R'], ...(info.poseL ? [['v', 'L']] : [])]) { await p.evaluate(([h, sd]) => window.rig.setHand(h, sd), [h, sd]); await p.waitForTimeout(4500); await shot('손_' + h + sd, { x: 100, y: 0, width: 800, height: 1000 }); await p.evaluate(h => window.rig.setHand(h), h); await p.waitForTimeout(1200); }
  // 그물망 접힘 검사: 고개를 최대로 돌리고 기울였을 때 칸이 뒤집히는지(배율 < 0.25)
  const fold = await p.evaluate(() => {
    const A = window.__art && window.__art.state; if (!A || !A.ready) return null; let gw = 0; while (A.Y[gw] === 0) gw++;
    let worst = 9;
    for (const [tx, ty, roll] of [[1.2, 0.6, 0.4], [-1.2, -0.6, -0.4], [1.2, 0, 0], [0, 1.2, 0]]) {
      window.__art.deform({ hairParts: false, tx, ty, roll, bodyRot: 0, bx: 0, by: 0, breath: 0, gazeX: 0, mouthForm: 0, jaw: 0, hair: 0, swing: [], eyes: [{ open: 1, happy: 0, squint: 0, tilt: 0 }, { open: 1, happy: 0, squint: 0, tilt: 0 }] });
      for (let k = 0; k < A.NG - gw - 1; k++) { if ((k + 1) % gw === 0) continue; const x = A.X[k], y = A.Y[k]; if (y > 950 || ((x - 752) / 420) ** 2 + ((y - 400) / 420) ** 2 > 1.1) continue;
        const ax = [A.pos[2 * (k + 1)] - A.pos[2 * k], A.pos[2 * (k + 1) + 1] - A.pos[2 * k + 1]], ay = [A.pos[2 * (k + gw)] - A.pos[2 * k], A.pos[2 * (k + gw) + 1] - A.pos[2 * k + 1]], g = A.X[k + 1] - A.X[k];
        worst = Math.min(worst, (ax[0] * ay[1] - ax[1] * ay[0]) / (g * g)); }
    }
    return worst;
  });
  fs.writeFileSync(path.join(shots, 'list.json'), JSON.stringify(list));
  const ok = errs.length === 0 && (fold === null || fold > 0.25);
  console.log(JSON.stringify({ ok, info, fold: fold && +fold.toFixed(2), errors: errs.slice(0, 5), shots: list.length }));
  await b.close();
})();
