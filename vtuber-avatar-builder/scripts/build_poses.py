"""4단계: 손동작 포즈 6장 → 팔 교체 레이어 (그림 오른쪽 팔 = R, 왼쪽 팔 = L)

사용: python build_poses.py --proj PROJ --side R --images 폴더 [--no-upscale]
       [--wave-piv x,y] [--wave-box x0,y0,x1,y1] [--heart-tip x,y]
  wave-piv  : 손 흔들기 그림의 손목 중심(회전축), wave-box: 손 흔들기 손이 들어가는 사각형, heart-tip: 손하트 손가락 끝
  빼면 손 색으로 자동 추정한 값을 쓰고 화면에 출력한다(check_pose_*.png로 확인, 틀리면 grid.py로 재서 다시 실행).
결과: work/pose_R.json 또는 pose_L.json, work/check_pose_R.png
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from PIL import Image

RECT_Y0 = 380


def skin_mask(img, skin_bgr, tol=34):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    s = cv2.cvtColor(np.uint8([[skin_bgr]]), cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)
    d = np.linalg.norm((lab - s) * np.array([0.5, 1.0, 1.0], np.float32), axis=2)   # 밝기 차이는 덜 따짐 (손의 그림자 허용)
    return d < tol


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--side', choices=['R', 'L'], required=True)
    ap.add_argument('--images', required=True); ap.add_argument('--no-upscale', action='store_true')
    ap.add_argument('--wave-piv'); ap.add_argument('--wave-box'); ap.add_argument('--heart-tip')
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj)
    found = find_images(a.images, POSE_KEYS); print('찾은 그림:', {k: os.path.basename(v) for k, v in found.items()})
    if len(found) < 6: print('주의: 빠진 포즈는 손동작이 바뀌지 않습니다:', [k for k in POSE_KEYS if k not in found])
    n = cv2.imread(os.path.join(P['work'], 'neutral.png')); rx, ry = rig_grid()
    base_a = np.array(Image.open(os.path.join(P['work'], 'tex.webp')))[..., 3]
    R = a.side == 'R'
    zone = ((rx > 820) if R else (rx < 673)) & (ry > RECT_Y0)
    head = (((rx - 752) / 300) ** 2 + ((ry - 470) / 260) ** 2) < 1
    skin = n[int(560 * K), int(690 * K)].astype(np.uint8)   # 볼 피부색 (손 찾기에 씀)
    x0, x1 = (int(round(880 * K)), TW) if R else (0, TW - int(round(880 * K)))
    y0, y1 = int(round(RECT_Y0 * K)), TH
    imgs, masks, vis, al_wave, al_heart = [], [], [], None, None
    chg = {}; raw_masks = []
    for k in POSE_KEYS:
        if k not in found:
            imgs.append(uri(np.zeros((y1 - y0, x1 - x0, 4), np.uint8), 'RGBA')); masks.append(uri(np.zeros((y1 - y0, x1 - x0, 3), np.uint8), 'RGB')); continue
        al, cc = align_affine(n, to_texture_size(read_rgb(found[k]), not a.no_upscale), ~(zone & ~head)); print(f'{k} 정렬 일치도 {cc:.4f}')
        if k == 'wave': al_wave = al
        if k == 'heart': al_heart = al
        if k in ('wave', 'heart'): cv2.imwrite(os.path.join(P['work'], f'pose_{a.side}_{k}.png'), al)   # 손목·손끝 측정용
        d = cv2.GaussianBlur(np.abs(al.astype(np.float32) - n.astype(np.float32)).max(2), (0, 0), 2.5)
        m = ((d > 30) & zone & ~head).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        nl, lab, st, _ = cv2.connectedComponentsWithStats(m); keep = [i for i in range(1, nl) if st[i, 4] > 4000]
        if not keep: print(f'  주의: {k}에서 바뀐 팔을 찾지 못했습니다 (반대쪽 팔이 바뀌었을 수 있음)')
        m = np.isin(lab, keep).astype(np.uint8) * 255; chg[k] = m.copy()
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
        ff = m.copy(); mk = np.zeros((TH + 2, TW + 2), np.uint8); cv2.floodFill(ff, mk, (0, 0) if R else (TW - 1, 0), 255); m = m | cv2.bitwise_not(ff)
        m = cv2.dilate(m, np.ones((15, 15), np.uint8))
        rgba = cutout(al, bottom_open=False)
        extra = (base_a > 12) & (rgba[..., 3] < 128) & zone                       # 흰 소매처럼 색 차이가 작아 빠진 원래 팔
        m = np.maximum(m, cv2.dilate(extra.astype(np.uint8) * 255, np.ones((9, 9), np.uint8)))
        raw_masks.append(m.copy())
        m = cv2.GaussianBlur(m, (0, 0), 3)
        imgs.append(uri(rgba[y0:y1, x0:x1], 'RGBA')); masks.append(uri(np.dstack([m[y0:y1, x0:x1]] * 3), 'RGB', 85))
        v = al.copy(); v[m > 128] = (v[m > 128] * 0.55 + np.array([255, 0, 0]) * 0.45).astype(np.uint8); vis.append(cv2.resize(v, (300, 402)))
    # 손 흔들기 회전축·범위, 손하트 끝 (자동 추정 → 인자로 덮어씀)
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
    wv = None
    if a.wave_box and a.wave_piv:
        bx = [float(v) for v in a.wave_box.split(',')]; pv = [float(v) for v in a.wave_piv.split(',')]; wv = {'piv': pv, 'box': bx}
    elif al_wave is not None:
        hb = hand_box(al_wave, 'wave')
        if hb: wv = {'piv': [round((hb[0] + hb[2]) / 2), round(hb[3])], 'box': [round(hb[0] - 10), round(hb[1] - 5), round(hb[2] + 10), round(hb[3])]}; print('손 흔들기 자동 추정:', wv)
    ht = [float(v) for v in a.heart_tip.split(',')] if a.heart_tip else None
    if ht is None and al_heart is not None:
        hb = hand_box(al_heart, 'heart')
        if hb: ht = [round((hb[0] + hb[2]) / 2), round(hb[1] + 10)]; print('손하트 끝 자동 추정:', ht)
    out = {'rect': [x0 / K, y0 / K, x1 / K, y1 / K], 'w': x1 - x0, 'h': y1 - y0, 'names': POSE_KEYS, 'img': imgs, 'mask': masks}
    if ht: out['heartTip'] = ht
    if wv:
        # 손 흔들기 회전 지도: 손목 중심 원, 몸(옷·머리)은 제외, 가장자리는 넓게 서서히 (common.wave_grid)
        wv['mask'] = wave_grid(wv['piv'], wv['box'], base_a, cutout(al_wave), skin)
        out['wave'] = wv
        if R: out['handZone'] = [round(bx[0] - 35), round(min(440, bx[1] - 40)), round(pv[1] - 30), round(pv[1] + 470)]
    if raw_masks: out['arm'] = arm_grid(raw_masks)   # 포즈가 보이는 동안 머리 움직임에서 빼 줄 팔 영역
    save_json(os.path.join(P['work'], f'pose_{a.side}.json'), out)
    if vis: cv2.imwrite(os.path.join(P['work'], f'check_pose_{a.side}.png'), np.hstack(vis))
    cfg.setdefault('poses', {})[a.side] = {'wave': {k: v for k, v in (wv or {}).items() if k != 'mask'}, 'heartTip': ht}
    cfg['stage'] = max(cfg.get('stage', 1), 4); save_config(a.proj, cfg)
    print(f'완료: work/check_pose_{a.side}.png 확인 (파랑 = 교체되는 팔 영역)')


if __name__ == '__main__':
    main()
