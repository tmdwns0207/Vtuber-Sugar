"""4단계: 팔 없는 몸통 1장 + 손동작 포즈 6장 → 관절로 움직이는 팔 층 (그림 오른쪽 팔 = R, 왼쪽 팔 = L)

사용: python build_poses.py --proj PROJ --side R --images 폴더 --torso 팔없는몸통.png [--no-upscale]
       [--trace trace.json] [--joints joints.json] [--heart-tip x,y]
  --torso     : make_prompts.py --stage torso 결과. 한 번 넣으면 work/torso.png로 저장되어 L을 만들 때는 빼도 됨
  --trace     : 자동으로 오린 윤곽이 틀린 포즈만 직접 지정. {"wave": [[x,y],...], "pinch_hole": [[x,y],...]} (리그 좌표, 팔 바깥 윤곽을 한 바퀴)
                먹선에서 15px 안쪽이면 자동으로 선에 붙으므로 대충 찍어도 됨. "_hole"은 손가락 사이로 배경·옷이 보이는 구멍
  --joints    : 자동 추정한 관절이 40px 넘게 틀린 것만. {"shoulder": [x,y], "lowElbow": [x,y], "wave": {"elbow": [x,y], "wrist": [x,y]}}
  --heart-tip : 손하트 손가락 끝
결과: work/pose_R.json 또는 pose_L.json, work/arm_R.png(내린 팔 영역), work/check_pose_R.png(오린 팔 + 관절), work/check_torso.png
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from arms import *
from PIL import Image

RECT_Y0 = 380


def skin_mask(img, skin_bgr, tol=34):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    s = cv2.cvtColor(np.uint8([[skin_bgr]]), cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)
    d = np.linalg.norm((lab - s) * np.array([0.5, 1.0, 1.0], np.float32), axis=2)   # 밝기 차이는 덜 따짐 (손의 그림자 허용)
    return d < tol


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--side', choices=['R', 'L'], required=True)
    ap.add_argument('--images', required=True); ap.add_argument('--torso'); ap.add_argument('--no-upscale', action='store_true')
    ap.add_argument('--trace'); ap.add_argument('--joints'); ap.add_argument('--heart-tip')
    a = ap.parse_args(); P = proj_paths(a.proj); W = P['work']; cfg = load_config(a.proj)
    trace = json.load(open(a.trace, encoding='utf-8')) if a.trace else {}; jt = json.load(open(a.joints, encoding='utf-8')) if a.joints else {}
    found = find_images(a.images, POSE_KEYS); print('찾은 그림:', {k: os.path.basename(v) for k, v in found.items()})
    if not found: sys.exit('포즈 그림을 찾지 못했습니다')
    if len(found) < 6: print('주의: 빠진 포즈는 손동작이 나오지 않습니다:', [k for k in POSE_KEYS if k not in found])
    n = cv2.imread(os.path.join(W, 'neutral.png')); rx, ry = rig_grid(); up = not a.no_upscale
    base = cv2.cvtColor(np.array(Image.open(os.path.join(W, 'tex.webp')).convert('RGBA')), cv2.COLOR_RGBA2BGRA)
    torso = load_torso(W, n, a.torso, up)
    if torso is None: sys.exit('--torso(팔 없는 몸통 그림)가 필요합니다: make_prompts.py --stage torso')
    R = a.side == 'R'; zone = zone_of(a.side, RECT_Y0); head = (((rx - 752) / 300) ** 2 + ((ry - 470) / 260) ** 2) < 1
    skin = n[int(560 * K), int(690 * K)].astype(np.uint8)   # 볼 피부색 (손 찾기에 씀)
    x0, x1 = (int(round(880 * K)), TW) if R else (0, TW - int(round(880 * K))); y0, y1 = int(round(RECT_Y0 * K)), TH
    crop = lambda im: cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGRA2RGBA)
    low, vis = low_arm(n, base[..., 3], torso, a.side)
    if low is None: sys.exit('내린 팔을 찾지 못했습니다. 팔 없는 몸통 그림에서 이쪽 팔이 정말 없어졌는지 확인하세요')
    cv2.imwrite(os.path.join(W, f'arm_{a.side}.png'), vis.astype(np.uint8) * 255)
    sh, le = low_joints(vis, a.side); sh, le = jt.get('shoulder', sh), jt.get('lowElbow', le)
    chg = {}; hands = {}
    def hand_box(al, key):
        # 손 = 바뀐 팔 영역 안의 피부색 중 가장 위쪽 덩어리 (흰 옷이 피부색과 비슷해도 바뀐 영역의 위쪽만 봄)
        cm = chg.get(key)
        if cm is None or cm.max() == 0: return None
        ys = np.nonzero(cm)[0]; top = ys.min()
        sk = skin_mask(al, skin, 26) & (cm > 0) & (np.arange(TH)[:, None] < top + 380 * K)
        sk = cv2.morphologyEx(sk.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        sk = cv2.morphologyEx(sk, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))   # 윤곽선으로 나뉜 손가락·손바닥을 이음
        nl, lab, st, _ = cv2.connectedComponentsWithStats(sk)
        if nl < 2: return None
        big = 1 + np.argmax(st[1:, 4]); keep = [i for i in range(1, nl) if st[i, 4] > st[big, 4] * 0.08]
        xs = [st[i, 0] for i in keep] + [st[i, 0] + st[i, 2] for i in keep]; ys = [st[i, 1] for i in keep] + [st[i, 1] + st[i, 3] for i in keep]
        return [min(xs) / K, min(ys) / K, max(xs) / K, max(ys) / K]
    names, imgs, elbow, wrist, prev = [], [], [], [], []; G = np.array((130, 200, 60)); ht = None; other_wide = zone & ~head
    for k in POSE_KEYS:
        if k not in found: continue
        al, cc = align_affine(n, to_texture_size(read_rgb(found[k]), up), ~other_wide); print(f'{k} 정렬 일치도 {cc:.4f}')
        cv2.imwrite(os.path.join(W, f'pose_{a.side}_{k}.png'), al)   # 윤곽·관절을 grid.py로 잴 때 씀
        pa = cutout(al, bottom_open=False)[..., 3]; m = up_mask(al, pa, n, torso, a.side)
        if m.sum() < 8000: print(f'  주의: {k}에서 바뀐 팔을 찾지 못했습니다 (반대쪽 팔이 바뀌었을 수 있음) → 제외'); continue
        chg[k] = m * 255; polys = [np.array(trace[k], np.float64) * K] if k in trace else auto_polys(m)
        arm = cut_arm(al, pa, polys, [np.array(trace[k + '_hole'], np.float64) * K] if k + '_hole' in trace else [])
        hb = hand_box(al, k); e, w = up_joints(arm[..., 3], hb); o = jt.get(k, {}); e, w = o.get('elbow', e), o.get('wrist', w)
        if k == 'heart' and hb: ht = [round((hb[0] + hb[2]) / 2), round(hb[1] + 10)]
        names.append(k); imgs.append(uri(crop(arm), 'RGBA')); elbow.append(e); wrist.append(w); print(f'  팔꿈치 {e} 손목 {w}' + (' (윤곽 직접 지정)' if k in trace else ''))
        av = arm[..., 3:] / 255.; v = (arm[..., :3] * av + G * (1 - av)).astype(np.uint8)
        for q, c in ((e, (0, 0, 255)), (w, (255, 0, 0))): cv2.circle(v, (int(q[0] * K), int(q[1] * K)), 12, c, -1)
        prev.append(cv2.resize(v[y0:y1, x0:x1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    if not names: sys.exit('쓸 수 있는 포즈가 없습니다')
    if a.heart_tip: ht = [float(v) for v in a.heart_tip.split(',')]
    if ht: print('손하트 끝:', ht)
    out = {'rect': [x0 / K, y0 / K, x1 / K, y1 / K], 'w': x1 - x0, 'h': y1 - y0, 'names': names, 'img': imgs, 'low': uri(crop(low), 'RGBA', 88),
           'joints': {'shoulder': sh, 'lowElbow': le, 'elbow': elbow, 'wrist': wrist}}
    out['heartTip'] = ht or [(x0 + x1) / 2 / K, 640]
    save_json(os.path.join(W, f'pose_{a.side}.json'), out)
    cv2.imwrite(os.path.join(W, f'check_pose_{a.side}.png'), np.vstack([np.hstack(r + [np.full_like(prev[0], 255)] * (3 - len(r))) for r in (prev[:3], prev[3:]) if r]))
    # 몸통만 / 내린 팔까지 겹친 모습 (오른쪽이 기본 그림과 같아야 함)
    t = compose_torso(base, torso, vis); f = lambda im, bg: im[..., :3] * (im[..., 3:] / 255.) + bg * (1 - im[..., 3:] / 255.); bg = np.full(t.shape[:2] + (3,), G, np.float32)
    lay = f(t, f(low, bg)); cv2.imwrite(os.path.join(W, 'check_torso.png'), cv2.resize(np.hstack([f(t, bg), lay]).astype(np.uint8), None, fx=.4, fy=.4, interpolation=cv2.INTER_AREA))
    print(f'겹친 모습과 기본 그림의 차이(평균) {np.abs(lay - f(base, bg)).mean():.2f} (2보다 크면 check_torso.png 확인)')
    cfg.setdefault('poses', {})[a.side] = {'joints': out['joints'], 'heartTip': out['heartTip']}
    cfg['stage'] = max(cfg.get('stage', 1), 4); save_config(a.proj, cfg)
    print(f'완료: work/check_pose_{a.side}.png(빨강 = 팔꿈치, 파랑 = 손목)와 work/check_torso.png를 확인하세요')


if __name__ == '__main__':
    main()
