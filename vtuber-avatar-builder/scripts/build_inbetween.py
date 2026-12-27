"""4단계(선택): 깜빡임·말하기의 중간 그림 2장 → 표정 레이어 17(거의 감긴 눈)·18(살짝 벌린 입). build_vowels.py 다음에 실행

사용: python build_inbetween.py --proj PROJ --narrow 거의감긴눈.png --small 작은입.png [--no-upscale]
결과: work/face.json, work/narrow_full.png, config.json의 rig.eyeNarrow(추정값 — grid.py로 확인하고 고친 뒤 assemble)
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *


def small_mouth(c, m):
    """피부와 다른 색의 가장 큰 덩어리 = 입 모양 알파"""
    H, W = c.shape[:2]; cx, cy = (m['cx'] - FACE_RECT[0]) * K, (m['cy'] - FACE_RECT[1]) * K; yy, xx = np.mgrid[0:H, 0:W]
    skin = np.median(c[int(cy - 26 * K):int(cy - 20 * K), int(cx - 17 * K):int(cx + 17 * K)].reshape(-1, 3), axis=0)
    a = ((np.abs(c.astype(np.float32) - skin).max(2) > 26) & (np.abs(xx - cx) < m['hw'] * .6 * K) & (np.abs(yy - cy) < 18 * K)).astype(np.uint8) * 255
    cs, _ = cv2.findContours(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); a[:] = 0
    if cs: cv2.drawContours(a, [max(cs, key=cv2.contourArea)], -1, 255, -1)
    return cv2.GaussianBlur(cv2.dilate(a, np.ones((3, 3), np.uint8)), (0, 0), 1.)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--narrow', required=True); ap.add_argument('--small', required=True); ap.add_argument('--no-upscale', action='store_true')
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj); rig = cfg['rig']; m = rig['mouth']; d = json.load(open(face_json_path(a.proj), encoding='utf-8'))
    if len(d['layers']) < 17: sys.exit('먼저 build_vowels.py를 실행하세요')
    ref = cv2.imread(os.path.join(P['work'], 'neutral.png')); rx, ry = rig_grid(); x0, y0, x1, y1 = face_crop_box()
    eye = (np.abs(rx - 752) < 210) & (ry > 400) & (ry < 560); mou = (np.abs(rx - m['cx']) < m['hw'] * 1.7) & (np.abs(ry - m['cy']) < 60); im = {}
    for k, f, bad in (('narrow', a.narrow, eye), ('small', a.small, mou)):
        im[k], cc = align_affine(ref, to_texture_size(read_rgb(f), not a.no_upscale), ~bad); print(f'{k} 정렬 일치도 {cc:.4f}')
    cv2.imwrite(os.path.join(P['work'], 'narrow_full.png'), im['narrow'])
    s = im['small'][y0:y1, x0:x1]; mk = small_mouth(s, m)
    if mk.max() == 0: print('주의: 작은 입 모양을 찾지 못했습니다')
    rgb = lambda c: cv2.cvtColor(c, cv2.COLOR_BGR2RGB)
    d['names'] = d['names'][:17] + ['eye_n', 'v_s']; d['layers'] = d['layers'][:17] + [uri(rgb(im['narrow'][y0:y1, x0:x1]), 'RGB'), uri(np.dstack([rgb(s), mk]), 'RGBA', 92)]
    save_json(face_json_path(a.proj), d)
    if 'eyeNarrow' not in rig:
        rig['eyeNarrow'] = [{'top': [round(t + (c - t) * .6) for t, c in zip(e['top'], e['closed'])], 'low': list(e['low'])} for e in rig['eyes']]; save_config(a.proj, cfg)
        print('rig.eyeNarrow에 추정값을 넣었습니다. 반드시 work/narrow_full.png를 grid.py로 보고 위 속눈썹 윗선(top)·아래 눈꺼풀(low)을 고치세요')
    print('완료')


if __name__ == '__main__':
    main()
