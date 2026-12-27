---
name: vtuber-avatar-builder
description: Turns an uploaded VTuber character sheet or front illustration into a webcam-tracked 2D VTuber avatar that runs in the browser and in OBS (single index.html with face tracking, blinking, lip sync, expressions, hand gestures, hair physics, remote control, stream events, offline build). Works in stages and guides the user through making the extra artwork (expressions, no-bangs face, armless torso, arm poses, vowel mouths) in Google Gemini with ready-made prompts and reference images. Use this whenever someone uploads a character sheet, avatar sheet, 캐릭터 시트, 아바타 시트 or 일러스트 and wants a VTuber avatar, 버튜버 모델, 버튜버 아바타, webcam avatar, face-tracking avatar or an OBS avatar made from it — even if they say "Live2D-like", "움직이는 아바타", "방송용 캐릭터", or only ask to "make my character move with my camera".
---

# VTuber 아바타 빌더

캐릭터 그림 한 장으로 시작해, 제미나이로 만든 추가 그림을 받을 때마다 단계를 더해 가며 **브라우저에서 웹캠으로 움직이는 2D 아바타**(`index.html` 한 파일)를 만든다.
결과물은 Live2D가 아니다(VTube Studio에서 열리지 않음). 한 장의 원화를 그물망 변형 + 그림 교체로 움직이는 WebGL 리그이며, Chrome·Edge·OBS 브라우저 소스에서 바로 쓴다. 이 점을 처음에 사용자에게 분명히 알린다.

## 준비 (처음 한 번)

```bash
bash <스킬경로>/scripts/setup.sh          # 파이썬 가상환경 + 애니 분할 모델 + 업스케일 모델
```
이후 모든 파이썬 스크립트는 `<스킬경로>/.venv/bin/python`으로 실행한다(아래에서 `PY`). 업스케일이 너무 무거운 환경이면 `setup.sh --no-upscale`(그러면 제미나이 결과가 조금 덜 선명함).
브라우저 점검(`check.py`)은 Node + Playwright가 있을 때만 동작한다. 없으면 건너뛰고 사용자에게 직접 열어 보라고 한다.

## 작업 폴더

캐릭터마다 프로젝트 폴더 하나(`PROJ`, 예: `./<영문아이디>-vtuber`)를 쓴다. 스크립트가 알아서 만든다.
- `config.json`: 이름·설명·측정값(눈 윤곽·입·머리카락 가닥 등). 측정값은 모두 **리그 좌표(1493×2000)**.
- `work/`: 중간 결과와 확인용 그림(`check_*.png`). `gemini/`: 사용자에게 줄 프롬프트·참고 그림. `out/`: 완성 파일.

## 진행 순서

각 단계가 끝나면 `assemble.py`로 그때까지의 아바타를 만들어 바로 전달한다. 사용자는 단계마다 써 볼 수 있다.

### 0. 정보 확인 (먼저 질문)
그림을 보고, 아래 중 정해지지 않은 것만 묻는다(AskUserQuestion이 있으면 사용).
- 캐릭터 이름(화면 표시용), 영문 아이디(파일 이름용), **영문 외형 설명**(제미나이 프롬프트에 들어감: 머리색·눈색·옷의 특징을 한 줄로 — 직접 그림을 보고 초안을 써서 확인받는다).
- 올린 그림이 **정면 상반신 한 장**인지, 여러 방향이 그려진 **캐릭터 시트**인지.
- 어디까지 만들지: 기본(1단계)만 / 표정까지 / 전체.
- 손동작 '집기'로 들 물건(캐릭터 소품이 있으면 그것, 기본 "작은 하트 사탕"). 정해지면 `config.json`에 `"pinchName": "사탕 집기"`처럼 버튼 이름을 넣고, 포즈 프롬프트에 `--item "영문 물건 설명"`으로 넘긴다.
- 마스코트가 시트에 있으면 마스코트도 만들지.

### 0-1. 시트라면: 정면 기본 그림 만들기
```bash
$PY scripts/make_prompts.py --proj PROJ --stage front --sheet 시트.png --desc "영문 외형 설명"
```
`gemini/front/prompts.md`와 참고 그림을 사용자에게 보내고, 제미나이 결과를 받는다. 좋은 기본 그림의 조건: 정면, 머리 위 여백 + 허리 아래까지, **양팔은 아래로**, 입 다묾, 흰 배경.

### 1. 기본 리그 (그림 1장)
1. 눈동자 중심 측정: `$PY scripts/grid.py 그림.png --coords pixel --box x0,y0,x1,y1 --zoom 2 --out g.png`로 얼굴 주변 격자를 만들어 **직접 보고** 두 눈동자 중심 좌표를 읽는다.
2. ```bash
   $PY scripts/prepare_base.py --proj PROJ --image 그림.png --eyes LX,LY,RX,RY --name 이름 --id 아이디 --desc "영문 설명"
   ```
   두 눈이 기준 위치에 오도록 크기·위치를 맞추고(정규화), 업스케일·배경 제거·머리카락 지도를 만든다. `work/check_cutout.png`(초록 바탕)로 배경 제거를 확인한다.
3. 눈 윤곽·입 측정 → `config.json`의 `rig.eyes`, `rig.mouth` (아래 '측정' 참고).
4. (선택) 바보털·삐친 머리·옆머리 가닥(`rig.hairParts`), 끈·장식(`rig.swing`) 측정.
5. `$PY scripts/assemble.py --proj PROJ` → `out/`을 전달. 이 단계는 그물망으로 눈을 감기고 입은 그려 넣는 방식이라 품질이 제한적임을 알리고, 표정 단계를 권한다.

### 2. 표정 11장 (가장 큰 품질 향상)
1. `$PY scripts/make_prompts.py --proj PROJ --stage expressions` → `gemini/expressions/`의 `prompts.md`·`reference.png`를 보내고 사용 방법(표정마다 새 대화, 참고 그림 1장 첨부, 파일 이름)을 설명한다.
2. 결과를 받으면(압축이면 새 빈 폴더에 풀기): `$PY scripts/build_expressions.py --proj PROJ --images 폴더`
   - 제미나이는 그림 전체를 새로 그리므로 **기본 그림이 '말하기 눈 + 눈감음 입' 합성으로 바뀐다**는 점을 사용자에게 알린다(그래야 표정이 바뀔 때 이음새가 없다).
   - 일치도가 0.9 아래인 그림은 구도가 바뀐 것이니 다시 만들어 달라고 한다.
3. **새 기본 그림에서 다시 측정**: 눈 윤곽(`top`·`low`), 감은 눈 선(`closed`, `work/face_blink.png`를 봄), 입(`mouth`), 눈동자 타원(`iris`).
4. `$PY scripts/build_eyes.py --proj PROJ` → `work/check_eyes.png` 확인(흰자 채움이 자연스러운지, 눈동자를 옮겼을 때 원래 눈동자가 남지 않는지). 흰자가 속눈썹을 덮으면 `--lash`를 키우고, 위쪽에 흰자가 덜 칠해지면 줄인다.
5. assemble → 전달.

### 3. 앞머리 분리 + 눈썹 (그림 1장)
`make_prompts.py --stage bangs` → 결과로 `build_bangs.py --proj PROJ --image 앞머리없음.png [--exclude 머리핀사각형]`.
기본은 **통째 방식**: 앞머리 구역의 원래 그림을 불투명하게 미끄러뜨려(가장자리에서는 0) 이마에 선이 절대 생기지 않는다. 앞머리 없는 그림은 눈썹을 떼어 내는 데 쓴다. 가닥 사이로 이마가 보이며 미끄러지는 효과를 원하면 `--layered`(밝은 머리카락이면 아래층 머리선이 비칠 수 있음).
`work/check_bangs.png`: 왼쪽 빨강이 앞머리 전체를 덮어야 하고, 오른쪽(앞머리를 옮긴 모습)에 이중 윤곽이 없어야 한다. 앞머리와 함께 움직이면 안 되는 머리 장식은 `--exclude x0,y0,x1,y1`(리그 좌표)로 뺀다.

### 4. 손동작·모음 입 모양
- 손동작: 팔을 **관절(어깨·팔꿈치·손목)로 움직이는 층**으로 나눈다. 순서대로:
  1. `--stage torso` → 양팔을 뺀 몸통 1장을 받는다(없으면 손동작을 만들 수 없음).
  2. `--stage poses`(그림 오른쪽 팔, 6장) → `build_poses.py --side R --images 폴더 --torso 몸통.png`. 양팔을 원하면 `--stage poses_left` → `--side L`(카메라에서 든 손 쪽으로 나옴, `--torso`는 다시 안 줘도 됨).
  3. `work/check_torso.png`를 **직접 본다**: 왼쪽은 이 팔이 빠진 몸통, 오른쪽은 내린 팔까지 겹친 모습으로 원래 그림과 같아야 한다.
  4. `work/check_pose_R.png`(L도)를 **직접 본다**: 초록 바탕에 팔만 깨끗이 남아야 한다. 자동 윤곽은 출발점일 뿐이라 옷 조각이 딸려 오거나 팔이 파인 포즈가 흔히 나온다. 그런 포즈는 `grid.py PROJ/work/pose_R_<이름>.png`로 팔 바깥 윤곽을 한 바퀴 읽어 `trace.json`에 적고 `--trace`로 다시 실행한다(선에서 15px 안쪽이면 자동으로 먹선에 붙음. 형식은 `references/measure.md`).
  5. 같은 그림에서 빨강(팔꿈치)·파랑(손목) 점을 확인하고 40px 넘게 틀리면 `--joints`로 고친다. 손하트 끝은 `--heart-tip`.
- 모음: `--stage vowels`(이·우·에·오 4장) → `build_vowels.py`.
- (선택) 중간 그림: `--stage inbetween`(거의 감긴 눈·살짝 벌린 입 2장) → `build_inbetween.py --narrow 거의감긴눈.png --small 작은입.png`. 깜빡임과 말하기가 부드러워진다. 끝난 뒤 `work/narrow_full.png`에서 `rig.eyeNarrow`를 측정한다.

### 5. 마무리
- (선택) 마스코트: `make_prompts.py --stage mascot --sheet 마스코트가있는그림` → `build_mascot.py --images 폴더 --name 이름`.
- `$PY scripts/assemble.py --proj PROJ --offline` (오프라인판은 추적 모델 내장, 약 33MB. 처음 한 번 인터넷에서 받아 캐시).
- `$PY scripts/check.py --proj PROJ` → `out/check.png`를 **직접 보고** 확인한 뒤 사용자에게도 보낸다. 출력의 `ok`가 false이면(오류 또는 그물망 접힘) 원인을 찾아 고친다.

## 측정 (가장 중요한 부분)

측정값이 틀리면 깜빡일 때 눈이 이상하게 눌리거나 입이 엉뚱한 곳에서 열린다. **추측하지 말고 격자 그림을 직접 보고** 읽는다.
```bash
$PY scripts/grid.py PROJ/work/neutral.png --box 565,430,930,560 --zoom 3 --overlay PROJ/config.json --out PROJ/work/grid_eyes.png
```
`--overlay`는 현재 측정값을 겹쳐 그린다(자홍 = top, 주황 = low, 하늘 = closed, 노랑 = iris, 빨강 = 입). 겹친 선이 그림과 맞을 때까지 고치고 다시 그린다. 정규화 덕분에 기본값이 이미 근처에 있으므로 보통 몇 px만 고친다. 자세한 기준은 `references/measure.md`를 읽는다.

## 사용자에게 전달할 때

- 단계마다 `out/` 압축 파일, `out/check.png`(또는 주요 스크린숏)를 보낸다. 사용법은 `out/README.md`에 있다.
- 제미나이 요청 때는 `gemini/<단계>/prompts.md`와 `reference.png`를 보내고, "그림마다 새 대화 · 참고 그림 1장 첨부 · 프롬프트 통째로 붙여 넣기 · 여러 번 만들어 고르기 · 파일 이름 규칙"을 짧게 안내한다.
- 테스트 환경에 실제 카메라·GPU·OBS가 없으면 그 사실을 알리고, 써 보고 어색한 점을 알려 달라고 한다.

## 자주 생기는 문제

| 증상 | 원인·해결 |
|---|---|
| 정렬 일치도 < 0.9 | 제미나이가 구도·크기를 바꿈 → 그 그림만 다시 만들기 |
| 표정이 바뀔 때 얼굴 밖이 흔들림 | 11장 중 한 장이 많이 다름 → 그 표정을 다시 만들기 |
| 깜빡일 때 눈이 위로 찌그러짐 | `eyes.top`이 실제보다 위 / `closed`가 틀림 → 재측정 |
| 입이 엉뚱한 곳에서 열림·입 선 양끝이 남음 | `mouth.cy`·`hw` 재측정 |
| 앞머리가 비쳐 보이거나 이마가 두 겹 | 앞머리 없는 그림의 이마 색이 너무 다름 → 다시 만들기. 머리 장식이 이중이면 `--exclude` |
| 든 팔에 옷 조각이 붙어 나오거나 팔 가장자리가 파임 | 그 포즈만 `--trace`로 윤곽 지정 |
| 팔이 엉뚱한 곳에서 접히거나 손이 이상하게 꺾임 | `--joints`로 어깨·팔꿈치·손목 지정 |
| 손을 들 때 몸통 옆에 원래 팔이 남음 | `check_torso.png` 왼쪽 확인. 몸통 그림에 팔이 남았으면 다시 만들기 |
| "예전 형식" 안내가 나오고 손동작이 없음 | 이전 버전으로 만든 프로젝트 → 몸통 그림을 받아 `build_poses.py`를 다시 실행 |
| 초록 배경에 흰 테두리·점 | 애니 분할 모델이 없음(setup.sh 확인) |
| 고개를 크게 돌리면 얼굴이 잘림 | `check.py`의 `fold` 값이 0.25 아래 → 눈 위치 정규화(`--eyes`)가 틀렸는지 확인 |

엔진(템플릿)은 `assets/rig_template.html` 하나다. 캐릭터별 값은 모두 `config.json`의 `rig`(→ `window.RIG_CFG`)로 들어가며, 엔진 코드를 캐릭터마다 고치지 않는다. 엔진 기본값과 설정 항목 설명은 템플릿의 `const CFG = Object.assign({` 부분에 있다.
