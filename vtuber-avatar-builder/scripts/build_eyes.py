"""2단계 마무리: 눈동자 분리 레이어 (흰자로 채운 눈 + 눈동자)

사용: python build_eyes.py --proj PROJ [--lash 9]
필요한 측정값(config.json rig): eyes[].xs/top/low, iris = [[cx,cy,rx,ry], [cx,cy,rx,ry]] (화면 왼쪽 눈, 오른쪽 눈)
--lash: 위 속눈썹 굵기(리그 px). 흰자가 속눈썹 위까지 칠해지면 키우고, 흰자 위쪽이 남으면 줄임
결과: face.json 11·12번 레이어, work/check_eyes.png (눈동자를 옮긴 미리보기)
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--lash', type=float, default=9)
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj); rig = cfg['rig']
    if 'iris' not in rig: sys.exit('config.json rig.iris (눈동자 타원 2개)를 먼저 측정하세요')
    t = cv2.imread(os.path.join(P['work'], 'face_talk.png')); H, W = t.shape[:2]
    FX = lambda x: (x - FACE_RECT[0]) * K; FY = lambda y: (y - FACE_RECT[1]) * K
    om = np.zeros((H, W), np.uint8)
    for e in rig['eyes']:
        xs = e['xs']; upper = [(FX(x), FY(y + a.lash)) for x, y in zip(xs, e['top'])]; lower = [(FX(x), FY(y - 2)) for x, y in zip(xs, e['low'])][::-1]
        cv2.fillPoly(om, [np.array(upper + lower, np.int32)], 255)
    ir = np.zeros((H, W), np.uint8)
    for cx, cy, rx, ry in rig['iris']: cv2.ellipse(ir, (int(FX(cx)), int(FY(cy))), (int(rx * K), int(ry * K)), 0, 0, 360, 255, -1)
    irv = cv2.bitwise_and(ir, cv2.dilate(om, np.ones((5, 5), np.uint8)))
    tf = t.astype(np.float32); lum = tf.mean(2)
    vis = (om > 0) & (cv2.dilate(ir, np.ones((5, 5), np.uint8)) == 0)
    if vis.sum() < 50: sys.exit('보이는 흰자를 찾지 못했습니다. eyes/iris 측정값을 확인하세요')
    white = np.percentile(tf[vis & (lum > np.percentile(lum[vis], 60))], 50, axis=0)
    topd = np.zeros((H, W), np.float32)
    for x in range(W):
        c = np.nonzero(om[:, x])[0]
        if len(c): topd[c, x] = (c - c[0]) / K
    shade_px = tf[vis & (topd < 4)]
    shade = np.percentile(shade_px, 40, axis=0) if len(shade_px) else white * 0.4
    k = np.clip(topd / 11.0, 0, 1); k = k * k * (3 - 2 * k)
    fill = shade[None, None, :] * (1 - k[..., None]) + white[None, None, :] * k[..., None]
    irm = cv2.GaussianBlur(cv2.dilate(ir, np.ones((5, 5), np.uint8)), (0, 0), 2.0).astype(np.float32)[..., None] / 255
    scl = (tf * (1 - irm) + fill * irm).clip(0, 255).astype(np.uint8)
    oa = cv2.GaussianBlur(om, (0, 0), 1.2); ia = cv2.GaussianBlur(irv, (0, 0), 1.0)
    d = json.load(open(face_json_path(a.proj)))
    d['names'] = d['names'][:11] + ['sclera', 'iris']
    d['layers'] = d['layers'][:11] + [uri(np.dstack([cv2.cvtColor(scl, cv2.COLOR_BGR2RGB), oa]), 'RGBA', 92), uri(np.dstack([cv2.cvtColor(t, cv2.COLOR_BGR2RGB), ia]), 'RGBA', 92)]
    save_json(face_json_path(a.proj), d)
    # 미리보기: 원본 / 흰자 채움 / 눈동자 오른쪽으로 8px
    sh = int(8 * K); M = np.float32([[1, 0, sh], [0, 1, 0]])
    ti = cv2.warpAffine(t, M, (W, H)); ia2 = cv2.warpAffine(ia, M, (W, H)).astype(np.float32)[..., None] / 255 * oa.astype(np.float32)[..., None] / 255
    mv = (scl * (1 - ia2) + ti * ia2); m3 = oa.astype(np.float32)[..., None] / 255; moved = (t * (1 - m3) + mv * m3).astype(np.uint8)
    ys, xs = np.nonzero(om); y0, y1, x0, x1 = max(0, ys.min() - 30), ys.max() + 30, max(0, xs.min() - 30), xs.max() + 30
    v = scl.copy(); v[oa < 128] = (v[oa < 128] * 0.6).astype(np.uint8)
    cv2.imwrite(os.path.join(P['work'], 'check_eyes.png'), np.vstack([t[y0:y1, x0:x1], v[y0:y1, x0:x1], moved[y0:y1, x0:x1]]))
    print('완료: work/check_eyes.png 확인 (위: 원본, 가운데: 흰자 채움, 아래: 눈동자 이동)')


if __name__ == '__main__':
    main()
