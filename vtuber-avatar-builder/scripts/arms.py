"""팔 층 나누기 공통 함수 (build_poses.py, assemble.py가 사용)

몸통(팔 없는 그림) · 내린 팔 · 든 팔을 따로 떼어 내, 엔진이 어깨·팔꿈치·손목 관절로 움직일 수 있게 한다.
좌표: 함수 안에서는 텍스처 px, 사용자에게 받는 값(--trace, --joints)은 리그 좌표.
"""
import os
import numpy as np, cv2
from PIL import Image
from common import K, TW, TH, cutout, rig_grid, align_affine, to_texture_size, read_rgb

INK = np.array((38, 26, 34), np.float32)   # 이어 그리는 윤곽선 색 (BGR)
SIDE_X = {'R': 820, 'L': 673}              # 팔이 있을 수 있는 가로 범위 (리그 좌표)


def zone_of(side, y0=380):
    rx, ry = rig_grid(); return ((rx > SIDE_X['R']) if side == 'R' else (rx < SIDE_X['L'])) & (ry > y0)


def biggest(m, fill=True):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n < 2: return np.zeros(m.shape, np.uint8)
    o = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
    if fill:
        c, _ = cv2.findContours(o, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(o, c, -1, 1, -1)
    return o


def bleed(rgb, ok):
    """투명한 곳의 색을 가장 가까운 불투명 색으로 채움 (가장자리 흰 테·검은 테 방지)"""
    if not ok.any(): return rgb
    _, lab = cv2.distanceTransformWithLabels((~ok).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(ok); lut = np.zeros((lab.max() + 1, 3), rgb.dtype); lut[lab[ys, xs]] = rgb[ys, xs]; return lut[lab]


def load_torso(work, neutral, image=None, up=True):
    """팔 없는 몸통 그림을 정렬해 work/torso.png(BGRA)로 저장하거나 저장된 것을 읽음"""
    f = os.path.join(work, 'torso.png')
    if image:
        rx, ry = rig_grid(); al, cc = align_affine(neutral, to_texture_size(read_rgb(image), up), np.abs(rx - 752) < 230); print(f'몸통 정렬 일치도 {cc:.4f}')
        if cc < 0.9: print('  주의: 구도가 달라졌습니다. 팔 없는 몸통 그림을 다시 만드세요')
        c = cutout(al, bottom_open=False); cv2.imwrite(f, np.dstack([al, c[..., 3]]))
    return cv2.imread(f, cv2.IMREAD_UNCHANGED) if os.path.exists(f) else None


def low_arm(neutral, base_a, torso, side):
    """기본 그림과 팔 없는 몸통의 차이 → 내린 팔 층(BGRA)과 그 영역. 몸통에 가려지는 안쪽은 그늘색으로 60px 넓힘"""
    A = base_a.astype(np.float32) / 255; ta = torso[..., 3].astype(np.float32) / 255
    d = cv2.GaussianBlur(np.abs(neutral.astype(np.float32) - torso[..., :3].astype(np.float32)).max(2), (0, 0), 1.5)
    z = zone_of(side, 700); m = ((d > 14) | (ta < .5)) & (A > .5) & z
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)); m = biggest(m) > 0
    if m.sum() < 8000: return None, None
    vis = m & (A > .02) | (cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & (ta < .5) & (A > .02)
    ok = cv2.erode((vis & (A > .95)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    rgb = bleed(neutral, ok).astype(np.float32); shade = np.percentile(neutral[ok].reshape(-1, 3), 45, axis=0)
    ext = ~vis & (ta > .5) & (cv2.distanceTransform((~vis).astype(np.uint8), cv2.DIST_L2, 5) < 60)
    rgb = np.where(ext[..., None], cv2.GaussianBlur(rgb, (0, 0), 14) * .35 + shade * .65, rgb); rgb = np.where((vis & (A > .95))[..., None], neutral, rgb)
    return np.dstack([np.clip(rgb, 0, 255), np.where(vis, A, ext) * 255]).astype(np.uint8), vis


def compose_torso(tex_bgra, torso, vis):
    """기본 텍스처에서 이 팔이 있던 자리만 몸통 그림으로 바꿈 (머리·얼굴은 원래 픽셀 그대로)"""
    A = tex_bgra[..., 3].astype(np.float32) / 255; ta = torso[..., 3].astype(np.float32) / 255; ry = rig_grid()[1]
    z = cv2.GaussianBlur(cv2.dilate(vis.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(np.float32), (0, 0), 3); z[ry < 690] = 0
    rgb = tex_bgra[..., :3] * (1 - z[..., None]) + torso[..., :3] * z[..., None]; a = A * (1 - z) + ta * z
    rgb = bleed(rgb.astype(np.uint8), a > .85); rgb = np.where(((a > .85) | (z > .3))[..., None], rgb, tex_bgra[..., :3])
    return np.dstack([rgb, (a * 255).round()]).astype(np.uint8)


def up_mask(al, pa, neutral, torso, side):
    """든 팔의 자동 윤곽(출발점). 몸통이 없는 곳은 그림이 있으면 팔, 몸통 위에서는 몸통과도 기본 그림과도 다른 곳이 팔"""
    E = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)); f = al.astype(np.float32); z = zone_of(side)
    dif = lambda b: cv2.GaussianBlur(np.abs(f - b.astype(np.float32)).max(2), (0, 0), 1.5) > 24
    out = (torso[..., 3] < 80) & (pa > 128) & z; on = (torso[..., 3] >= 80) & dif(torso[..., :3]) & dif(neutral) & (pa > 128) & z
    m = cv2.morphologyEx((out | on).astype(np.uint8), cv2.MORPH_CLOSE, E(17)); core = cv2.morphologyEx(m, cv2.MORPH_OPEN, E(21))
    return biggest(core | (m & out.astype(np.uint8) & cv2.dilate(core, E(41))))   # 가는 옷 조각은 버리고 가는 손가락은 남김


def snap(poly, mx, op, bw=15, smooth=6):
    """닫힌 다각형을 근처 먹선(어두운 윤곽선)에 붙임: 경로의 법선 방향 ±bw px 안에서 가장 어둡고 매끄러운 길. (경로, 그림 안쪽인지)"""
    p = np.asarray(poly, np.float64); p = np.vstack([p, p[:1]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(8, int(s[-1] / 2)); t = np.linspace(0, s[-1], n, endpoint=False); q = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]
    pad = 40 if n > 80 else 0
    def blur(v, sg):
        w = np.vstack([v[-pad:], v, v[:pad]]) if pad else v
        w = np.hstack([cv2.GaussianBlur(w[:, i:i + 1], (1, 0), sg, sigmaY=sg) for i in range(w.shape[1])]); return w[pad:pad + len(v)] if pad else w
    qs = blur(q, smooth); d = np.roll(qs, -1, 0) - np.roll(qs, 1, 0); d /= np.hypot(*d.T)[:, None] + 1e-9; nr = np.c_[d[:, 1], -d[:, 0]]
    o = np.arange(-bw, bw + 1); L = len(o); X = (qs[:, None, 0] + nr[:, None, 0] * o).astype(np.float32); Y = (qs[:, None, 1] + nr[:, None, 1] * o).astype(np.float32)
    C = np.clip(cv2.remap(mx, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) / 255., .15, .75) + .006 * np.abs(o)
    D = C[0].copy(); B = np.zeros(C.shape, int)
    for i in range(1, n):
        c = np.stack([np.r_[9e9, D[:-1]] + .05, D, np.r_[D[1:], 9e9] + .05]); j = c.argmin(0); B[i] = np.array([-1, 0, 1])[j]; D = c.min(0) + C[i]
    k = int(D.argmin()); off = np.zeros((n, 1))
    for i in range(n - 1, -1, -1): off[i] = o[k]; k = int(np.clip(k + B[i, k], 0, L - 1))
    path = qs + nr * blur(off, 2); xi = np.clip(path[:, 0].round().astype(int), 0, mx.shape[1] - 1); yi = np.clip(path[:, 1].round().astype(int), 0, mx.shape[0] - 1)
    return path, cv2.erode(op, np.ones((9, 9), np.uint8))[yi, xi] > 0


def cut_arm(al, pa, polys, holes=()):
    """그림에서 팔만 오려 냄. polys/holes = 텍스처 px 다각형. 배경과 맞닿은 곳은 원래 가장자리, 옷과 맞닿은 곳은 먹선을 따라 자르고 선이 없으면 이어 그림"""
    H, W = al.shape[:2]; SH = 4; op = (pa > 128).astype(np.uint8); a0 = pa.astype(np.float32) / 255
    mx = cv2.GaussianBlur(al.max(2).astype(np.float32), (0, 0), 1); mx = np.where(op > 0, mx, 60).astype(np.float32)
    m = np.zeros((H, W), np.uint8); ln = np.zeros((H, W), np.uint8)
    for group, val in ((polys, 255), (holes, 0)):
        for poly in group:
            path, on = snap(poly, mx, op); pts = np.round(path * 2 ** SH).astype(np.int32)
            cv2.fillPoly(m, [pts], val, cv2.LINE_AA, SH)
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                if on[i] and on[j]: cv2.line(ln, pts[i].tolist(), pts[j].tolist(), 255, 3, cv2.LINE_AA, SH)
    lw = cv2.GaussianBlur(ln.astype(np.float32) / 255, (0, 0), .6); a = np.maximum(m.astype(np.float32) / 255, lw) * a0
    a *= cv2.dilate(biggest(a > .35, False), np.ones((5, 5), np.uint8))
    lw = np.clip(lw * 1.1, 0, 1)[..., None]; rgb = al.astype(np.float32); rgb = np.minimum(rgb, rgb * (1 - lw) + INK * lw)
    ok = a > .9; rgb = np.where(ok[..., None], rgb, bleed(rgb, ok))
    return np.dstack([rgb, a * 255]).astype(np.uint8)


def auto_polys(m):
    c, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return [max(c, key=cv2.contourArea)[:, 0].astype(np.float64)] if c else []


def low_joints(vis, side):
    """내린 팔의 어깨·팔꿈치 (리그 좌표)"""
    ys, xs = np.nonzero(vis); top = np.percentile(ys, .3); b = ys < top + 70 * K; sx, sy = xs[b].mean() / K, top / K
    ey = sy + .47 * (2000 - sy); r = np.abs(ys / K - ey) < 20; ex = xs[r].mean() / K if r.any() else sx + (160 if side == 'R' else -160)
    return [round(sx), round(sy)], [round(ex), round(ey)]


def up_joints(a, hand):
    """든 팔의 팔꿈치(실루엣 아래쪽 가운데)와 손목(손 아래 끝). hand = [x0,y0,x1,y1] 또는 None"""
    m = a > 128; wd = m.sum(1); rows = np.nonzero(wd > 90 * K)[0]; ys = np.nonzero(m)[0]; bot = rows.max() if len(rows) else ys.max()   # 가는 조각은 무시
    y = int(bot - 45 * K); xs = np.nonzero(m[y])[0]; e = [round(xs.mean() / K) if len(xs) else round(np.nonzero(m)[1].mean() / K), round(y / K)]
    if hand: w = [round((hand[0] + hand[2]) / 2), round(hand[3])]
    else: top = ys.min(); y = top + .4 * (bot - top); xs = np.nonzero(m[int(y)])[0]; w = [round(xs.mean() / K) if len(xs) else e[0], round(y / K)]
    if e[1] - w[1] < 200: w[1] = e[1] - 200
    return e, w
