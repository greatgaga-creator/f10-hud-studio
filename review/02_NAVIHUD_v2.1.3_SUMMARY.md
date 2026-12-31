# NaviHUD v2.1.3 — 정제 시험 보고서 (요약)

- **빌드**: `NaviHUD` · **versionCode 34** · **versionName "2.1.3"** · minSdk 26 / targetSdk 34 · compileSdk 34 · Gradle 8.7 (**오프라인 클린 빌드** · 새 외부 의존성 없음)
- **성격**: **v2.1.2(v19) 위 v2.1.3 통합 빌드** — ChatGPT 최종 후보 패치 2종(`arrow-audit-candidate` v2 → `android-role-label-followup` v1) 적용 + v2.1.3 필수 범위 중 패치에 없던 항목(보조 카드 `↰ 28m` 다음 턴 분류 · `progress_pct` 세션 기준 · 네이버지도 위치 가변 PIP 창) 최소 호환 반영
- **정제 안내**: 이 문서는 공개 저장소용으로 앱 패키지 ID의 개인 식별 문자열, 서명/키 해시, 로컬 절대경로, 실차 사진 파일명·경로를 제거했습니다. APK/소스 ZIP의 무결성 해시는 비공개 허브에만 기록합니다.

### 산출물 요약

| 항목 | 값 |
|---|---|
| APK | 3,810,274 B · `versionCode 34` · `versionName 2.1.3` · `compileSdkVersion 34` |
| 서명 | debug keystore, v2.1.2와 동일 인증서 → 덮어 설치 가능 (`apksigner verify` 통과, v2 스킴) |
| 빌드 주입 키 | `BuildConfig.DUMP_KEY` 43자 — 빌드 주입 env · v2.1.2 APK와 일치(값·해시 미기재, `classes3.dex` 1회) |
| dex 문자열 확인 | `progress_pct` · `subBadgeGlyphFocus` · `PipWindowPolicy` · `analyzeNaverPip` · `onWindowGeometryChanged` · `nextArrowDistM` · `next_arrow_label` · `roundaboutBearingFromText` 포함 |
| resources | `NaviHUD v2.1.3` · `60분 자동 전송` 포함 (구 `NaviHUD v2.1.2` 없음) |
| 기준 소스 | `navihud-source-latest` **v19**(= v2.1.2 소스) 위에 패치 적용 |
| 적용 패치 (순서대로 `git apply --check` PASS → `git apply` PASS) | ① `studio-navihud-213-arrow-audit-candidate` **v2** (10,404 B) ② `studio-navihud-213-android-role-label-followup` **v1** (1,717 B) |
| 소스 변경분(diff) | 앱 소스 16파일(신규 `PipWindowPolicy.kt` 포함, README 포함·테스트 제외) **+410 / −44** |

---

## 1. v2.1.2(v19) → v2.1.3 변경

### 1.1 ChatGPT 후보 패치 2종이 담은 범위

| 파일 | 내용 |
|---|---|
| `NaviHudParser.kt` (+16/−10) | `roundaboutExitFromText` — `N번째 출구`/`출구 N` **출구 서수만** 반환(1..19, 충돌 시 null). `회전교차로에서 N시` 는 출구로 쓰지 않는다. 신규 `roundaboutClockFromText`(1..12) · `roundaboutBearingFromText`((h%12)×30°, 11시=330°) |
| `NaverRoundaboutExit.kt` (+47/−0) | 실측 11시 밝은 파랑 회전교차로 신규 변형 `matchesNorthwestBrightBlue`(tight hash ±3 + 링/흰 템플릿, 기존 `matchesNorthwest` 와 OR) |
| `AccessibilityFrameAnalyzer.kt` (패치분) | `matchesNorthwestBrightBlue` 를 앵커 미매칭(`no_anchor_within_10`)일 때만 OR 로 추가 |
| `R0DemoUploader.kt` (패치분) | `isSupportedManeuver`(1..11·13..36·39..46) — 미지원 maneuver·확인 안 된 ROI 는 `CLEAR_PAYLOAD`(직진 36 추측 금지). 회전교차로(32·33·34·35·43·44·45·46)에서만 `exitno`(서수 근거) · `angle`(시계 방향 근거). `next_type/next_dist` 는 `sameStep`(같은 maneuver·거리·도로 스냅샷)의 시각 판독값만. `arrow_label`/`next_arrow_label` 같은 스냅샷 한정. `onActive` extended 에서 미지원 maneuver → 비활성. `next_angle` 미전송 |
| `tests/TestNaviHudV20.java` (패치분) | C9 기대값: `회전교차로에서 12시` 는 출구가 아님(`-1`) · 1..12시 clock→bearing · `3번째 출구`=3 · 13시 null |

### 1.2 패치에 없어 최소 호환으로 반영한 v2.1.3 필수 범위

| 항목 | 파일 | 내용 |
|---|---|---|
| **`↰ 28m → sub_badge_type=tunnel` 오분류** | `ComposeOverlayReader.kt` (+54/−6) | (1) 터널 판정을 `휘도<120 ≥10%` → **무채색 어두운 픽셀(휘도≤120·채널편차≤45) ≥3%** 로 교체(카드 파랑 배경은 편차가 커서 제외: 실차 터널 578 m 6~7% vs ↰ 28m 0%). (2) 신규 `subBadgeGlyphFocus` — 아이콘 정사각 안 밝은 글리프 성분 bbox(면적 ≥3%, 터널 아이콘의 작은 흰 조각 2.9% 기각) |
| | `AccessibilityFrameAnalyzer.kt` (+75/−6) | 보조 카드 판독에 글리프 초점을 주고, **터널로 검증되지 않고** 방향 형태 증거(`geom_*`)가 있으며 터널·휴게소 복합 아이콘이 아닐 때만 다음 턴(`next_type/next_dist`)으로 승격. 승격 시 `subBadge=false·subBadgeType=""`(상호 배타 · 미인식/잘림 승격 없음). 승격 거리 `subBadgeDistM` → `nextArrowDistM` |
| | `NavDataFusion.kt` (+7/−2) · `HudDisplayPacket.kt` (+2/−0) | `VisualReading.nextArrowDistM` · `pipWindow` 추가(맨 끝) · `hasEvidence` 에 `pipWindow`. `HudDisplayPacket.nextDistanceM` 이 `v.nextArrowDistM` 사용 |
| **`progress_pct` 누락** | `R0DemoUploader.kt` `RouteTimeProgress` (+~50) | 안내 중 앱 시작 시 **신뢰 가능한 남은 시간(1..1440분)으로 세션 기준 초기화** → `(기준−현재)/기준×100`(0~99). 출발 기준(유휴 3초→안내)은 기존 경과율 유지. **0도 전송**(`progress_pct=0.00`). 재탐색(기준 초과 또는 직전 대비 +2분) 시 기준 재설정·0. 값 없음/불확실 → null(생략). 앱 변경·15초 초과 공백·유휴 3초·`observeUnknown` 은 세션 유지 |
| **네이버지도 위치 가변 PIP 창** | `PipWindowPolicy.kt` (**신규** +64) | `TYPE_SYSTEM=3` 을 내비로 단정하지 않음: 패키지 `com.nhn.android.nmap` + 창 타입(SYSTEM/APPLICATION) + 살아있는 창(화면 안 · 한 변 ≥64 px · 면적 ≤ 디스플레이 35% · 종횡비 0.5~4.0) 함께 검증 |
| | `AccessibilityFrameAnalyzer.kt` | `supportsVisual` 에 네이버 `pip` 추가(전체 compose 유지 · 티맵/full 불변). 신규 `analyzeNaverPip` — 최신 `getBoundsInScreen()` 창 안으로 clamp 한 PIP 노드 아이콘 앵커만 판독(창 상대), 휴게소·미인식·잘림은 0. 방향 판독 성공 시에만 `pipWindow=true`(증거) |
| | `AccessibilityScreenshotEngine.kt` (+19/−0) | `onWindowGeometryChanged()` — generation+1 · 마지막 판독/보류 초기화 → 진행 중 콜백 stale 폐기(`context.generation == shot.generation`). PIP(display 0) 는 그 창의 최신 사각형·앵커로 판독 |
| | `NaviHudAccessibilityService.kt` (+19/−2) | `onAccessibilityEvent`: `TYPE_WINDOWS_CHANGED` + `WINDOWS_CHANGE_BOUNDS` → `onWindowGeometryChanged()`. PIP 후보는 `PipWindowPolicy.isNaverPipCandidate` 통과 시만 인정(전체 화면 100점 우선 유지) |
| | `res/xml/navi_hud_accessibility_config.xml` (+1/−1) | `accessibilityEventTypes` 에 `typeWindowsChanged` 추가 |

### 1.3 버전 · 문자열

| 파일 | 내용 |
|---|---|
| `app/build.gradle` | `versionCode 33→34` · `versionName 2.1.2→2.1.3` |
| `tests/test_version.properties` | `versionName=2.1.3` · `versionCode=34` (schemaRev 8 유지) |
| `strings.xml` | `app_header` → `NaviHUD v2.1.3` |
| `AutoSampleStore.kt` | `APP_VERSION = "2.1.3"` |
| `CloudflareDumpUploader.kt` | `APP_VERSION "2.1.3"` · `USER_AGENT "NaviHUD/2.1.3 (Android)"` |
| `README-KO.md` | 맨 위 `## v2.1.3 통합 빌드 (versionCode 34)` 절 — 세션 기준 progress 명시 · 보존 목록 · 근거 노트 |

### 1.4 절대 보존 확인 (v19 기준 소스와 바이트 동일)

| 파일 | 결과 |
|---|---|
| `WifiNetworkBinder.kt` | **보존(동일)** |
| `HudUdpSender.kt` | **보존(동일)** |
| `AndroidManifest.xml` | **보존(동일)** |
| `Prefs.kt` (`DEFAULT_HUD_ENABLED = true`) | **보존(동일)** |
| `ArrowClassifier.kt`(앵커 106) · `HudTelemetry.kt`(UDP JSON v1) · `HudThemeSync.kt` · `HudThemeSyncAndroid.kt` · `BootAutoUploader.kt` · `NtfyDumpUploader.kt` · `DumpTopic.kt` | 각각 v19 와 동일 · **보존(동일)** |

- 소스 60파일(v19) → 61파일(v2.1.3, 신규 `PipWindowPolicy.kt` 1): 변경 15 + 신규 1, 삭제 0. 나머지 **45파일 바이트 동일**.
- `QuickAutoUploader.INTERVAL_MS = 3_600_000L`(60분) · `POST /upload?path=/fs/ram3/nbt-cluster-demo` 우회 경로 · 동일 서명키 · `BuildConfig.DUMP_KEY` 유지.

---

## 2. 4단계 결과표 (캡처 원본 → recognition → R0 → HUD render)

| 단계 | 항목 | 결과 | 증거 / 상태 |
|---|---|---|---|
| ① 캡처 원본 | 실차 캡처 A(2026-12-31 저녁, 올인원 화면 333 m 좌회전 + ↰ 28 m) 기반 **재구성 960×480 프레임** | 검증 | `V213SubBadge` 테스트 픽스처 |
| ① 캡처 원본 | 터널 서브 배지 578 m 실측 프레임 F3 (960×432 · 1440×648 · 1920×864 · 2400×1080) | 검증 | V20 D8/D9 · V201 C5 · V213SubBadge |
| ① 캡처 원본 | 에뮬레이터 네이버 PIP 창(type=3 · bounds 170×112) **실제 픽셀 프레임** | **UNKNOWN (미수집)** | 창 목록·bounds만 진단됨 · PIP 프레임은 이번 회차에 없음 |
| ② recognition | 캡처 A: 메인 `좌회전(7)` 유지 · 보조 카드 `↰` → 다음 턴 `좌회전(7)` (`geom_left`) · `subBadge=false` · `sub_badge_type=""` | 검증 | V213SubBadge |
| ② recognition | F3: `tunnel`/`578` 유지 · 다음 턴 승격 0 · 메인 `우회전(8)` 유지 | 검증 | V213SubBadge · V20 · V201 |
| ② recognition | 회전교차로 1..12시: 출구 서수 null · bearing=(h%12)×30 (11시 330°) · `3번째 출구`=3 | 검증 | V213Payload · V20 C9 |
| ② recognition | PIP 창 3×3 이동 9곳: 같은 아이콘 크롭 → 9/9 `우회전(8)` · 다음 `우회전(8)` · 창 밖 옛 앵커 거절 | 검증(합성 프레임 · 기존 실측 54×54 화살표 크롭) | V213Pip |
| ② recognition | 실제 네이버지도 PIP 창의 화살표 방향 정답 | **UNKNOWN (미검증)** | 노드 앵커(`iconBounds`)가 실제 PIP에서 노출되는지 실기기/에뮬 확인 필요 |
| ③ R0 직렬화 | 캡처 A 경로: `type=7` · `dist=333 m` 유지 · `next_type=7` · `next_dist=28 m` · `arrow_label=좌회전` · `next_arrow_label=좌회전` · `sub_badge_type` 없음 | 검증(표시 패킷 단위) | V213Payload — 재구성 사진은 해상도 한계로 거리 판독 −1, 실차 실기기에서 28 m 판독됨 |
| ③ R0 직렬화 | `progress_pct` 0.00(0 누락 없음) · 50.00 · 100.00 · null 생략 · 세션 기준 0→19→23% · 재탐색 0 | 검증 | V213Progress · V213Payload |
| ③ R0 직렬화 | 회전교차로: 11시 → `angle=330`(exitno 없음) · 3번째 출구 → `exitno=3`(angle 없음) · `next_angle` 없음 · 비회전교차로 angle/exitno 없음 | 검증 | V213Payload |
| ③ R0 직렬화 | unknown maneuver(0·12·37·38·47…) → `mode=off`(직진 추측 없음) · 36 지원 · 전 변형 **≤590 B** · UTF-8 완전 줄 · 개행 종료 | 검증 | V213Payload (극단 입력 + 변형 16종) |
| ④ HUD render | 차량 `navi_live`(0xC05 286×115 · 0x23 진행률 바 · 6WB) 실제 표시 | **UNKNOWN (미검증)** | 차량 설치·실차 렌더는 사용자 확인 전 진행 금지 · 이번 빌드는 호스트 검증까지만 |
| ④ HUD render | `next_dist` 28 m · `progress_pct=0.00` · `angle=330` 이 수신기에서 어떻게 그려지는지 | **UNKNOWN (미검증)** | `navi_live` 소비 코드는 별도(차량 설치기 v1.0.19) |

**UNKNOWN / 미검증 요약**: ① 에뮬레이터 PIP 실프레임 · ② 실제 Naver PIP 노드 앵커 노출 여부와 방향 정답 · ④ 차량 HUD 렌더(286×115 · 0x23 진행률 · 6WB). 그 외 호스트에서 확보한 증거는 위 표와 같다.

---

## 3. 시험 결과 — 호스트 JVM **35 스위트 · 4,076 PASS · 0 FAIL** (127 s)

`TESTS: PASS — 35 suites · 4076 PASS · 0 FAIL · v2.1.3 (vc34, schemaRev 8) · 127s`

- v2.1.2(31 suites · 3,951 PASS) 대비: 패치가 추가한 V20 회전교차로 단언(+27) + 신규 4스위트(+98) = **4,076**.
- 신규 스위트:

| 스위트 | PASS | 내용 |
|---|---:|---|
| `TestNaviHudV213SubBadge` | 18 | 캡처 A 재구성 프레임: 메인 7 유지 · 보조 카드 → next 7 (`geom_*`) · `subBadge=false` · tunnel 미생성 · 글리프 초점(bbox·비율) · F3 tunnel/578 유지·승격 금지·초점 기각 · F1 회귀 |
| `TestNaviHudV213Payload` | 35 | 회전교차로 출구/시계 분리 9항 · 페이로드 angle/exitno/next_angle 9항 · unknown→mode=off·isSupportedManeuver 2항 · next_type/next_dist/arrow_label/next_arrow_label 4항 · 터널 상호 배타 1항 · progress 0/50/100/null 4항 · 극단 590 B·완전 줄·UTF-8·16변형 불변식 5항 |
| `TestNaviHudV213Progress` | 20 | 출발 기준(기존) 4항 · 중간 시작 세션 기준(0·19·23·지터·불확실·비상식) 6항 · 재탐색 3항 · 공백/앱 변경/유휴/첫 0분/observeUnknown/빈 앱 6항 |
| `TestNaviHudV213Pip` | 25 | `PipWindowPolicy` 9항(SystemUI type3 거절·전체화면 거절 등) · supportsVisual 4항 · 3×3 이동 9/9 1항 + 실패별 로그 · 옛 앵커/무앵커/무창 거절 3항 · PIP→HudDisplayPacket 1항 · 소스 고정(이벤트·generation·xml·정책·우선순위·getBoundsInScreen) 6항 |

- 기존 31 스위트 전부 PASS 유지(실측 프레임 회귀 포함):
  V1 296 · V101 176 · V11 80 · V12 143 · V13 114 · V14 140 · V15 249 · V16 289 · V17 81 · V18 78 · V19 195 · V192 134 · V193 157 · V194 159 · V195 123 · V196 98 · V197 84 · V20 166 · V201 84 · V202 86 · V203 87 · V204 172 · V205 78 · V206Focused 77 · V207Focused 403 · V208Focused 59 · V209Focused 86 · V210Focused 25 · V211Recognition 39 · V212Recognition 7 · V212UploadInterval 13.
- 기대값 갱신(정당한 소스 변경): 동결 해시 `R0DemoUploader.kt`(패치+progress) 12스위트 · `AutoSampleStore.kt`(버전) 2스위트. `VisualReading` 생성자 호출 2곳(V20 `img1052Visual` · V205 `vr`)에 신규 필드 2개(`-1, false`) 추가. **단언 약화 0.**

---

## 4. 빌드 · APK · 비밀 스캔

- 오프라인 Gradle 8.7 `clean assembleDebug -PnavihudDumpKey="<빌드 주입 키(환경 변수)>"` → **BUILD SUCCESSFUL in 58s** (38 tasks). 클린 빌드 후 전수 테스트 재실행(위 4,076 PASS).
- 저장소 정규화: 작업 경로 → 공통 경로로 정규화, 소유자 실명 → `차주님`, NTFY topic → placeholder, `__pycache__`/keystore/`BuildConfig.java`/`local.properties` 제외.
- 비밀 스캔: `security_scan_v213.py` — 소스 ZIP·리포트·APK에서 findings 0건 확인.

---

## 5. 한계 · 실차 확인 필요

1. **PIP 실제 프레임**: 에뮬레이터 Naver PIP 실프레임이 없어 합성 프레임(실측 54×54 화살표 크롭을 170×112 창에 배치, 3×3)으로만 검증했다. 실제 PIP 노드가 `parseNaverPip` ID(`current/mini_tbt_content_container/icon/tv_distance…`)를 노출하는지, 화살표 픽셀이 기존 Naver 앵커·형태 판독으로 잡히는지는 실기기/에뮬 확인이 필요하다. 앵커가 없으면 코드 0(추측 없음)으로 동작한다.
2. **`next_dist=28 m` 실차 재현**: 재구성 사진은 해상도·JPEG 블러로 거리 숫자 판독이 −1이어서, 화살표 승격·tunnel 미생성·`next_type=7`은 실차 사진으로, `next_dist=28 m` 직렬화는 표시 패킷 단위 테스트로 검증했다. 실차 전체 해상도 프레임에서 숫자 판독까지 이어지는지 확인 필요.
3. **`progress_pct` 세션 기준의 의미**: 출발 시각이 없는 중간 합류 세션은 "세션 시작 시점의 남은 시간" 기준이다(실제 출발 기준 아님). 실차에서 `progress_pct=0.00`이 최초 전송되고 이후 남은 시간 감소에 따라 증가하는지, 재탐색 시 0으로 리셋되는지 확인 필요.
4. **HUD 렌더(navi_live)**: `next_dist` · `progress_pct=0.00` · `angle=330`이 차량 `0x23`/`0xC05`/6WB에 어떻게 표시되는지는 미검증(차량 설치·실차는 사용자 확인 전 금지).
5. **접근성 이벤트**: `typeWindowsChanged` 추가 후 다른 이벤트 수신 부작용은 없다(핸들러는 `TYPE_WINDOWS_CHANGED` + BOUNDS만 처리). 기존 실차 `UDP 47800`·`POST /upload` 경로는 변경 없음.

---

## 6. 재현 방법 (경로는 환경 변수로 대체)

```sh
# JDK 17 · Android SDK · Gradle 홈은 각자 환경 변수로 지정
gradle --offline --no-daemon --max-workers=2 clean assembleDebug -PnavihudDumpKey="$DUMP_KEY"   # 주입 키는 환경 변수로 전달
bash run_tests_compact.sh --verbose   # 35 suites · 4076 PASS · 0 FAIL
```
