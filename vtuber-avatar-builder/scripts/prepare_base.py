"""1단계: 기본 그림 준비 — 정규화 배치 · 업스케일 · 배경 제거 · 머리카락 지도 · 기본 설정 파일

사용:
  python prepare_base.py --proj PROJ --image 정면상반신.png --eyes LX,LY,RX,RY --name 이름 --id 영문아이디 --desc "영문 캐릭터 설명"
  --eyes : 입력 그림의 픽셀 좌표로 두 눈동자 중심 (화면 왼쪽 눈, 오른쪽 눈). grid.py --coords pixel 로 측정
  --no-upscale : 업스케일 건너뜀(입력이 이미 2000px 이상이면 자동으로 건너뜀)

결과: work/neutral.png (텍스처 크기, 흰 배경 RGB) · work/tex.webp · work/hair.json · gemini/reference.png · config.json
입력 그림은 정면, 상반신(머리 위 여백 포함), 흰 배경이 가장 좋다. 캐릭터 시트(여러 방향 그림)라면 먼저 제미나이로 정면 상반신 그림을 만든다.
"""
import argparse, os, sys, shutil, math
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proj', required=True); ap.add_argument('--image', required=True); ap.add_argument('--eyes', required=True)
    ap.add_argument('--name', default='캐릭터'); ap.add_argument('--id', default='avatar'); ap.add_argument('--desc', default='my VTuber character')
    ap.add_argument('--no-upscale', action='store_true')
    a = ap.parse_args()
    P = proj_paths(a.proj)
    src = read_rgb(a.image)
    lx, ly, rx, ry = [float(v) for v in a.eyes.split(',')]
    # 업스케일: 눈 사이 거리가 텍스처 기준(약 250px)보다 많이 작으면 4배
    d_src = math.hypot(rx - lx, ry - ly)
    d_tex = math.hypot(STD_EYES[1][0] - STD_EYES[0][0], STD_EYES[1][1] - STD_EYES[0][1]) * K
    up = 1.0
    if not a.no_upscale and d_src < d_tex * 0.8 and max(src.shape[:2]) < 2600:
        print('업스케일 중… (CPU에서 1~3분)'); big = upscale(src); up = big.shape[1] / src.shape[1]; src = big
    lx, ly, rx, ry = lx * up, ly * up, rx * up, ry * up
    # 정규화: 두 눈 중심이 STD_EYES에 오도록 확대·이동 (회전은 하지 않음 — 그림 기울기는 그대로)
    s = d_tex / math.hypot(rx - lx, ry - ly)
    cx_src, cy_src = (lx + rx) / 2, (ly + ry) / 2
    cx_t = (STD_EYES[0][0] + STD_EYES[1][0]) / 2 * K; cy_t = (STD_EYES[0][1] + STD_EYES[1][1]) / 2 * K
    M = np.float32([[s, 0, cx_t - s * cx_src], [0, s, cy_t - s * cy_src]])
    norm = cv2.warpAffine(src, M, (TW, TH), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    # 그림 아래가 화면 끝까지 안 닿으면 경고 (상반신이 잘려 떠 있게 보임)
    bottom_src = (src.shape[0] * s + M[1, 2]) / K
    if bottom_src < RH - 5: print(f'  주의: 그림 아래쪽이 리그 화면 끝({RH})보다 위({bottom_src:.0f})에서 끝납니다. 허리 아래까지 있는 그림이면 더 자연스럽습니다.')
    top_src = M[1, 2] / K
    if top_src > 5: print(f'  참고: 그림 위쪽 여백 {top_src:.0f}px (흰 배경으로 채움)')
    cv2.imwrite(os.path.join(P['work'], 'neutral.png'), norm)
    rgba = cutout(norm, bottom_open=False)
    save_texture(a.proj, rgba)
    checker_preview(rgba, os.path.join(P['work'], 'check_cutout.png'))
    shutil.copy(os.path.join(P['work'], 'neutral.png'), os.path.join(P['gemini'], 'reference.png'))
    cfg = load_config(a.proj)
    cfg.update({'name': a.name, 'id': a.id, 'desc': a.desc, 'stage': max(cfg.get('stage', 1), 1),
                'normalize': {'scale': s, 'up': up, 'eyes_src': [lx / up, ly / up, rx / up, ry / up]}})
    rig = cfg.setdefault('rig', {})
    # 측정 전 임시값 (정규화 기준 배치에서의 평균 위치). measure 단계에서 실제 값으로 바꿀 것
    rig.setdefault('eyes', [
        {'xs': [585, 600, 615, 630, 645, 660, 675, 690, 697], 'top': [498, 486, 479, 474, 472, 472, 474, 482, 492], 'low': [505, 518, 527, 533, 535, 534, 531, 525, 515], 'closed': [516, 516, 518, 519, 519, 518, 517, 515, 514]},
        {'xs': [795, 808, 822, 836, 850, 864, 878, 892, 905], 'top': [500, 482, 470, 466, 465, 466, 470, 477, 488], 'low': [506, 514, 520, 522, 523, 522, 520, 515, 500], 'closed': [506, 508, 509, 509, 508, 507, 504, 501, 499]}])
    rig.setdefault('mouth', {'cx': 756, 'cy': 638, 'hw': 82})
    rig.setdefault('hairParts', []); rig.setdefault('swing', [])
    cfg.setdefault('measured', [])
    save_config(a.proj, cfg)
    print('완료: work/neutral.png, work/tex.webp, work/check_cutout.png(배경 제거 확인), gemini/reference.png')
    print(f'정규화 배율 {s:.3f}. 다음: grid.py로 눈 윤곽·입을 측정해 config.json rig.eyes / rig.mouth 를 채우세요.')


if __name__ == '__main__':
    main()
