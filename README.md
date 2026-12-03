# Vtuber-Sugar

웹캠 얼굴 추적으로 움직이는 **각설탕** VTuber 아바타와, 다른 캐릭터로도 같은 아바타를 만들 수 있는 Claude Code 스킬입니다.

![각설탕 아바타](gaksultang-vtuber/preview.png)

> Live2D 모델이 아니므로 VTube Studio에서는 열리지 않습니다. 한 장의 원화를 그물망 변형과 그림 교체로 움직이는 브라우저용 WebGL 리그이며, Chrome·Edge와 OBS 브라우저 소스에서 바로 씁니다.

## 바로 쓰기
1. `gaksultang-vtuber/index.html`을 Chrome 또는 Edge로 엽니다.
2. **[카메라 시작]**을 누르고 1~2초 정면을 봅니다.
3. OBS 설정·단축키·원격 조종·방송 이벤트 연동은 [`gaksultang-vtuber/README.md`](gaksultang-vtuber/README.md)를 보세요.

인터넷 없이 쓰는 **오프라인판**(추적 모델 내장)과 스킬 설치 파일은 **Releases**에 있습니다.

## 구성

```
gaksultang-vtuber/          각설탕 아바타
├── index.html              아바타 (그림·엔진 한 파일)
├── remote.html             원격 조종 창
├── README.md               사용 안내
├── art/                    제미나이 원본 그림 (기본·표정·손동작·입 모양·앞머리 없는 그림)
└── prompts/                제미나이 프롬프트와 첨부용 참고 그림

vtuber-avatar-builder/      아바타 제작 스킬 (Claude Code)
├── SKILL.md                진행 순서·측정·문제 해결
├── scripts/                단계별 스크립트 (setup.sh로 환경 준비)
├── assets/                 엔진·원격 조종 창·README 템플릿
├── references/             측정 가이드
└── evals/                  테스트 케이스
```

## 기능
얼굴 추적(고개·눈·시선·입·눈썹), 표정 10종(단축키·자동 인식·표정 인식 맞춤), 모음 립싱크, 손동작 6종(양팔, 카메라 인식), 머리카락·끈 물리, 마스코트, 원격 조종(OBS WebSocket), 방송 이벤트 반응, 저사양 모드, OBS용 설정 주소.

## 스킬로 다른 캐릭터 만들기
`vtuber-avatar-builder/` 폴더를 `~/.claude/skills/`에 복사하고(또는 Releases의 `.skill` 파일 설치) 처음 한 번 아래를 실행합니다.

```bash
bash ~/.claude/skills/vtuber-avatar-builder/scripts/setup.sh
```

그다음 Claude Code에 캐릭터 시트나 정면 일러스트를 올리고 "이 캐릭터로 버튜버 아바타 만들어줘"라고 요청하면, 단계마다 제미나이 프롬프트를 받아 그림을 만들어 올리는 방식으로 진행됩니다.
