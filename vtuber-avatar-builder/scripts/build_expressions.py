"""2단계: 표정 11장 → 표정 레이어 + 새 기본 그림

사용: python build_expressions.py --proj PROJ --images 제미나이결과폴더 [--no-upscale]
그림 이름: talk/blink/smile/laugh/wink/angry/shy/sad/surprise/sleepy/tease 또는 말하기/눈감음/미소/… (make_prompts 안내 참고)

제미나이는 표정만 바꾸지 않고 그림 전체를 새로 그리므로, 11장끼리는 거의 같지만 1단계 기본 그림과는 조금 다르다.
그래서 '말하기' 그림의 눈 + '눈감음' 그림의 입을 합친 그림을 새 기본 그림으로 쓴다(표정이 바뀌어도 이음새가 없음).
끝나면 새 기본 그림에서 눈 윤곽·입·눈동자를 다시 측정해야 한다(SKILL.md 측정 단계).
"""
import argparse, os, sys, shutil
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--images', required=True); ap.add_argument('--no-upscale', action='store_true')
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj); rig = cfg['rig']
    found = find_images(a.images, EXPR_KEYS)
    print('찾은 그림:', {k: os.path.basename(v) for k, v in found.items()})
    if 'talk' not in found or 'blink' not in found: sys.exit('말하기(talk)와 눈감음(blink) 그림은 꼭 필요합니다')
    ref = cv2.imread(os.path.join(P['work'], 'neutral.png'))
    rx, ry = rig_grid()
    face_zone = (((rx - 750) / 230) ** 2 + ((ry - 560) / 190) ** 2) < 1          # 표정이 바뀌는 곳은 정렬에서 뺌
    aligned = {}
    print('talk 정렬…'); t_img = to_texture_size(read_rgb(found['talk']), not a.no_upscale)
    aligned['talk'], cc = align_affine(ref, t_img, (~face_zone)); print(f'  일치도 {cc:.4f}')
    if cc < 0.9: print('  주의: 일치도가 낮습니다. 제미나이가 구도를 바꿨는지 확인하세요.')
    for k in EXPR_KEYS[1:]:
        if k not in found: continue
        im = to_texture_size(read_rgb(found[k]), not a.no_upscale)
        aligned[k], cc = align_affine(aligned['talk'], im, (~face_zone)); print(f'{k} 정렬 일치도 {cc:.4f}')
    # 새 기본 그림 = 말하기 + 눈감음의 입
    m = rig['mouth']; mm = np.zeros((TH, TW), np.float32)
    cv2.ellipse(mm, (round(m['cx'] * K), round((m['cy'] + 4) * K)), (round(m['hw'] * 1.22 * K), round(64 * K)), 0, 0, 360, 1, -1)
    mm = cv2.GaussianBlur(mm, (0, 0), 10 * K)[..., None]
    neutral = (aligned['talk'] * (1 - mm) + aligned['blink'] * mm).clip(0, 255).astype(np.uint8)
    old = os.path.join(P['work'], 'neutral.png')
    if not os.path.exists(os.path.join(P['work'], 'neutral_stage1.png')): shutil.copy(old, os.path.join(P['work'], 'neutral_stage1.png'))
    cv2.imwrite(old, neutral)
    rgba = cutout(neutral, bottom_open=False); save_texture(a.proj, rgba); checker_preview(rgba, os.path.join(P['work'], 'check_cutout.png'))
    shutil.copy(old, os.path.join(P['gemini'], 'reference.png'))
    # 얼굴 레이어 (없는 표정은 기본 얼굴로 채움 → 그 표정은 눈·입 변화 없이 효과 기호만)
    x0, y0, x1, y1 = face_crop_box()
    crops = {k: (aligned[k] if k in aligned else neutral)[y0:y1, x0:x1] for k in EXPR_KEYS}
    for k, c in crops.items(): cv2.imwrite(os.path.join(P['work'], f'face_{k}.png'), c)
    cv2.imwrite(os.path.join(P['work'], 'blink_full.png'), aligned['blink'])   # 감은 눈 선(closed) 측정용 (리그 좌표 격자로 볼 수 있는 크기)
    talk_a = mouth_mask(crops['talk'], crops['blink'], m)
    if talk_a.max() == 0: print('주의: 말하기 그림에서 벌린 입을 찾지 못했습니다. rig.mouth 위치를 확인하세요.')
    layers = [uri(np.dstack([cv2.cvtColor(crops['talk'], cv2.COLOR_BGR2RGB), talk_a]), 'RGBA', 92)]
    layers += [uri(cv2.cvtColor(crops[k], cv2.COLOR_BGR2RGB), 'RGB') for k in EXPR_KEYS[1:]]
    save_json(face_json_path(a.proj), {'rect': FACE_RECT, 'w': x1 - x0, 'h': y1 - y0, 'names': EXPR_KEYS, 'layers': layers})
    missing = [k for k in EXPR_KEYS if k not in found]
    cfg['stage'] = max(cfg.get('stage', 1), 2); cfg['missing_expressions'] = missing; save_config(a.proj, cfg)
    print('완료. 빠진 표정:', missing or '없음')
    print('다음: 새 기본 그림(work/neutral.png)과 work/face_blink.png로 눈 윤곽(top/low/closed)·입·눈동자(iris)를 측정 → build_eyes.py')


if __name__ == '__main__':
    main()
