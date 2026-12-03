"""측정용 좌표 격자 그림. Claude가 이 그림을 보고 눈·입·머리카락·손 좌표를 읽는다.

사용:
  python grid.py IMAGE --box x0,y0,x1,y1 --out grid.png [--coords rig|pixel] [--step 10] [--zoom 4] [--overlay config.json]
  --coords rig   : IMAGE가 텍스처 크기(1792x2401)일 때 리그 좌표(1493x2000)로 표시 (기본)
  --coords pixel : 아무 그림이나 그 그림의 픽셀 좌표로 표시 (prepare_base 전 눈 위치 측정용)
  --overlay      : config.json의 눈 윤곽·입·머리카락 가닥을 겹쳐 그려 측정값 확인
"""
import argparse, json, sys, os
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import K, read_rgb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image'); ap.add_argument('--box', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--coords', default='rig'); ap.add_argument('--step', type=float, default=10); ap.add_argument('--zoom', type=float, default=4)
    ap.add_argument('--overlay')
    a = ap.parse_args()
    im = read_rgb(a.image)
    s = K if a.coords == 'rig' else 1.0
    x0, y0, x1, y1 = [float(v) for v in a.box.split(',')]
    Z = a.zoom
    M = np.float32([[Z / s, 0, -x0 * Z], [0, Z / s, -y0 * Z]])
    W, H = int((x1 - x0) * Z), int((y1 - y0) * Z)
    if W * H > 9e6: sys.exit('격자 그림이 너무 큽니다. --zoom을 줄이거나 --box를 좁히세요')
    c = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    st = a.step; major = st * 5
    fs = max(0.35, min(0.6, Z * st / 60))
    v = np.ceil(x0 / st) * st
    while v <= x1:
        X = int((v - x0) * Z); col = (255, 0, 0) if abs(v / major - round(v / major)) < 1e-6 else (0, 190, 0)
        cv2.line(c, (X, 0), (X, H), col, 1)
        if abs(v / (st * 2) - round(v / (st * 2))) < 1e-6: cv2.putText(c, f'{v:g}', (X + 2, 12), 0, fs, (0, 0, 200), 1)
        v += st
    v = np.ceil(y0 / st) * st
    while v <= y1:
        Y = int((v - y0) * Z); col = (255, 0, 0) if abs(v / major - round(v / major)) < 1e-6 else (0, 190, 0)
        cv2.line(c, (0, Y), (W, Y), col, 1)
        if abs(v / (st * 2) - round(v / (st * 2))) < 1e-6: cv2.putText(c, f'{v:g}', (2, Y - 2), 0, fs, (0, 0, 200), 1)
        v += st
    if a.overlay and os.path.exists(a.overlay):
        cfg = json.load(open(a.overlay, encoding='utf-8')).get('rig', {})
        P = lambda x, y: (int((x - x0) * Z), int((y - y0) * Z))
        for e in cfg.get('eyes', []):
            for key, col in (('top', (255, 0, 255)), ('low', (255, 160, 0)), ('closed', (0, 160, 255))):
                if key in e: cv2.polylines(c, [np.array([P(x, y) for x, y in zip(e['xs'], e[key])], np.int32)], False, col, 2)
        for ir in cfg.get('iris', []):
            cv2.ellipse(c, P(ir[0], ir[1]), (int(ir[2] * Z), int(ir[3] * Z)), 0, 0, 360, (0, 255, 255), 2)
        m = cfg.get('mouth')
        if m: cv2.line(c, P(m['cx'] - m['hw'], m['cy']), P(m['cx'] + m['hw'], m['cy']), (0, 0, 255), 2); cv2.circle(c, P(m['cx'], m['cy']), 5, (0, 0, 255), -1)
        for hp in cfg.get('hairParts', []):
            bx = hp['box']; cv2.rectangle(c, P(bx[0], bx[1]), P(bx[2], bx[3]), (0, 128, 255), 2); cv2.circle(c, P(*hp['piv']), 6, (0, 128, 255), -1)
        for sw in cfg.get('swing', []):
            bx = sw['box']; cv2.rectangle(c, P(bx[0], bx[2]), P(bx[1], bx[3]), (200, 0, 200), 2); cv2.circle(c, P(*sw['piv']), 6, (200, 0, 200), -1)
    cv2.imwrite(a.out, c); print('saved', a.out, c.shape[1], 'x', c.shape[0])


if __name__ == '__main__':
    main()
