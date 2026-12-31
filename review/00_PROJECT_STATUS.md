# F10 HUD 직송 프로젝트 — 현황 (2026-12-31 기준)

> **이 `review/` 폴더는 제3자 교차 검증(제미나이 엔터프라이즈)용 정제 문서입니다.**
> 공개 저장소이므로 API 키·토큰, 개인정보, 내부 접속 정보, 로컬 절대경로, 실차 원본 사진·진단 데이터는 모두 제외했습니다.
> 최신 기준 버전: **AllInOne Installer v1.0.19**(차량) · **NaviHUD v2.1.3, versionCode 34**(앱).

---

## 1. 프로젝트 개요

BMW F10(520d)의 앞유리 HUD와 6WB 계기판 중앙 표시를, 별도 개조 없이 **차량 헤드유닛 안에서 렌더링한 비트맵을 직접 전송**하는 직송 HUD 시스템입니다.

### 두 축

| 축 | 실행 위치 | 핵심 구성 | 하는 일 |
|---|---|---|---|
| **차량 키트** — `AllInOne Installer` | 차량 헤드유닛 (QNX 6.5 x86 · Python 2.7.2 `-S`) | `render_packet_3zone.py`(3존 렌더러), `f10_hud_navi_udp_daemon.py`(`navi_live`), `hud_mode_auto.py`(HUD 전송 데몬), `aux_gauge_21d.py`(하단 벡터 게이지), `atlas/*.bin`(사전 베이크 아틀라스), `f10_f303_watchdog.sh`, 설치기 | HUD 표시 패킷(R0 JSON)을 받아 `0x18`(286×42)·`0x2C`(286×115) **NBT_RLE32** 비트맵과 하단 `0x23` 보조 게이지를 렌더 → NBT DSI/MOST로 전송, 6WB 계기판 표시 |
| **Android 앱** — `NaviHUD` | 안드로이드 폰 (minSdk 26 / targetSdk 34) | Kotlin 앱 + 접근성 서비스 (`NaviHudParser`, `AccessibilityFrameAnalyzer`, `AccessibilityScreenshotEngine`, `R0DemoUploader`, `HudUdpSender`, `QuickAutoUploader` 등) | 네이버지도 안내 화면(전체 화면·위치 가변 PIP 창)을 접근성 노드·프레임으로 읽어 회전 방향·거리·진행률·회전교차로 출구/각도를 판독 → R0 페이로드로 직렬화 → UDP 47800 전송 + 온디바이스 데모 파일 기록 |

### 데이터 흐름

```
네이버지도 안내 화면
   ↓ (접근성 노드 + 스크린샷 판독)
NaviHUD  ── HudDisplayPacket (schema navihud-hud-display-v1, R0 ≤ 590 B/변형)
   ↓  UDP 47800  또는  차량 온디바이스 데모 파일 (/fs/ram3/nbt-cluster-demo)
navi_live (f10_hud_navi_udp_daemon.py)  → normalize →  렌더러 (render_packet_3zone.py)
   ↓
0x18 (286×42, 상단 바) · 0x2C (286×115, 3존 HUD) · 0x23 (하단 8 px BMW 오렌지 진행 바)
   ↓
NBT DSI/MOST → 앞유리 HUD · 6WB 계기판 중앙
```

- 레이어: `0x18` = 상단(목적지/남은 시간·거리/안전 배지), `0x2C` = 메인(3D 화살표·거리·회전 배지·다음 턴·속도 링·단속/카메라 배지·차선 행), `0x23` = 하단 보조 게이지(별도 벡터, `0xC05` 아님). `0x17`/`0x26` 은 공유 부모 유지 레이어.
- 아틀라스: 65 families(기본 41 + 회전교차로 24방향) · **413 sprites** · **9 glyph styles**(`kr20` 포함).

---

## 2. 3자 역할 분담

| 담당 | 역할 | 담당 범위 |
|---|---|---|
| **피클** (메인 실행) | 빌드·검증·배포 | 빌드, 전수 테스트, 아틀라스 베이크, ZIP/APK 패키징, 비공개 허브/GitHub 동기화, 실차 테스트 스크립트, 5분 무토큰 감시 |
| **ChatGPT** (인식·진단) | 비공개 진단 데이터 분석 + `NaviHUD` 화면 인식 개선 | `NaviHUD` 화면 인식 개선, 비공개 진단 데이터 분석, 설계 및 후보 패치 작성 |
| **제미나이 엔터프라이즈** (디자인 + 교차 검증) | **HUD 디자인 전담 (+ 교차 검증)** | `0x18`(286×42)·`0x2C`(286×115)·`0x23`(208×32) **레이아웃/배치, 화살표 모양, 크기, 여백, 폰트, 색상, `render_packet_3zone.py` 디자인 설계 전담**. 그와 함께 변경 코드·diff·설계의 치명/높음/중간/낮음 결함, QNX 6.5 / Python 2.7 호환성, 데이터 손실·롤백 누락·엣지 케이스 교차 검증 |

> 비공개 작업 허브(노트·아티팩트·진단 수집)는 인증 키가 필요하며, 이 공개 문서에는 주소·키·원본 진단 데이터를 싣지 않습니다.

---

## 3. 최신 버전 상태 (2026-12-31)

### 3.1 차량 — AllInOne Installer v1.0.19

- ZIP: **87 파일 · 1,982,558 B**, `testzip()` OK, `__pycache__`/`*.pyc` 0, 비밀값 0, `staging_checksums.txt` 23파일 전수 일치.
- 변경 26 · 추가 2 · 제거 0 (나머지 59파일은 v1.0.18과 바이트 동일).
- 호스트 검증 합계: **6,290 PASS / 0 FAIL** (13개 스위트·자체 시험 합산, 최종 ZIP 재추출 폴더에서 실행).

| 구성요소 | 버전 / 상태 | 핵심 변경 |
|---|---|---|
| `render_packet_3zone.py` + 아틀라스 | v1.0.19 | **`0x18` kr20**: ETA 제거·중복 km 제거 → `3시간 19분 · 264km` (안전 배지 동시 표시 시 `199분 · 264km` 자동 압축). **`0x2C` 다음 턴 2×**: `minibig_<family>` 65개 + Chakra `c30/c20` 거리. **세로 간격 18 px**: dist 행 −4 px·next 행 +8 px. 아틀라스 `sprites 348→413`, `styles 8→9(kr20)` |
| 회전교차로 24방향 | 유지 (v1.0.18) | 1~12시 × 시계/반시계 = 24 clock family, 총 **65 families / 413 sprites**. 출구 서수(`exitno`)와 각도(`angle`) 분리, 검증된 30° 배수만 각도로 사용 |
| `hud_mode_auto.py` | **v4.9.2** | 레이어별 변경 판정 전송(`changed_top`/`changed_main`), `0xC05` ack True일 때만 `last_*_payload` 갱신·실패/무응답 시 해당 레이어만 재시도, `ACK_TIMEOUT_SECONDS=1.0 s`(0xC04 크기 질의 2.0 s 유지), `DRIVE_RPM_DEADBAND=10 rpm`, `DRIVE_MIN_SEND_MS=1500`, 0↔양수 RPM 경계 즉시 전송, **`--test-overwrite`** |
| `f10_hud_navi_udp_daemon.py` (`navi_live`) | **v1.3.6** | `DEMO_STALE 5.0→10.0 s`, `normalize_render()` 가 `remain_min`(0..1440, 없으면 None) 보존 → 실제 R0/UDP 경로에서도 `0x18` kr20 시간 표시 가능. `--self-test` 167 PASS |
| `f10_f303_watchdog.sh` | **v1.2.1** | QNX 경로 수정: `dirname`/`basename` 호출 제거(`${0%/*}`·`${0##*/}`), `CDPATH= cd -- … && pwd`, `KIT` 하드 폴백 (`…/afternoon_kit_v4_7`). 호스트 시험 26→36 PASS |
| `0x23` 하단 진행 바 | 유지 (v1.0.16~) | 8 px BMW 오렌지 단독 바(흰색 없음, 양끝·25/50/75% 눈금), `aux_gauge_21d.py` 벡터 게이지(`0xC05` 아님) |
| 설치기 · 문서 | 1.0.19 통일 | `INSTALL_VERSION='1.0.19'`, install/uninstall `.sh/.bat`, `remote_install.sh`, `remote_uninstall.sh`, README 4종. finalize 메시지 끝에 **재기동 안내**(설치만으로는 구버전 프로세스가 메모리에 남음 → 차량 NBT 재부팅 또는 1줄 재기동) |
| 부팅 훅 | 유지 | `slot-a/boot.sh` 훅 10/12/15 시차·QNX 6.5 호환 변경 없음 (`sh -n` PASS) |

### 3.2 앱 — NaviHUD v2.1.3 (versionCode 34)

- APK 3,810,274 B · `versionCode 34` · `versionName "2.1.3"` · `minSdk 26 / targetSdk 34 / compileSdk 34` · Gradle 8.7 **오프라인 클린 빌드**(새 외부 의존성 0). debug 키 서명은 v2.1.2와 동일(덮어 설치 가능).
- 호스트 JVM 검증: **35 suites · 4,076 PASS / 0 FAIL** (127 s). v2.1.2(31 suites · 3,951 PASS) 대비 +27(회전교차로 단언) +98(신규 4스위트).
- 소스 변경: 앱 소스 16파일(신규 `PipWindowPolicy.kt` 포함, README 포함·테스트 제외) **+410 / −44**. 소스 61파일 중 45파일 바이트 동일.

| 항목 | 상태 |
|---|---|
| `next_type=7 · next_dist=69 m` | 보조 카드 `↰ 28m` → 다음 턴 승격 정상. `sub_badge_type=tunnel` 오분류 해소 (`subBadge=false·sub_badge_type=""`, 상호 배타) |
| `progress_pct` | 세션 기준(안내 중 앱 시작 시 신뢰 가능한 남은 시간 1..1440분으로 기준 초기화) · 0도 `0.00` 전송 · 재탐색 시 0 리셋 · 불확실하면 null(생략) |
| 회전교차로 | `roundaboutExitFromText`(출구 서수만 1..19, 충돌 시 null) · `roundaboutClockFromText`(1..12) · `roundaboutBearingFromText`((h%12)×30°, 11시=330°) 분리. `next_angle` 미전송 |
| 미지원 maneuver | `isSupportedManeuver`(1..11·13..36·39..46) 외에는 `CLEAR_PAYLOAD` / `mode=off` — 직진(36) 추측 금지 |
| 네이버지도 위치 가변 PIP 창 | 최소 호환: `PipWindowPolicy`(패키지 `com.nhn.android.nmap` + 창 타입 + 살아있는 창 조건), `analyzeNaverPip`(창 상대 앵커, clamp), `TYPE_WINDOWS_CHANGED`+`WINDOWS_CHANGE_BOUNDS` → `onWindowGeometryChanged()` generation 가드, `typeWindowsChanged` 이벤트 추가 |
| 연결·업로드 | `KT LTE + BMW Wi-Fi` 동시 연결 정상, 60분 자동 업로드(`INTERVAL_MS = 3_600_000L`) 유지, `WifiNetworkBinder`·`HudUdpSender`·`Prefs`·`AndroidManifest` 등 보존 |
| 상태 표시 | 상단 `NaviHUD v2.1.3` · `60분 자동 전송` |

> 상세는 `01_ALLINONE_v1.0.19_SUMMARY.md`, `02_NAVIHUD_v2.1.3_SUMMARY.md` 참조.

---

## 4. 실차 확인 완료 사항

| 항목 | 결과 | 근거 |
|---|---|---|
| R0 직송 HUD 0오류 | 확인 | 실차에서 `0x17`·`0x1F`·`0x1A~0x1C`·기어 코드·`nbt_knob --send ≤199 B` 확인 |
| `next_type=7 · next_dist=69 m` | **확인 (2026-12-31 저녁)** | NaviHUD v2.1.3 + AllInOne v1.0.18 연동, 차량 데모 파일에서 확인. 기존 `sub_badge_type=tunnel` 오분류 완전 해소 |
| 하단 `0x23` 8 px BMW 오렌지 진행 바 | **확인** | v2.1.3 설치 즉시 실차 정상 출력(양끝·25/50/75% 눈금 선명) |
| `mode=off` 전환 | 확인 | 안내 종료 시 차량 데모 파일에 `mode=off` 정상 기록(구버전 데몬 메모리가 남던 건 재기동으로 해결) |
| `KT LTE + BMW Wi-Fi` 동시 연결 | 확인 | 실차 정상 |
| PIP 하단 신호 단속 구간 표시 | **버그 아님 (정정)** | PIP 모드에서 신호 단속 구간 진입 시 네이버지도 원본 화면 자체가 상단=다음 경로 / 하단=신호 단속을 표시. `NaviHUD`는 이를 `next_arrow`로 오분류하지 않고 `cam` 정보로 유지하면 정상 |

---

## 5. 남은 확인 (실차 필요 · 미검증)

1. **v1.0.19 실차 설치·재기동 후 체감 확인**: `0x18` `3시간 19분 · 264km` / `199분 · 264km`, `0x2C` next 2×, 18 px 간격, `0x18`/`0x2C` 1~2초 개별 깜빡임 개선.
2. **`0xC05` overwrite 1회 테스트** (`--test-overwrite`): `0x220` 생략 덮어쓰기 가능 여부 판정. 기본 경로는 기존(`0x220` 포함) 유지이며, 결과에 따라 기본 경로 승격 여부를 결정.
3. **완전 슬립 재부팅 후 자동 기동**: `slot-a/boot.sh` 훅(10/12/15 시차)으로 재부팅 시 키트가 자동 기동되는지.
4. **NaviHUD 인식 미검증**: 실제 네이버지도 PIP 창의 노드 앵커 노출 여부와 화살표 판독(합성 3×3 이동 9/9만 검증), `next_dist=28 m` 실차 전체 해상도 숫자 판독(재구성 프레임은 해상도 한계로 −1), `progress_pct` 세션 기준의 실차 값.
5. **HUD 렌더 미검증**: `next_dist`·`progress_pct=0.00`·`angle=330`이 차량 `0x23`/`0xC05`/6WB에 어떻게 표시되는지.
6. **0xC05 ack 1.0 s 타임아웃·실패 재시도 거동**: 실차에서 HUD가 ack을 놓칠 때 트래픽만 반복되지 않는지 실차 로그 확인.
7. **QNX 6.5 실기 동작**: 호스트에서는 Python 2.7 문법(lib2to3) + Py2Str 인덱싱 에뮬레이션 + py3-only AST 0으로 대체 검증. 실차 `python2.7.2 -S` 실행은 미확인.

---

## 6. 문서 안내 (`review/`)

| 파일 | 내용 |
|---|---|
| `00_PROJECT_STATUS.md` (이 문서) | 프로젝트 개요 · 3자 역할 · 최신 버전 상태 · 실차 확인/남은 확인 |
| `01_ALLINONE_v1.0.19_SUMMARY.md` | v1.0.19 변경 파일·수치·테스트 스위트 전수 표(6,290 PASS) · `0x18`/`0x2C` 1~2초 깜빡임 3대 원인과 해결책(v4.9.2) · `0xC05` overwrite 검증 판정 기준 |
| `02_NAVIHUD_v2.1.3_SUMMARY.md` | NaviHUD v2.1.3 정제 시험 보고서 — 변경 범위 · 4단계 결과표(verified/unknown) · 35 suites 4,076 PASS |
| `03_GEMINI_REVIEW_GUIDE.md` | 제미나이 엔터프라이즈용 교차 검증 체크리스트 · QNX 6.5/Python 2.7 주의사항 · 답변 형식 · 최소 diff 요청 규칙 |

---

## 7. 공개 정제 원칙

- **제외한 것**: 모든 API 키/토큰과 키·서명 해시, 개인 식별 정보(실명·연락처·이메일·소속·주소·차량 식별 정보), 내부 IP·포트·SSH 계정/비밀번호, 로컬 워크스페이스 절대경로, 실차 원본 사진·진단 ZIP/PNG, 앱 패키지 ID의 개인 식별 문자열.
- 차량 접속용 1줄 테스트 명령은 **키트 상대 경로만** 남기고 접속 호스트·계정 정보는 뺐습니다.
- 무결성 앵커는 "v1.0.18과 바이트 동일" 같은 서술로 대체했고, 해시·서명 값은 싣지 않았습니다.
- 링크: 저장소 <https://github.com/greatgaga-creator/f10-hud-studio> · 스튜디오 페이지 <https://greatgaga-creator.github.io/f10-hud-studio/>
