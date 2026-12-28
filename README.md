# F10 HUD · 6WB 디자인 스튜디오

BMW F10 앞유리 HUD(`82/02`)와 6WB 계기판 중앙(`82/00`)의 **한눈에 비교판**입니다.
기본 테마는 **BMW iDrive 8.5 · Obsidian HUD** 스타일(옵시디언 다크 · 아이스 화이트 · BMW 블루/시안 · M 스트라이프 포인트)이며,
모든 화살표·아이콘 14종, HUD 캔버스 미리보기, 6WB 계기판 미리보기, 실차 검증/미검증 구분, 설정 파일(.conf) 발급을 한 화면에 모았습니다.

- **라이브 주소:** https://greatgaga-creator.github.io/f10-hud-studio/
- **저장소:** https://github.com/greatgaga-creator/f10-hud-studio

## 구성
| 파일 | 역할 |
| --- | --- |
| `index.html` | 단일 페이지 (외부 라이브러리 0 · 서버 0) |
| `hud-theme.json` | 모든 색 · 크기 · 문구 · 순환 항목 · .conf 값의 원본 |
| `README.md` | 이 문서 |

## 업데이트 방법
**차주님 지시로 피클이 `hud-theme.json`을 업데이트하면 이 페이지가 자동 반영됩니다.**
새로고침 한 번이면 PC·폰 어디서든 바뀐 화면이 바로 보입니다.

말로만 요청하시면 됩니다. 예:
- "전체 화살표 하늘색으로" → `colors.arrow`
- "IN / OUT 연두색으로" → `colors.highwayIn`, `colors.highwayOut`
- "아래 바 주황색으로" → `hud.bottomBand.style`, `colors.bottomBar`
- "정차 모니터 수온·오일만" → `gauge.parked.items`
- "속도 표지 70으로" → `hud.sample.speedLimit`
- "6WB 단위 kph로" → `gauge.driving.unit` (3글자 이하)

## 미리보기 항목
- **앞유리 HUD (`0x18` 286×42 + `0x2C` 286×115 px)** — 커뮤니티 실측 기준. 우리 F10 실차 미검증 (점선 = 최하단 흰색/주황색 `#FF9500` 2색 제한).
- **6WB 계기판 중앙** — 주행 모드(`D1` / `82` / `kmh`, `0x1C` 3글자 한계 표시) + P단 정차 모니터(`ENG 56C` · `OIL 52C` · `BAT 82%` · `RNG 826` · `TNK 51` 순환).
- **화살표·아이콘 14종** — NaviHUD v1.8 판독 클래스. 상태 코드 + `nbt_knob --send` 상한 `≤199B` 및 예상 2D 벡터 페이로드 크기 표시.
- **제약 카드** — 실차 검증 완료(`0x17` · `0x1F` · `0x1A~0x1C` · `R0` HUD 0오류 · 기어 코드 · 199B)와 커뮤니티 실측/미검증(`0x18/0x2C` 치수 · 팔레트 색 번호 · `hud_vector_2d.sh` · 정차 모니터 v2.1 실차 전)을 분리 표시.
- **`.conf` 다운로드** — 브라우저에서 `gear_6wb.conf` · `hud_palette.conf`를 현재 테마 값으로 생성.

## 로컬 미리보기
`index.html`을 더블클릭하면 내장 기본 테마로 열립니다. GitHub Pages(https)에서는 `hud-theme.json`을 직접 읽어 반영합니다. 새 테마를 반영하려면 새로고침(Ctrl/Cmd+Shift+R) 한 번.

## 개인정보
개인정보·계정 정보·개인 토픽·실제 도로명 0건. 색·크기·문구·.conf 값만 `hud-theme.json`에 담습니다.
