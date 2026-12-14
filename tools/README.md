# 주간 카드뉴스 만드는 법 (Claude용 메모)

- `content.py` : 한 주 원고(POSTS 14개, CTA). 매주 새로 작성. 형식은 첫 주 원고 그대로.
- `build.py` : content.py → 1080x1350 PNG (강렬형 노랑·검정). Noto Sans CJK KR, Chrome(playwright) 필요.
- 게시 순서: 날짜마다 오전 8시 딜러용(d*), 저녁 8시 손님용(c*). 이미지는 JPEG로 `posts/YYYY-MM-DD-am|pm/N.jpg`.
- `queue.json` 에 slot/캡션/이미지 추가 (approved=false로 시작, 확인 후 true).
- 자동 게시: Zapier 워크플로 "팀 세일즈파트너 인스타 자동 게시" (id 01a2658f-194b-7934-ab06-30eac148279b).
  매일 08:00 서울 시작 → 오전 게시 → 12시간 대기 → 저녁 게시. 게시 목록은 워크플로 소스 `lib/queue.ts`
  ([slot, 이미지 장수, 캡션]). 확인된 주차만 새 draft로 lib/queue.ts에 추가해 publish (기존 trigger·connection 유지).
- 원칙: 가격·월 렌트료 숫자 금지, 마지막 장 연락처 "DM 또는 010-5693-9658", 쉬운 말, AI 티 안 나게,
  남편분이 실제로 지켜야 하는 약속 문구는 검수 때 따로 표시.
- 릴스: 매일 12:30 1건, 딜러용/손님용 하루씩 번갈아. `tools/reel.py 출력.mp4 음악.mp3 카드...png` 로 9:16 영상 생성
  (카드 3.5초씩, 마지막 4.5초, 밀어내기 전환, 음량 -14 LUFS). 결과는 `reels/YYYY-MM-DD.mp4`.
  배경음은 실장님이 소노 Pro로 만든 곡. 손님용은 "Upbeat Modern Pop" 곡을 8초부터(MUSIC_START=8, MAX_LEN=12.6), 딜러용은 "Sleek Trap Hip Hop" 곡을 처음부터 사용(저장소에는 올리지 않음, 구글 드라이브 "릴스 배경음악" 폴더 사용 예정).
  워크플로 lib/queue.ts 의 REELS = [날짜, 캡션] 목록.

## 이미 채워 둔 릴스 (주간 작업 때 지우지 말 것)
- 2026-12-19 릴스: reels/2026-12-19.mp4 (같은 차 렌트료가 다른 이유, 손님용). queue.ts의 REELS에 캡션 포함 이미 등록됨.
- 2026-12-21 릴스: reels/2026-12-21.mp4 (할부 거절 포기 금지, 손님용). 이미 등록됨.
- 다음 주 원고를 만들 때 이 두 날짜는 릴스를 새로 만들지 말고 그대로 두고, lib/queue.ts를 새로 쓸 때도 이 두 줄을 꼭 남길 것.
- 2026-12-20은 원래 순서대로 딜러용 릴스를 새로 만들 것.

## 차 영상형 릴스 (2026-12-14부터 기본)
- 만드는 도구: tools/reel_carvideo.py (사용법은 파일 맨 위 설명). spec JSON에 장면별 clip, ss(시작 초), dur, head(줄별 [글자, 색 W/Y]), sub, end_line(딜러용은 "딜러님 손님 소개 · 협업 환영")을 넣는다.
- 차 영상 원본 클립: 저장소 clips/ 폴더 (구글 플로우 Veo 3.1 Lite로 만든 9:16 8초 영상). 엠블럼·번호판이 보이는 클립(Red_hatchback, LED_headlight)은 그 부분이 나오지 않는 구간만 쓴다.
- 장면 3~4개, 장면마다 다른 클립, 이틀 연속 같은 클립으로 시작하지 않기.
- 저·중신용 손님 주제 참고 원고: tools/credit_sample.md
