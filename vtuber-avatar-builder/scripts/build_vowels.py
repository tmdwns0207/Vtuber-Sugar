"""4단계: 모음 입 모양 4장(이·우·에·오) → 입 레이어 13~16번

사용: python build_vowels.py --proj PROJ --images 폴더 [--no-upscale]
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--images', required=True); ap.add_argument('--no-upscale', action='store_true')
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj); rig = cfg['rig']
    found = find_images(a.images, VOWEL_KEYS); print('찾은 그림:', {k: os.path.basename(v) for k, v in found.items()})
    if len(found) < 4: sys.exit('이·우·에·오 4장이 모두 필요합니다')
    d = json.load(open(face_json_path(a.proj)))
    if len(d['layers']) < 13:   # 눈동자 레이어가 아직 없으면 빈 레이어로 자리만 채움 (엔진의 레이어 번호를 맞추기 위해)
        empty = uri(np.zeros((d['h'], d['w'], 4), np.uint8), 'RGBA')
        d['names'] = d['names'][:11] + ['sclera', 'iris']; d['layers'] = d['layers'][:11] + [empty, empty]
    ref = cv2.imread(os.path.join(P['work'], 'neutral.png'))
    rx, ry = rig_grid(); m = rig['mouth']
    keep = ~((np.abs(rx - m['cx']) < m['hw'] * 1.7) & (ry > m['cy'] - 60) & (ry < m['cy'] + 110))
    blink = cv2.imread(os.path.join(P['work'], 'face_blink.png'))
    x0, y0, x1, y1 = face_crop_box(); out = []
    for k in VOWEL_KEYS:
        al, cc = align_affine(ref, to_texture_size(read_rgb(found[k]), not a.no_upscale), keep); print(f'{k} 정렬 일치도 {cc:.4f}')
        c = al[y0:y1, x0:x1]; cv2.imwrite(os.path.join(P['work'], f'face_v_{k}.png'), c)
        mk = mouth_mask(c, blink, m)
        if mk.max() == 0: print(f'  주의: {k} 그림에서 입 모양을 찾지 못했습니다')
        out.append(uri(np.dstack([cv2.cvtColor(c, cv2.COLOR_BGR2RGB), mk]), 'RGBA', 92))
    d['names'] = d['names'][:13] + ['v_' + k for k in VOWEL_KEYS]; d['layers'] = d['layers'][:13] + out
    save_json(face_json_path(a.proj), d); print('완료')


if __name__ == '__main__':
    main()
