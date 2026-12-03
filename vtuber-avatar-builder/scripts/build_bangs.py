"""3단계: 앞머리 없는 그림 → 앞머리 분리(아래층 이마) + 움직이는 눈썹

사용: python build_bangs.py --proj PROJ --image 앞머리없음.png [--no-upscale] [--exclude x0,y0,x1,y1 ...]
  --exclude : 앞머리와 함께 움직이면 안 되는 머리 장식(머리핀 등)의 사각형(리그 좌표). 여러 개 가능
필요한 측정값: rig.eyes (눈 윤곽) — 눈썹 위치와 앞머리 구역을 눈 위치에서 정함
결과: work/bangs.json, work/brows.json, work/check_bangs.png, (원래 그림의 흐린 눈썹 선을 지운) work/neutral.png·tex.webp
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--image', required=True)
    ap.add_argument('--no-upscale', action='store_true'); ap.add_argument('--exclude', nargs='*', default=[])
    ap.add_argument('--layered', action='store_true', help='앞머리 가닥만 떼어 아래층 이마 위로 미끄러뜨림(가닥 사이로 이마가 보임). 기본은 통째 방식: 선이 생기지 않음')
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj); rig = cfg['rig']
    n = cv2.imread(os.path.join(P['work'], 'neutral.png')); rx, ry = rig_grid()
    eL, eR = rig['eyes']; lx0, lx1, rx0, rx1 = eL['xs'][0], eL['xs'][-1], eR['xs'][0], eR['xs'][-1]
    eye_top = min(min(eL['top']), min(eR['top']))
    head = (((rx - 752) / 330) ** 2 + ((ry - 470) / 330) ** 2) < 1
    al, cc = align_affine(n, to_texture_size(read_rgb(a.image), not a.no_upscale), ~head); print(f'정렬 일치도 {cc:.4f}')
    # --- 눈썹: 눈 위쪽 상자에서 주변보다 어두운 선
    lum = al.astype(np.float32).mean(2); bgl = cv2.GaussianBlur(lum, (0, 0), 8); dark = np.clip((bgl - lum - 6) / 30, 0, 1)
    by0, by1 = eye_top - 72, eye_top - 18
    boxL = (rx > lx0 - 8) & (rx < lx1 + 10) & (ry > by0) & (ry < by1); boxR = (rx > rx0 - 10) & (rx < rx1 + 8) & (ry > by0) & (ry < by1)
    m = cv2.GaussianBlur(dark * (boxL | boxR), (0, 0), 0.7)
    bw = (m > 0.22).astype(np.uint8) * 255; bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    ff = bw.copy(); mk = np.zeros((TH + 2, TW + 2), np.uint8); cv2.floodFill(ff, mk, (0, 0), 255); bw = bw | cv2.bitwise_not(ff)
    nl, lab, st, cen = cv2.connectedComponentsWithStats(bw)
    keep = sorted(range(1, nl), key=lambda i: -st[i, 4])[:2]
    if len(keep) < 2: print('주의: 눈썹 2개를 찾지 못했습니다. 앞머리 없는 그림에 눈썹이 보이는지 확인하세요.')
    shape = np.isin(lab, keep).astype(np.uint8) * 255; shape = cv2.morphologyEx(shape, cv2.MORPH_OPEN, np.ones((1, 11), np.uint8))
    ba = cv2.GaussianBlur(cv2.dilate(shape, np.ones((3, 3), np.uint8)), (0, 0), 1.0)
    BR = [lx0 - 13, by0 - 10, rx1 + 13, by1 + 9]; bx0, by0p, bx1, by1p = [int(round(v * K)) for v in BR]
    cents = sorted([[float(cen[i][0] / K), float(cen[i][1] / K)] for i in keep]) or [[(lx0 + lx1) / 2, by0 + 25], [(rx0 + rx1) / 2, by0 + 25]]
    save_json(os.path.join(P['work'], 'brows.json'), {'rect': BR, 'uri': uri(np.dstack([cv2.cvtColor(al, cv2.COLOR_BGR2RGB), ba])[by0p:by1p, bx0:bx1], 'RGBA', 92), 'centers': cents})
    al_nb = cv2.inpaint(al, cv2.dilate(shape, np.ones((9, 9), np.uint8)), 7, cv2.INPAINT_TELEA)
    # --- 원래 그림에 비치는 흐린 눈썹 선 지우기 (새 눈썹이 겹쳐 두 줄로 보이지 않게)
    band = cv2.dilate(cv2.morphologyEx(shape, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8)), np.ones((int(7 * K), int(6 * K)), np.uint8))
    k = int(13 * K) | 1
    vc = np.stack([cv2.erode(cv2.dilate(n[..., c], np.ones((k, 1), np.uint8)), np.ones((k, 1), np.uint8)) for c in range(3)], -1)
    diff = (vc.astype(np.float32) - n.astype(np.float32)).mean(2); lumn = n.astype(np.float32).mean(2)
    line = np.clip((diff - 7) / 12, 0, 1) * (band > 0) * np.clip((lumn - 90) / 20, 0, 1)
    aa = cv2.GaussianBlur(line, (0, 0), 1.0)[..., None]
    n2 = (n * (1 - aa) + vc * aa).clip(0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(P['work'], 'neutral.png'), n2)
    rgba = cutout(n2, bottom_open=False); save_texture(a.proj, rgba)
    # --- 앞머리 구역: 이마 타원, 눈 높이 아래 제외, 관자놀이·귀 제외, 머리 장식 제외
    alpha = rgba[..., 3].astype(np.float32) / 255
    e = np.sqrt(((rx - 752) / 225) ** 2 + ((ry - 445) / 200) ** 2); zone = 1 - sm(0.85, 1.0, e)
    eyecol = sm(lx0 - 10, lx0 + 15, rx) * (1 - sm(rx1 + 0, rx1 + 25, rx)); zone *= 1 - eyecol * sm(eye_top - 22, eye_top - 4, ry)
    zone *= 1 - sm(eye_top + 115, eye_top + 155, ry)
    zone *= sm(lx0 - 30, lx0 + 20, rx) * (1 - sm(rx1 + 5, rx1 + 55, rx))
    for ex in a.exclude:
        x0, y0, x1, y1 = [float(v) for v in ex.split(',')]; zone *= 1 - sm(x0 - 30, x0, rx) * (1 - sm(x1, x1 + 25, rx)) * sm(y0 - 25, y0, ry) * (1 - sm(y1, y1 + 25, ry))
    zone *= alpha
    zone, shift = bangs_zone_shift(n2, al_nb, zone, eye_top)   # 이마가 드러나는 곳 근처로 좁히고 미끄러짐 지도 계산
    # 앞머리 정도: 앞머리 있는 그림과 없는 그림이 다른 곳 + 어두운 선
    d2 = cv2.GaussianBlur(np.abs(n2.astype(np.float32) - al_nb.astype(np.float32)).max(2), (0, 0), 1.2)
    # 색으로도 판단: 머리카락 색(정수리)과 이마 피부색(앞머리 없는 그림) 중 어느 쪽에 가까운지 (흰 머리 + 밝은 피부처럼 차이가 작아도 잡히게)
    labn = cv2.cvtColor(n2, cv2.COLOR_BGR2LAB).astype(np.float32); labs = cv2.cvtColor(al_nb, cv2.COLOR_BGR2LAB).astype(np.float32)
    hair_c = np.median(labn[int(250 * K):int(300 * K), int(690 * K):int(810 * K)].reshape(-1, 3), axis=0)
    skin_c = np.median(labs[int((eye_top - 70) * K):int((eye_top - 40) * K), int(700 * K):int(800 * K)].reshape(-1, 3), axis=0)
    wgt = np.array([0.6, 1.4, 1.4], np.float32)
    dh = np.linalg.norm((labn - hair_c) * wgt, axis=2); ds = np.linalg.norm((labn - skin_c) * wgt, axis=2)
    colorh = np.clip((ds - dh) / max(4.0, float(np.linalg.norm((hair_c - skin_c) * wgt)) * 0.5) + 0.5, 0, 1)
    hairness = np.maximum.reduce([sm(14, 34, d2), sm(170, 110, lumn), colorh * sm(4, 12, d2)])
    hairness = cv2.GaussianBlur(hairness, (0, 0), 0.8)
    R = [330, 170, 1180, 650]; x0, y0, x1, y1 = [int(round(v * K)) for v in R]
    if a.layered:   # 가닥만 분리: 아래층 = 앞머리 없는 그림. 반투명 가닥 사이로 아래층 머리선이 비칠 수 있음
        under = np.dstack([cv2.cvtColor(al_nb, cv2.COLOR_BGR2RGB), (zone * 255).astype(np.uint8)])[y0:y1, x0:x1]
        bang_a = (zone * hairness * 255).astype(np.uint8)[y0:y1, x0:x1]
    else:           # 통째 방식(기본): 앞머리 구역의 원래 그림을 불투명하게 미끄러뜨림 → 아래층이 비칠 일이 없어 선이 생기지 않음
        under = np.dstack([cv2.cvtColor(al_nb, cv2.COLOR_BGR2RGB), np.zeros(zone.shape, np.uint8)])[y0:y1, x0:x1]
        bang_a = (zone * 255).astype(np.uint8)[y0:y1, x0:x1]
    save_json(os.path.join(P['work'], 'bangs.json'), {'rect': R, 'w': x1 - x0, 'h': y1 - y0, 'under': uri(under, 'RGBA'), 'alpha': uri(np.dstack([bang_a] * 3), 'RGB'), 'shift': shift})
    # 미리보기: 빨강 = 앞머리로 떼어 낸 부분 / 아래층 / 앞머리를 오른쪽으로 14px 옮긴 모습
    z3 = zone[..., None]; base = n2 * (1 - z3) + al_nb * z3
    M = np.float32([[1, 0, int(14 * K)], [0, 1, -int(3 * K)]]); bn = cv2.warpAffine(n2, M, (TW, TH)); bb = cv2.warpAffine((zone * hairness).astype(np.float32), M, (TW, TH))[..., None]
    comp = base * (1 - bb) + bn * bb; vis = n2 * (1 - z3 * hairness[..., None] * 0.6) + np.array([0, 0, 255]) * z3 * hairness[..., None] * 0.6
    out = np.hstack([vis[y0:y1, x0:x1], base[y0:y1, x0:x1], comp[y0:y1, x0:x1]])
    cv2.imwrite(os.path.join(P['work'], 'check_bangs.png'), cv2.resize(out.astype(np.uint8), None, fx=0.45, fy=0.45))
    cfg['stage'] = max(cfg.get('stage', 1), 3); save_config(a.proj, cfg)
    print('완료: work/check_bangs.png 확인 (왼쪽 빨강 = 떼어 낸 앞머리, 가운데 = 아래층 이마, 오른쪽 = 앞머리 이동 시험)')
    print('눈썹 중심:', [[round(v) for v in c] for c in cents])


if __name__ == '__main__':
    main()
