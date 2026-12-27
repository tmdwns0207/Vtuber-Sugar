"""제미나이에서 만들 그림의 프롬프트·참고 그림 만들기

사용: python make_prompts.py --proj PROJ --stage expressions|bangs|torso|poses|poses_left|vowels|inbetween|front
  front       : 캐릭터 시트에서 정면 상반신 기본 그림을 뽑을 때 (참고 그림 = 사용자가 올린 시트)
  expressions : 표정 11장 (말하기·눈감음 포함)
  bangs       : 앞머리 없는 얼굴 1장 (앞머리 분리 + 눈썹 움직임)
  torso       : 양팔을 뺀 몸통 1장 (손동작에 필요. 팔을 관절로 움직이려고 몸통과 팔을 나눔)
  poses       : 그림 오른쪽 팔 손동작 6장
  poses_left  : 그림 왼쪽 팔 손동작 6장
  vowels      : 모음 입 모양 4장 (이·우·에·오)
  inbetween   : 거의 감긴 눈·살짝 벌린 입 2장 (선택, 깜빡임·말하기의 중간 모양)
결과: gemini/<stage>/prompts.md, 각 프롬프트 .txt, 첨부할 reference.png
"""
import argparse, os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_config, save_config, proj_paths

KEEP = ("Keep EVERYTHING else identical: the hair, hair accessories, face shape, outfit and all its details, the body, the pose, "
        "the framing, the colors and the lighting. Do not move, zoom, mirror or resize anything.")
TAIL = "\nNo text, no floating symbols or effects. Plain white background. Same resolution and aspect ratio as the input."

EXPR = [
    ('talk', '말하기', 'Neutral relaxed face, eyes open and looking at the viewer exactly like the original. The mouth is open mid-speech saying "ah": a medium-sized rounded opening showing the upper teeth and a little tongue. Keep the same teeth design as the character (for example small fangs, if the character has them).'),
    ('blink', '눈감음', 'Neutral face with both eyes gently closed. The upper eyelids rest on the lower lash line as soft downward-curving lines with the lashes; the eyelid skin is smooth. Keep the same calm closed-mouth expression as the original.'),
    ('smile', '미소', 'Soft, warm, gentle smile. The eyes are slightly narrowed because the cheeks are raised, the lower eyelids curve up a little, pupils still look at the viewer. The mouth is closed in a wider, softer upward curve. Gentle pink blush on both cheeks.'),
    ('laugh', '활짝 웃음', 'Big, happy, carefree laugh. Both eyes are closed in upward arcs (^ ^). The mouth is a wide open grin showing the upper teeth and the tongue inside. The cheeks are lifted, with a strong pink blush.'),
    ('wink', '윙크', 'Playful, confident wink. The eye on the LEFT side of the image stays open and looks at the viewer; the eye on the RIGHT side of the image is closed in an upward arc. The mouth is a cheeky, slightly lopsided grin, open just a little. Light pink blush.'),
    ('angry', '화남', 'Annoyed and angry. The eyebrows are sharply angled down toward the center. The upper eyelids are lowered into a glare, pupils slightly smaller, staring at the viewer. The mouth is a tight frown with the corners pulled down. No blush.'),
    ('shy', '부끄러움', 'Flustered and shy. The eyes are open but look away to the side and slightly down, eyebrows raised in the middle. The mouth is a small, wavy, embarrassed line. Strong pink blush across both cheeks and the nose, with short diagonal blush hatch lines on each cheek.'),
    ('sad', '슬픔·눈물', 'Sad and teary. The eyebrows are raised and pinched in the middle. The eyes are watery with tears welling along the lower lash line and a small tear drop at the outer corner of each eye. The mouth is a trembling, downturned frown. Faint pink around the eyes.'),
    ('surprise', '놀람', 'Shocked and surprised. The eyes are wide open with the upper eyelids raised, the irises fully visible, the pupils small. The eyebrows are raised high. The mouth is a small, round, open "o" shape. No blush.'),
    ('sleepy', '졸림', 'Very sleepy and drowsy. Heavy, half-closed, droopy eyelids cover the top half of the irises; the eyes look unfocused. Eyebrows relaxed and slightly lowered. The mouth is small and slightly open, like starting to yawn. Faint blush.'),
    ('tease', '장난(메롱)', 'Teasing and mischievous. The eye on the LEFT side of the image is closed in an upward arc, the eye on the RIGHT side of the image is open and looks at the viewer. The tip of the tongue sticks out playfully from the center of the mouth. Light pink blush.'),
]
POSE = [
    ('wave', '손흔들기', 'waving hello. The elbow is bent and the hand is raised to about shoulder height, open palm facing the viewer, fingers together and slightly spread.'),
    ('v', '브이', 'peace sign. The hand is raised to chest or shoulder height making a V sign with the index and middle fingers, palm facing the viewer, the other fingers folded with the thumb over them.'),
    ('point', '가리키기', 'pointing up. The forearm is raised and the index finger points straight up, the other fingers are curled into the palm.'),
    ('fist', '주먹', "cheerful 'fighting!' fist pump. The hand is raised in front of the chest in a firm fist, knuckles facing the viewer."),
    ('heart', '손하트', 'Korean finger heart. The hand is raised to chest height, the tips of the thumb and index finger crossed to form a small heart shape, the other fingers folded.'),
    ('pinch', '집기', 'showing a small object. The hand is raised to chest height, holding {item} between the thumb and index finger, presenting it to the viewer.'),
]
VOWEL = [
    ('i', '이', 'Sound: "ee" (Korean 이). The mouth is only slightly open and stretched wide horizontally, corners pulled toward the cheeks. Both rows of teeth visible and almost touching.'),
    ('u', '우', 'Sound: "oo" (Korean 우). The lips are pushed forward into a small, tight round pout with a tiny round opening in the center. No teeth visible.'),
    ('e', '에', 'Sound: "eh" (Korean 에). The mouth is half open and a little wide, showing the upper teeth, with a bit of the tongue at the bottom.'),
    ('o', '오', 'Sound: "oh" (Korean 오). The mouth is open in a medium, rounded vertical oval with rounded lips, a little of the upper teeth and the tongue visible inside.'),
]


def write(dirp, items, title, notes):
    os.makedirs(dirp, exist_ok=True)
    md = [f'# {title}\n'] + notes + ['']
    for i, (key, ko, text) in enumerate(items, 1):
        fn = f'{i:02d}_{ko}_{key}.txt'
        open(os.path.join(dirp, fn), 'w', encoding='utf-8').write(text + '\n')
        md.append(f'## {i}. {ko} — 결과 파일 이름: `{ko}.png` 또는 `{key}.png`\n\n```\n{text}\n```\n')
    open(os.path.join(dirp, 'prompts.md'), 'w', encoding='utf-8').write('\n'.join(md))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proj', required=True); ap.add_argument('--stage', required=True)
    ap.add_argument('--sheet', help='front 단계: 사용자가 올린 캐릭터 시트 경로')
    ap.add_argument('--item', default='one small red heart-shaped candy', help='손동작 "집기"로 들고 있을 물건(영문)')
    ap.add_argument('--desc', help='영문 캐릭터 외형 설명 (config.json에 저장되어 다음 단계에도 쓰임)')
    a = ap.parse_args()
    cfg = load_config(a.proj); P = proj_paths(a.proj)
    if a.desc: cfg['desc'] = a.desc; save_config(a.proj, cfg)
    desc = cfg.get('desc', 'my VTuber character')
    d = os.path.join(P['gemini'], a.stage)
    ref = os.path.join(P['work'], 'neutral.png')
    common_notes = ['- 그림마다 제미나이 **새 대화**를 열고 이 폴더의 `reference` 그림 1장만 첨부한 뒤, 프롬프트를 통째로 붙여 넣습니다.',
                    '- 같은 프롬프트로 몇 번 만들어 가장 자연스러운 것을 고르세요. 결과는 파일 이름을 아래처럼 붙여 한 압축 파일로 올리면 됩니다.']
    if a.stage == 'front':
        if not a.sheet: sys.exit('--sheet 필요')
        os.makedirs(d, exist_ok=True); shutil.copy(a.sheet, os.path.join(d, 'reference' + os.path.splitext(a.sheet)[1]))
        text = (f'Using the attached character sheet as the design reference, draw this character ({desc}) as a single clean '
                'high-resolution anime illustration for a VTuber model: front view, facing the viewer straight on, upper body from the top of '
                'the head (with some empty space above the hair) down to the waist, both arms relaxed and hanging down at the sides, '
                'neutral calm expression with the mouth closed, eyes open looking at the viewer, hair not covering the eyes more than in the sheet. '
                'Keep the exact same hairstyle, colors, outfit details and art style as the sheet. Even, soft lighting. ' + TAIL.strip())
        write(d, [('front', '정면기본', text)], '정면 상반신 기본 그림', common_notes + ['- 첨부: 캐릭터 시트(`reference.*`). 결과가 리그의 기본 그림이 됩니다. 양팔이 아래로 내려가 있고 몸 전체가 정면이어야 합니다.'])
        print('ok', d); return
    if a.stage == 'mascot':
        if not a.sheet: sys.exit('--sheet 필요 (마스코트가 그려진 그림)')
        os.makedirs(d, exist_ok=True); shutil.copy(a.sheet, os.path.join(d, 'reference' + os.path.splitext(a.sheet)[1]))
        MS = [('idle', '대기', 'calm, gentle smile, eyes open'), ('happy', '기쁨', 'very happy, eyes closed in upward arcs (^ ^), open smiling mouth'),
              ('wink', '윙크', 'playful wink, one eye closed'), ('angry', '화남', 'angry, eyebrows angled down, frowning mouth'),
              ('sad', '슬픔', 'sad, teary eyes, small tear drops, downturned mouth'), ('sleepy', '졸림', 'sleepy, half-closed droopy eyes, small yawning mouth'),
              ('sleep', '잠', 'asleep, eyes closed as gentle curves, mouth slightly open'), ('surprised', '놀람', 'surprised, wide round eyes, small round open mouth')]
        head = (f'Using the attached image as the design reference, draw ONLY the small mascot of my VTuber character ({desc}) by itself: full body, '
                'facing the viewer, centered, standing on the bottom of the frame, same size and pose in every picture, same colors and art style as the reference. '
                'Square image. Expression: ')
        write(d, [(k, ko, head + t + '. ' + TAIL.strip()) for k, ko, t in MS], '마스코트 8장 (선택)', common_notes + ['- 8장 모두 같은 크기·위치로 그려져야 표정이 바뀔 때 튀지 않습니다.'])
        print('ok', d); return
    if not os.path.exists(ref): sys.exit('먼저 prepare_base.py를 실행하세요')
    os.makedirs(d, exist_ok=True); shutil.copy(ref, os.path.join(d, 'reference.png'))
    if a.stage == 'expressions':
        head = (f'Edit the attached image. It is my VTuber character ({desc}). Change ONLY the eyes, eyelids, eyebrows (where visible), '
                f'mouth and cheek blush to show this expression. {KEEP}\nExpression: ')
        write(d, [(k, ko, head + t + TAIL) for k, ko, t in EXPR], '표정 11장', common_notes +
              ['- 말하기·눈감음은 깜빡임과 립싱크에 쓰이므로 가장 중요합니다.', '- 표정 기호(💢, !?, Zzz 등)는 리그가 따로 그리므로 그림에 넣지 않습니다.'])
    elif a.stage == 'bangs':
        text = (f'Edit the attached image. It is my VTuber character ({desc}). Remove ONLY the front bangs and the hair strands that fall over the '
                'forehead, eyes, nose and cheeks, so that the bare forehead, both eyebrows, the complete eyes and the cheeks are visible underneath. '
                'Draw the uncovered forehead skin with the same soft cel shading, and two thin, gently arched eyebrows in the hair color, in the same anime style. '
                'Keep the outer hair silhouette on the top and both sides, the ears, the face, the eyes and irises, the closed-mouth expression, '
                'the outfit, the pose, the framing, colors and lighting identical. Do not move, zoom or resize anything.' + TAIL)
        write(d, [('nobangs', '앞머리없음', text)], '앞머리 없는 얼굴 1장', common_notes + ['- 이마와 눈썹이 자연스러운 것을 고르세요. 귀 모양은 달라져도 리그가 원래 그림의 귀를 씁니다.'])
    elif a.stage == 'torso':
        text = (f'Edit the attached image and keep its exact aspect ratio. It is my VTuber character ({desc}). This is a 2D puppet rig: I need the TORSO LAYER '
                'with both arms taken off, because the arms are separate moving layers. The result must line up pixel for pixel with the original: head, hair, face, '
                'neck, collar or hood, accessories and the whole front of the outfit stay identical in position, size, line art and color. '
                'REMOVE both arms completely: sleeves, everything attached to the sleeves, cuffs and hands. Where each arm was attached, the front of the outfit simply '
                'ends in a clean outer side edge with the same dark line art, running down from the shoulder to the bottom edge of the picture, like a sleeveless vest. '
                'Outside that edge is plain white background. No arms, no hands, no sleeve stumps.' + TAIL)
        write(d, [('torso', '몸통', text)], '팔 없는 몸통 1장', common_notes + ['- 머리·옷 앞면이 원본과 똑같고 양팔만 깨끗이 사라진 것을 고르세요. 옷 옆선이 그림 아래 끝까지 이어져야 합니다.'])
    elif a.stage == 'inbetween':
        head = f'Edit the attached image. It is my VTuber character ({desc}). It must line up pixel for pixel with the original. '
        write(d, [('narrow', '거의감긴눈', head + 'Change ONLY the eyelids. The eyes are about 70 percent CLOSED, the frame just before fully shut in a natural blink: the thick upper lash line has '
                   'dropped far down and sits just below the middle of the pupil, so that only a narrow slit of the eye remains open above the unchanged lower lash line. The area where the upper part '
                   'of the eye used to be is smooth clean skin-colored eyelid with one thin soft crease, no leftover dark lines from the open eye. Hair strands in front of the eyes unchanged. '
                   'The mouth is the original closed line.' + TAIL),
                  ('small', '작은입', head + 'Change ONLY the mouth: the lips are slightly parted, as when softly starting to speak. A small, soft, rounded opening centered exactly where the closed '
                   'mouth line is now, about the same width as the current mouth line and about one quarter as tall as it is wide, with gently tapered rounded corners. Thin dark upper lip line, dark muted '
                   'red inside. Neutral calm expression, not smiling, the chin does not move.' + TAIL)], '중간 단계 그림 2장 (선택)', common_notes)
    elif a.stage in ('poses', 'poses_left'):
        side, other = ('RIGHT', 'left') if a.stage == 'poses' else ('LEFT', 'right')
        head = (f"Edit the attached image. It is my VTuber character ({desc}). Change ONLY the arm on the {side} side of the image "
                f"(the character's {other} arm) into the pose described below. The arm on the other side must stay exactly as it is. {KEEP}\n"
                "The raised arm must come naturally out of the shoulder and wear the same sleeve with all its details as the original outfit. "
                "Draw a natural hand with five fingers in the same anime style and skin tone. The hand must stay in front of the chest or shoulder "
                "and must NOT cover the face, the hair or accessories on the head.\nPose: ")
        items = [(k, ko, head + t.replace('{item}', a.item) + TAIL) for k, ko, t in POSE]
        write(d, items, f"손동작 6장 — 그림 {'오른쪽' if side == 'RIGHT' else '왼쪽'} 팔", common_notes +
              [f"- 바뀌는 팔은 그림 **{'오른쪽' if side == 'RIGHT' else '왼쪽'}** 팔입니다. 반대쪽 팔이 바뀌거나 그림이 좌우로 뒤집혀 나오면 다시 만드세요.",
               '- 손이 얼굴·머리카락을 가리면 고개를 돌릴 때 함께 끌려가니 피해 주세요. 손가락 5개, 소매 디자인 유지를 확인하세요.'])
    elif a.stage == 'vowels':
        head = (f'Edit the attached image. It is my VTuber character ({desc}). Change ONLY the mouth, so the character looks like he or she is in the middle '
                f'of speaking the sound described below. Keep the same lip color, line style and teeth design. {KEEP}\n')
        write(d, [(k, ko, head + t + TAIL) for k, ko, t in VOWEL], '모음 입 모양 4장', common_notes + ['- 입 부분만 쓰므로 눈 등이 조금 달라져도 괜찮습니다.'])
    else:
        sys.exit('알 수 없는 단계: ' + a.stage)
    print('ok', d)


if __name__ == '__main__':
    main()
