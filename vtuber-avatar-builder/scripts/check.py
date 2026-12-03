"""결과 점검: check.js(브라우저 스크린샷) 실행 후 한 장으로 모아 out/check.png 저장
사용: python check.py --proj PROJ
"""
import argparse, os, sys, json, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--proj', required=True); a = ap.parse_args()
    js = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check.js')
    r = subprocess.run(['node', js, os.path.abspath(a.proj)], capture_output=True, text=True, timeout=900, cwd=os.path.dirname(js))
    print(r.stdout.strip()[-2000:]); print(r.stderr.strip()[-800:])
    lf = os.path.join(a.proj, 'work', 'check', 'list.json')
    if not os.path.exists(lf): return
    items = json.load(open(lf)); tiles = []
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 18)
    except Exception: font = ImageFont.load_default()
    for n, f in items:
        im = Image.open(f).convert('RGB'); im.thumbnail((260, 300)); t = Image.new('RGB', (260, 324), 'white'); t.paste(im, ((260 - im.width) // 2, 24))
        ImageDraw.Draw(t).text((6, 2), n, fill=(200, 0, 0), font=font); tiles.append(t)
    cols = 6; rows = (len(tiles) + cols - 1) // cols; sheet = Image.new('RGB', (260 * cols, 324 * rows), 'white')
    for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * 260, (i // cols) * 324))
    out = os.path.join(a.proj, 'out', 'check.png'); sheet.save(out); print('저장:', out)


if __name__ == '__main__':
    main()
