"""VTuber 아바타 빌더 공통 함수.

좌표계
- 리그 좌표: 1493 x 2000 (엔진이 쓰는 원화 좌표, 설정 config.json의 모든 숫자)
- 텍스처 좌표: 1792 x 2401 (= 리그 좌표 x K). 모든 중간 그림(work/*.png)은 이 크기
- 새 캐릭터는 prepare_base.py에서 두 눈 중심이 STD_EYES 위치에 오도록 배치(정규화)한다.
  엔진의 머리 움직임·앞머리 분리 등 기본값이 이 배치에 맞춰져 있기 때문.
"""
import base64, io, json, os, sys, glob
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

RW, RH = 1493, 2000                 # 리그 좌표
TW, TH = 1792, 2401                 # 텍스처 크기
K = TW / RW
STD_EYES = ((641.0, 503.0), (850.0, 494.0))   # 정규화 기준: 화면 왼쪽 눈, 오른쪽 눈 중심 (리그 좌표)
FACE_RECT = [500, 360, 1010, 745]             # 표정 레이어 사각형 (리그 좌표, 정규화 배치 기준)
EXPR_KEYS = ['talk', 'blink', 'smile', 'laugh', 'wink', 'angry', 'shy', 'sad', 'surprise', 'sleepy', 'tease']
POSE_KEYS = ['wave', 'v', 'point', 'fist', 'heart', 'pinch']
VOWEL_KEYS = ['i', 'u', 'e', 'o']
# 사용자가 붙인 한글 파일 이름 → 키
NAME_ALIASES = {
    '말하기': 'talk', '눈감음': 'blink', '깜빡임': 'blink', '미소': 'smile', '활짝웃음': 'laugh', '웃음': 'laugh', '윙크': 'wink',
    '화남': 'angry', '부끄러움': 'shy', '슬픔': 'sad', '슬픔눈물': 'sad', '눈물': 'sad', '놀람': 'surprise', '졸림': 'sleepy',
    '장난': 'tease', '메롱': 'tease', '장난메롱': 'tease',
    '손흔들기': 'wave', '브이': 'v', '가리키기': 'point', '주먹': 'fist', '손하트': 'heart', '집기': 'pinch', '각설탕집기': 'pinch',
    '이': 'i', '우': 'u', '에': 'e', '오': 'o',
}
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ 프로젝트 파일
def proj_paths(proj):
    p = {k: os.path.join(proj, k) for k in ['src', 'work', 'out', 'gemini']}
    for v in p.values(): os.makedirs(v, exist_ok=True)
    p['config'] = os.path.join(proj, 'config.json')
    return p


def load_config(proj):
    f = os.path.join(proj, 'config.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}


def save_config(proj, cfg):
    json.dump(cfg, open(os.path.join(proj, 'config.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def save_json(path, obj):
    json.dump(obj, open(path, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)


def find_images(folder, keys):
    """폴더에서 키(영문, 예: smile) 또는 한글 이름(예: 미소, 왼팔_브이)이 붙은 그림을 찾아 {키: 경로}.
    앞에 붙은 번호·'왼팔'·'오른팔'·'left'·'right'·'L_'은 무시"""
    import re
    found = {}
    for f in sorted(glob.glob(os.path.join(folder, '**', '*'), recursive=True)):
        if not f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')): continue
        stem = os.path.splitext(os.path.basename(f))[0].lower()
        stem = re.sub(r'[\s_\-()]', '', stem)
        changed = True
        while changed:   # 앞에 붙은 번호·쪽 표시를 하나씩 뗌 (남는 게 없으면 멈춤)
            changed = False
            for pre in ('왼팔', '오른팔', 'left', 'right', 'gemini', 'up', 'src', 'v'):
                if stem.startswith(pre) and len(stem) > len(pre) and stem not in keys:
                    stem = stem[len(pre):]; changed = True
            m0 = re.match(r'^\d+', stem)
            if m0 and len(stem) > len(m0.group(0)): stem = stem[len(m0.group(0)):]; changed = True
        if stem.startswith('l') and stem[1:] in keys: stem = stem[1:]
        key = stem if stem in keys else None
        if key is None:
            for ko, k in sorted(NAME_ALIASES.items(), key=lambda kv: -len(kv[0])):
                if k in keys and (stem == ko or (len(ko) >= 2 and ko in stem)): key = k; break
        if key and key not in found: found[key] = f
    return found


# ------------------------------------------------------------------ 그림 입출력
def read_rgb(path):
    """투명 PNG는 흰 바탕에 합성해서 BGR로 읽음"""
    im = Image.open(path)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
    return cv2.cvtColor(np.array(im.convert('RGB')), cv2.COLOR_RGB2BGR)


def uri(arr, mode, q=90):
    buf = io.BytesIO(); Image.fromarray(arr, mode).save(buf, 'WEBP', quality=q, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


def file_uri(path):
    return 'data:image/webp;base64,' + base64.b64encode(open(path, 'rb').read()).decode()


# ------------------------------------------------------------------ 업스케일 (선택: torch + spandrel + Real-ESRGAN anime 모델)
def upscale(bgr, model_path=None, tile=256, pad=16):
    """4배 업스케일. 모델이나 라이브러리가 없으면 고품질 보간으로 대체"""
    model_path = model_path or os.environ.get('ESRGAN_MODEL') or os.path.join(SKILL_DIR, 'models', 'RealESRGAN_x4plus_anime_6B.pth')
    try:
        import torch
        from spandrel import ModelLoader
        if not os.path.exists(model_path): raise FileNotFoundError(model_path)
    except Exception as e:
        print('  (업스케일 모델 없음 → 보간으로 대체:', e, ')')
        return cv2.resize(bgr, None, fx=4, fy=4, interpolation=cv2.INTER_LANCZOS4)
    global _ESR
    if '_ESR' not in globals():
        torch.set_num_threads(max(1, os.cpu_count() or 4))
        _ESR = ModelLoader().load_from_file(model_path).eval()
    img = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    H, W = img.shape[:2]; sc = _ESR.scale
    res = np.zeros((H * sc, W * sc, 3), np.float32)
    for y in range(0, H, tile):
        for x in range(0, W, tile):
            y0, x0, y1, x1 = max(y - pad, 0), max(x - pad, 0), min(y + tile + pad, H), min(x + tile + pad, W)
            t = torch.from_numpy(img[y0:y1, x0:x1].transpose(2, 0, 1)).unsqueeze(0)
            with torch.no_grad(): o = _ESR(t).squeeze(0).clamp(0, 1).numpy().transpose(1, 2, 0)
            h, w = (min(y + tile, H) - y) * sc, (min(x + tile, W) - x) * sc
            res[y * sc:y * sc + h, x * sc:x * sc + w] = o[(y - y0) * sc:(y - y0) * sc + h, (x - x0) * sc:(x - x0) * sc + w]
    return cv2.cvtColor((res * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR)


def to_texture_size(bgr, up=True):
    """제미나이 결과(보통 900x1200 안팎)를 텍스처 크기로. up=True면 4배 업스케일 후 축소"""
    if up and max(bgr.shape[:2]) < 2000: bgr = upscale(bgr)
    return cv2.resize(bgr, (TW, TH), interpolation=cv2.INTER_AREA if bgr.shape[1] > TW else cv2.INTER_CUBIC)


# ------------------------------------------------------------------ 정렬
def _g(x): return cv2.GaussianBlur(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (0, 0), 2)


def align_affine(ref, im, mask=None):
    """im을 ref에 맞추는 아핀 정렬. mask(1 = 정렬에 쓰는 곳)는 바뀐 부분(표정·팔)을 빼는 데 씀. (정렬된 그림, 일치도)"""
    if im.shape[:2] != ref.shape[:2]: im = cv2.resize(im, (ref.shape[1], ref.shape[0]), interpolation=cv2.INTER_CUBIC)
    w = np.eye(2, 3, dtype=np.float32)
    m = np.ones(ref.shape[:2], np.uint8) if mask is None else mask.astype(np.uint8)
    try:
        cc, w = cv2.findTransformECC(_g(ref), _g(im), w, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-7), m, 5)
    except cv2.error as e:
        print('  정렬 실패 — 그림 구도가 기준과 너무 다릅니다:', e); cc = -1
    al = cv2.warpAffine(im, w, (ref.shape[1], ref.shape[0]), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    return al, float(cc)


def rig_grid():
    yy, xx = np.mgrid[0:TH, 0:TW]
    return xx / K, yy / K


# ------------------------------------------------------------------ 배경 제거
_SEG = None


def anime_seg(bgr, size=1024):
    """애니 캐릭터 분할(isnet-anime, ONNX). 없으면 None"""
    global _SEG
    path = os.environ.get('ANIME_SEG_MODEL') or os.path.join(SKILL_DIR, 'models', 'isnet-anime.onnx')
    try:
        import onnxruntime as ort
        if _SEG is None: _SEG = ort.InferenceSession(path, providers=['CPUExecutionProvider'])
    except Exception as e:
        print('  (애니 분할 모델 없음 → 테두리 채우기만 사용:', e, ')'); return None
    h, w = bgr.shape[:2]
    x = cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255, (size, size), interpolation=cv2.INTER_AREA)
    x = x - np.array([0.485, 0.456, 0.406], np.float32)
    out = _SEG.run(None, {_SEG.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    out = (out - out.min()) / max(1e-6, out.max() - out.min())
    return cv2.resize(out, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def drop_specks(alpha, min_px=2500):
    m = (alpha > 0.3).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n <= 2: return alpha
    big = np.zeros(n, bool); big[1:] = st[1:, 4] >= min_px
    keep = cv2.dilate(big[lab].astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return alpha * keep


def cutout(bgr, bottom_open=True):
    """흰 배경 제거 → RGBA(색 번짐 보정). ① 테두리에서 이어진 흰 배경 채우기 ② 애니 분할로 머리카락 사이에 갇힌 배경 제거 ③ 떨어진 점 제거
    bottom_open=False: 아래 테두리는 옷과 닿아 있다고 보고 양 끝에서만 채우기 시작"""
    H, W = bgr.shape[:2]
    im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)); work = im.copy(); KEY = (255, 0, 255)
    for x in range(0, W, 24):
        for y in ((0, H - 1) if (bottom_open or x < 70 or x > W - 70) else (0,)):
            if min(work.getpixel((x, y))) >= 244: ImageDraw.floodfill(work, (x, y), KEY, thresh=12)
    for y in range(0, H, 24):
        for x in (0, W - 1):
            if min(work.getpixel((x, y))) >= 244: ImageDraw.floodfill(work, (x, y), KEY, thresh=12)
    a = np.asarray(work).astype(np.int16); bg = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
    rgb = np.asarray(im).astype(np.float32); alpha = np.where(bg, 0.0, 1.0).astype(np.float32)
    inner = np.asarray(Image.fromarray((~bg).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))) > 0
    edge = (~bg) & (~inner); ea = np.clip((255 - rgb.min(axis=2)) / 45.0, 0, 1); alpha[edge] = np.maximum(ea[edge], 0.15)
    sg = anime_seg(bgr)
    if sg is not None: alpha = np.minimum(alpha, np.clip((sg - 0.15) / 0.5, 0, 1))
    alpha = drop_specks(alpha)
    a3 = alpha[..., None]; dec = np.where(a3 > 0.02, (rgb - (1 - a3) * 255) / np.maximum(a3, 1e-3), rgb)
    return np.dstack([np.clip(dec, 0, 255), alpha * 255]).astype(np.uint8)


def hair_mask_json(rgba):
    """머리카락 흔들림 영역 지도 (리그 좌표 8px 격자). 얼굴 타원 바깥 + 머리 영역 + 목 위"""
    sm = cv2.resize(rgba, (RW, RH), interpolation=cv2.INTER_AREA)
    al = sm[..., 3]; yy, xx = np.mgrid[0:RH, 0:RW]
    head = (((xx - 752) / 440.0) ** 2 + ((yy - 430) / 430.0) ** 2) < 1
    face = (((xx - 752) / 150.0) ** 2 + ((yy - 560) / 165.0) ** 2) < 1
    hairish = (al > 128) & head & ~face & (yy < 720)
    mask = Image.fromarray((hairish * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))
    G = 8; gw, gh = RW // G + 1, RH // G + 1
    mk = np.asarray(mask.resize((gw, gh), Image.BILINEAR)).astype(np.uint8)
    return {'gw': gw, 'gh': gh, 'b64': base64.b64encode(mk.tobytes()).decode()}


def save_texture(proj, rgba):
    p = proj_paths(proj)
    Image.fromarray(rgba, 'RGBA').save(os.path.join(p['work'], 'tex.webp'), quality=90, method=6)
    save_json(os.path.join(p['work'], 'hair.json'), hair_mask_json(rgba))


def checker_preview(rgba, path, scale=0.33):
    bg = np.full(rgba.shape[:2] + (3,), (60, 170, 70), np.uint8)
    a = rgba[..., 3:4].astype(np.float32) / 255
    out = (rgba[..., :3].astype(np.float32) * a + bg * (1 - a)).astype(np.uint8)
    cv2.imwrite(path, cv2.resize(cv2.cvtColor(out, cv2.COLOR_RGB2BGR), None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA))


# ------------------------------------------------------------------ 얼굴 레이어
def face_crop_box():
    x0, y0, x1, y1 = [int(round(v * K)) for v in FACE_RECT]
    return x0, y0, x1, y1


def mouth_mask(img, ref_closed, mouth):
    """img(얼굴 레이어 크기)에서 ref_closed(다문 입)와 달라진 입 모양 → 알파(0~255). mouth = rig.mouth"""
    H, W = ref_closed.shape[:2]
    diff = cv2.GaussianBlur(np.abs(img.astype(np.float32) - ref_closed.astype(np.float32)).max(2), (0, 0), 1.2)
    cx, cy, hw = mouth['cx'], mouth['cy'], mouth.get('hw', 82)
    x0, x1 = int((cx - hw * 0.82 - FACE_RECT[0]) * K), int((cx + hw * 0.85 - FACE_RECT[0]) * K)
    y0, y1 = int((cy - 30 - FACE_RECT[1]) * K), int((cy + 90 - FACE_RECT[1]) * K)
    box = np.zeros((H, W), np.uint8); box[max(0, y0):y1, max(0, x0):x1] = 1
    m = ((diff > 30) & (box > 0)).astype(np.uint8) * 255
    if m.sum() == 0: return m
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    ff = m.copy(); mk = np.zeros((H + 2, W + 2), np.uint8); cv2.floodFill(ff, mk, (0, 0), 255); m = m | cv2.bitwise_not(ff)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); keep = 1 + np.argmax(st[1:, 4]); m = np.where(lab == keep, 255, 0).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8)); return cv2.GaussianBlur(m, (0, 0), 1.5)


def face_json_path(proj): return os.path.join(proj_paths(proj)['work'], 'face.json')


def bangs_zone_shift(neutral, nobangs, zone, eye_top):
    """앞머리 구역을 '앞머리 없는 그림에서 이마 피부가 드러나는 곳' 근처로 좁히고, 미끄러짐 지도를 만든다.
    미끄러짐은 구역 가장자리에서 0 → 안쪽으로 갈수록 1. 가장자리에서 앞머리층과 뒷머리가 같은 위치라 가닥이 끊겨 보이지 않음.
    zone: 기존 구역(0~1, 텍스처 크기). 돌려줌: (새 구역, 미끄러짐 지도 json)"""
    rx, ry = rig_grid()
    lab = cv2.cvtColor(nobangs, cv2.COLOR_BGR2LAB).astype(np.float32)
    y0, y1 = int((eye_top - 75) * K), int((eye_top - 40) * K)
    skin_c = np.median(lab[y0:y1, int(705 * K):int(800 * K)].reshape(-1, 3), axis=0)
    d = np.linalg.norm((lab - skin_c) * np.array([0.5, 1.2, 1.2], np.float32), axis=2)
    fore = (((rx - 752) / 260) ** 2 + ((ry - eye_top + 40) / 190) ** 2) < 1
    skin = ((d < 16) & fore).astype(np.uint8) * 255
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab_, st, _ = cv2.connectedComponentsWithStats(skin)
    if n > 1:
        big = 1 + np.argmax(st[1:, 4]); skin = np.where(np.isin(lab_, [i for i in range(1, n) if st[i, 4] > st[big, 4] * 0.05]), 255, 0).astype(np.uint8)
    reach = cv2.dilate(skin, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(44 * K), int(44 * K))))   # 피부에서 약 22px 바깥까지(앞머리 뿌리 쪽)
    reach = cv2.GaussianBlur(reach.astype(np.float32) / 255, (0, 0), 8 * K)
    z = np.clip(zone * np.clip(reach * 1.4, 0, 1), 0, 1)
    dist = cv2.distanceTransform((z > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / K
    sh = np.clip(dist / 80.0, 0, 1); sh = cv2.GaussianBlur(sh * (2 - sh), (0, 0), 6 * K)   # 완만하게 (좁으면 가장자리 가닥이 눌려 보임)
    G = 8; gw, gh = RW // G + 1, RH // G + 1
    small = cv2.resize((sh * 255).astype(np.uint8), (gw, gh), interpolation=cv2.INTER_AREA)
    return z, {'gw': gw, 'gh': gh, 'b64': base64.b64encode(small.tobytes()).decode()}


def grid_json(mask_u8, G=8):
    """텍스처 크기 마스크(0~255) → 리그 좌표 8px 격자 지도 (엔진이 꼭짓점마다 읽음)"""
    gw, gh = RW // G + 1, RH // G + 1
    small = cv2.resize(mask_u8, (gw, gh), interpolation=cv2.INTER_AREA)
    return {'x0': 0, 'y0': 0, 'g': G, 'w': gw, 'h': gh, 'b64': base64.b64encode(small.astype(np.uint8).tobytes()).decode()}


def arm_grid(masks):
    """손동작 바뀐 팔 영역(여러 포즈 합집합) → 머리 움직임에서 빼 줄 영역 지도"""
    u = np.zeros_like(masks[0])
    for m in masks: u = np.maximum(u, m)
    u = cv2.dilate(u, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(40 * K), int(40 * K))))
    return grid_json(cv2.GaussianBlur(u, (0, 0), 12 * K))


def wave_grid(piv, box, base_alpha, pose_rgba=None, skin_bgr=None):
    """손 흔들기 회전 지도: 손목 중심 원 안에서 손과 그 둘레 배경은 1, 몸(옷·머리·얼굴)은 0, 가장자리는 넓게 서서히.
    가장자리가 넓어 손끝이 경계에 걸려 찢어지지 않고, 뒤의 후드도 휘지 않는다.
    몸 = 원래 그림에 몸이 있던 곳 + 포즈 그림에서 피부색이 아닌 곳(제미나이가 후드를 더 넓게 그린 경우).
    손목 근처는 회전해도 거의 안 움직이므로 손바닥 아래쪽이 몸으로 잡혀도 티가 나지 않음."""
    rx, ry = rig_grid()
    hand_len = max(box[3] - box[1], box[2] - box[0])
    dist = np.hypot(rx - piv[0], ry - piv[1])
    radial = 1 - np.clip((dist - hand_len * 1.05) / (hand_len * 0.45), 0, 1)
    above = np.clip((piv[1] - ry) / 70.0, 0, 1)
    body = base_alpha > 128
    if pose_rgba is not None and skin_bgr is not None:
        lab = cv2.cvtColor(cv2.cvtColor(pose_rgba[..., :3], cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2LAB).astype(np.float32)
        s = cv2.cvtColor(np.uint8([[skin_bgr]]), cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)
        notskin = np.linalg.norm((lab - s) * np.array([0.5, 1.0, 1.0], np.float32), axis=2) > 22
        body = body | ((pose_rgba[..., 3] > 128) & notskin & (dist > hand_len * 0.25))
        body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0   # 손의 윤곽선·그림자 조각은 버림
    body = cv2.GaussianBlur(cv2.erode((body * 255).astype(np.uint8), np.ones((5, 5), np.uint8)), (0, 0), 10 * K).astype(np.float32) / 255
    w = np.clip(radial * above * (1 - np.clip(body * 1.6, 0, 1)), 0, 1)
    return grid_json(cv2.GaussianBlur((w * 255).astype(np.uint8), (0, 0), 4 * K))
