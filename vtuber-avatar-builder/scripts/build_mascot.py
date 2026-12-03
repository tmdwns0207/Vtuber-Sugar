"""(선택) 마스코트 표정 8장 → 마스코트 스프라이트

사용: python build_mascot.py --proj PROJ --images 폴더 [--name "마스코트 이름"]
그림 이름: idle/happy/wink/angry/sad/sleepy/sleep/surprised 또는 대기/기쁨/윙크/화남/슬픔/졸림/잠/놀람. 빠진 것은 대기 그림으로 채움
"""
import argparse, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import common
common.NAME_ALIASES.update({'대기': 'idle', '기쁨': 'happy', '잠': 'sleep', '잠자기': 'sleep', '놀람': 'surprised'})
KEYS = ['idle', 'happy', 'wink', 'angry', 'sad', 'sleepy', 'sleep', 'surprised']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--images', required=True); ap.add_argument('--name')
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj)
    found = find_images(a.images, KEYS); print('찾은 그림:', {k: os.path.basename(v) for k, v in found.items()})
    if 'idle' not in found: sys.exit('대기(idle) 그림은 꼭 필요합니다')
    C, Hb = 520, 470; sprites = {}
    for k in KEYS:
        im = read_rgb(found.get(k, found['idle'])); rgba = cutout(im)
        ys, xs = np.nonzero(rgba[..., 3] > 20); crop = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        s = Hb / crop.shape[0]; crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if crop.shape[1] > C - 20: s2 = (C - 20) / crop.shape[1]; crop = cv2.resize(crop, None, fx=s2, fy=s2, interpolation=cv2.INTER_AREA)
        can = np.zeros((C, C, 4), np.uint8); h, w = crop.shape[:2]; x = int(C * 0.41 - w / 2); x = max(0, min(C - w, x))
        can[C - 10 - h:C - 10, x:x + w] = crop
        sprites['mascot_' + k] = {'w': C, 'h': C, 'uri': uri(can, 'RGBA')}
    save_json(os.path.join(P['work'], 'mascot.json'), sprites)
    cfg.setdefault('rig', {})['mascot'] = True
    if a.name: cfg['rig']['mascotName'] = a.name
    save_config(a.proj, cfg); print('완료: work/mascot.json')


if __name__ == '__main__':
    main()
