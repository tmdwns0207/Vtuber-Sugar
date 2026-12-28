#!/bin/bash
# 각설탕 3D 모델 다시 만들기 (Blender 5.1, Python + numpy + opencv 필요)
# 사용: bash build.sh  (QUICK=1 이면 점검용 촬영 생략)   결과: ../gaksultang.vrm, ../model.js, work/d3/cmp.png(원화 비교), work/d3/sheet.png(여러 각도)
set -eo pipefail
H="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"; W="$H/work"; O="${OUT:-$H/..}"; mkdir -p "$W/d3/tex"
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.1/blender.exe}"; export PYTHONIOENCODING=utf8
cp "$H"/*.py "$W/d3/"; cp -r "$H/art" "$W/d3/"; cd "$W/d3"; rm -f raw.glb
python tex.py "$W"; python art.py; python tex.py "$W"   # 옷감 → 원화 부품 → 얼굴
cat p1_head.py p2_body.py p3_rig.py p4_cam.py p5_export.py > all.py
"$BL" --background --python all.py -- "$W" ${QUICK:+--quick} 2>&1 | grep -E "Error|line [0-9]+|OK"
[ -n "$QUICK" ] || python sheet.py "$W"; python cmpf.py; python vrm.py "$W" "$O/gaksultang.vrm"
python -c "import base64,sys;open(sys.argv[2],'w').write('window.VRM_B64=\"'+base64.b64encode(open(sys.argv[1],'rb').read()).decode()+'\";')" "$O/gaksultang.vrm" "$O/model.js"
