"""모든 단계의 결과를 합쳐 아바타 파일을 만든다 (어느 단계에서든 실행 가능)

사용: python assemble.py --proj PROJ [--offline]
결과: out/index.html, out/remote.html, out/README.md, out/<id>-vtuber.zip
      --offline: out/index_offline.html + out/<id>-vtuber-offline.zip (얼굴 추적 라이브러리·모델 내장, 처음 한 번 인터넷에서 받아 캐시)
"""
import argparse, os, sys, json, subprocess, zipfile, shutil, urllib.request, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

MP_VER = '0.10.14'
CACHE = os.path.join(os.path.expanduser('~'), '.cache', 'vtuber-avatar-builder', 'mediapipe')


def rig_cfg(cfg):
    rig = dict(cfg.get('rig', {}))
    rig.update({'id': cfg.get('id', 'avatar'), 'name': cfg.get('name', '캐릭터')})
    rig.setdefault('mascotName', cfg.get('name', '캐릭터') + ' 마스코트')
    rig.setdefault('pinchName', cfg.get('pinchName', '물건 집기'))
    rig.setdefault('vector', False); rig.setdefault('mascot', False); rig.setdefault('spriteHands', False)
    rig.setdefault('hairParts', []); rig.setdefault('swing', [])
    rig.pop('iris', None)   # 빌드에만 쓰는 값
    if 'eyes' in rig and 'eyeEllipses' not in rig:   # 감은 눈 그림으로 넘어갈 눈 영역 = 눈 윤곽에서 계산
        ell = []
        for e in rig['eyes']:
            cx = (e['xs'][0] + e['xs'][-1]) / 2; t, l = min(e['top']), max(e['low'])
            ell.append([round(cx), round((t + l) / 2 - 22), round((e['xs'][-1] - e['xs'][0]) * 0.84), round((l - t) * 1.15)])
        rig['eyeEllipses'] = ell
    if 'eyeOfs' not in rig and 'eyeOfs' in cfg: rig['eyeOfs'] = cfg['eyeOfs']
    return rig


def texture_file(proj):
    """팔 층이 있으면 그 팔을 뺀 몸통 텍스처를 만들어 돌려줌 (tex.webp는 그대로 두므로 어느 단계든 다시 실행 가능)"""
    W = proj_paths(proj)['work']; j = lambda n: os.path.join(W, n); src = j('tex.webp'); sides = []
    for s in 'RL':
        if not os.path.exists(j(f'pose_{s}.json')): continue
        if 'joints' in json.load(open(j(f'pose_{s}.json'), encoding='utf-8')) and os.path.exists(j(f'arm_{s}.png')): sides.append(s)
        else: print(f'주의: pose_{s}.json은 예전 형식이라 손동작이 나오지 않습니다. build_poses.py를 --torso와 함께 다시 실행하세요')
    if not sides or not os.path.exists(j('torso.png')): return src
    from arms import compose_torso
    t = cv2.cvtColor(np.array(Image.open(src).convert('RGBA')), cv2.COLOR_RGBA2BGRA); torso = cv2.imread(j('torso.png'), cv2.IMREAD_UNCHANGED)
    for s in sides: t = compose_torso(t, torso, cv2.imread(j(f'arm_{s}.png'), 0) > 128)
    Image.fromarray(cv2.cvtColor(t, cv2.COLOR_BGRA2RGBA)).save(j('tex_torso.webp'), quality=92, method=6, exact=True); return j('tex_torso.webp')


def data_block(proj, cfg):
    W = proj_paths(proj)['work']; j = lambda n: os.path.join(W, n); out = []
    out.append('window.RIG_CFG=' + json.dumps(rig_cfg(cfg), ensure_ascii=False, separators=(',', ':')) + ';')
    out.append('window.ART_TEX="' + file_uri(texture_file(proj)) + '";')
    out.append('window.ART_HAIR=' + open(j('hair.json'), encoding='utf-8').read() + ';')
    for var, f in [('ART_FACE', 'face.json'), ('ART_BANGS', 'bangs.json'), ('ART_BROWS', 'brows.json'), ('ART_POSE', 'pose_R.json'), ('ART_POSE_L', 'pose_L.json'), ('SPRITES', 'mascot.json')]:
        if os.path.exists(j(f)): out.append(f'window.{var}=' + open(j(f), encoding='utf-8').read() + ';')
    if not os.path.exists(j('mascot.json')): out.append('window.SPRITES={};')
    return '\n'.join(out)


def features(proj):
    W = proj_paths(proj)['work']; has = lambda n: os.path.exists(os.path.join(W, n)); f = ['얼굴 추적·물리·깜빡임·립싱크']
    if has('face.json'):
        d = json.load(open(os.path.join(W, 'face.json'))); f.append('원화 표정 10종')
        if len(d['layers']) > 12: f.append('눈동자 분리')
        if len(d['layers']) > 16: f.append('모음 입 모양(아·이·우·에·오)')
        if len(d['layers']) > 18: f.append('깜빡임·말하기 중간 그림')
    if has('bangs.json'): f.append('앞머리 분리·눈썹 움직임')
    if has('pose_R.json'): f.append('관절 팔 손동작' + (' (양팔)' if has('pose_L.json') else ' (오른팔)'))
    if has('mascot.json'): f.append('마스코트')
    f += ['원격 조종', '방송 이벤트 반응', '저사양 모드']
    return ', '.join(f)


def fetch_mediapipe():
    os.makedirs(CACHE, exist_ok=True)
    files = {'bundle': 'vision_bundle.mjs', 'loader': 'wasm/vision_wasm_internal.js', 'wasm': 'wasm/vision_wasm_internal.wasm'}
    urls = {k: f'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@{MP_VER}/{v}' for k, v in files.items()}
    urls['face'] = 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'
    urls['gesture'] = 'https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task'
    emb = {}
    for k, u in urls.items():
        f = os.path.join(CACHE, k)
        if not os.path.exists(f) or os.path.getsize(f) < 1000:
            print('  받는 중', u); urllib.request.urlretrieve(u, f)
        emb[k] = base64.b64encode(open(f, 'rb').read()).decode()
    return emb


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); ap.add_argument('--offline', action='store_true')
    a = ap.parse_args(); P = proj_paths(a.proj); cfg = load_config(a.proj)
    if not os.path.exists(os.path.join(P['work'], 'tex.webp')): sys.exit('먼저 prepare_base.py를 실행하세요')
    tpl = open(os.path.join(SKILL_DIR, 'assets', 'rig_template.html'), encoding='utf-8').read()
    name, app = cfg.get('name', '캐릭터'), cfg.get('id', 'avatar') + '-rig'
    html = tpl.replace('/*@@RIG_DATA@@*/', data_block(a.proj, cfg)).replace('<title>VTuber 리그</title>', f'<title>{name} VTuber 리그</title>')
    open(os.path.join(P['out'], 'index.html'), 'w', encoding='utf-8').write(html)
    rem = open(os.path.join(SKILL_DIR, 'assets', 'remote_template.html'), encoding='utf-8').read()
    rem = rem.replace('__APP_ID__', app).replace('__NAME__', name).replace('__PINCH__', cfg.get('pinchName', '물건 집기'))
    open(os.path.join(P['out'], 'remote.html'), 'w', encoding='utf-8').write(rem)
    rd = open(os.path.join(SKILL_DIR, 'assets', 'README_template.md'), encoding='utf-8').read()
    rd = rd.replace('{{NAME}}', name).replace('{{APP_ID}}', app).replace('{{PINCH}}', cfg.get('pinchName', '물건 집기')).replace('{{FEATURES}}', features(a.proj))
    open(os.path.join(P['out'], 'README.md'), 'w', encoding='utf-8').write(rd)
    zname = os.path.join(P['out'], f"{cfg.get('id', 'avatar')}-vtuber.zip")
    with zipfile.ZipFile(zname, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in ['index.html', 'remote.html', 'README.md']: z.write(os.path.join(P['out'], f), f)
    print(f'완료: out/index.html ({os.path.getsize(os.path.join(P["out"], "index.html")) / 1e6:.1f}MB), remote.html, README.md, {os.path.basename(zname)}')
    if a.offline:
        emb = fetch_mediapipe()
        tag = '<script>\n// 캐릭터 설정과 그림 데이터'
        off = html.replace(tag, '<script>\n// 오프라인판: MediaPipe tasks-vision (Apache-2.0) 라이브러리·wasm·얼굴/손 모델 내장\nwindow.MP_EMBED=' + json.dumps(emb, separators=(',', ':')) + ';\n</script>\n' + tag, 1)
        off = off.replace(f'<title>{name} VTuber 리그</title>', f'<title>[오프라인] {name} VTuber 리그</title>')
        open(os.path.join(P['out'], 'index_offline.html'), 'w', encoding='utf-8').write(off)
        zo = os.path.join(P['out'], f"{cfg.get('id', 'avatar')}-vtuber-offline.zip")
        with zipfile.ZipFile(zo, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for f in ['index_offline.html', 'remote.html', 'README.md']: z.write(os.path.join(P['out'], f), f)
        print(f'오프라인판: out/index_offline.html ({os.path.getsize(os.path.join(P["out"], "index_offline.html")) / 1e6:.0f}MB), {os.path.basename(zo)}')


if __name__ == '__main__':
    main()
