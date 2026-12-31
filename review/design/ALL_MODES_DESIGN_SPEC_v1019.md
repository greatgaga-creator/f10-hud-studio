# ALL_MODES_DESIGN_SPEC_v1019 — F10 HUD 4대 화면 모드 전수 규격 (NAVI · PARKED · DRIVE · 6WB)

> 기준: **F10_HUD_AllInOne_Installer_v1.0.19.zip** (2026-12-31) — 차량 `navi_live v1.3.6` (3존 내비 렌더러) + `hud_mode_auto v4.9.2` (PARKED/DRIVE/6WB).
> 동봉 코드: `render_packet_3zone.py` (NAVI 0x18/0x2C/aux), `aux_gauge_21d.py` (NAVI 0x23), `parked_drive_renderer_v492.py` (PARKED · DRIVE · 6WB 렌더링 발췌, 원본 `hud_mode_auto.py` 줄번호 병기), `atlas_manifest.json` + `ATLAS_SPEC_v1019.md` (내비 3D 아틀라스 413 스프라이트/9 스타일).
> 모든 좌표는 **픽셀 원점 = 좌상단(0,0), x 오른쪽 / y 아래쪽**, 사각형은 명시가 없으면 `[x0, x1) × [y0, y1)` 반열림. 색은 `0xAARRGGBB`(코드) ↔ `#RRGGBB`.
> 실차 사진·비밀값·개인정보 없음 — 전부 코드 상수와 순수 렌더 미리보기에서 추출.

## 0. 한눈에 — 4모드 × 4하드웨어 표면

| 모드 | 트리거 | HUD 단말 0x02 (`0x17` 컨테이너 / `0x26` 프레임) | 계기판 6WB 단말 0x00 (`0x17` 컨테이너 / `0x0101 82/00`) |
|---|---|---|---|
| **NAVI** 안내 중 | NaviHUD 접근성 판독 → UDP 47800 패킷 (`navihud-hud-display-v1`) | `0x18` 286×42 · `0x2C` 286×115 · `0x23` 208×32 (21D 벡터) — `navi_live`가 단독 소유, `hud_mode_auto`는 HUD 쓰기 **일시정지** | 6WB는 계속 (기어·속도) — v4.8부터 `--daemon`이 NAV 중에도 6WB 송신 |
| **PARKED** 정차 중 | 엔진 정지/정차 (주행 RPM 0, 텔레메트리 유효) | `0x18` 286×42 (연비) · `0x2C` 286×115 (오일 게이지 + 2×2 그리드) | 동일 (기어 P + 속도 0) |
| **DRIVE** 주행 중 (내비 비활성) | RPM > 0 & NAV 아님 | `0x18` 286×42 (B47 5단계 RPM + 기어) · `0x2C` 286×115 (대형 타코 20×300 rpm) | 동일 (기어 + 속도) |
| **6WB** 계기판 | 위 모든 모드에서 상시 | — | `0x18/0x19` 305×44 비트맵(패널+///M+기어 태그) + `0x1F/0x20` 221×158 **21D 벡터** 대형 속도 |

- HUD 3존 색 규칙: 배경 알파 0(투명), `0x18`·`0x2C`는 **NBT_RLE32 비트맵**(`0xC05`), 예산 `0x18 ≤ 6,144 B` · `0x2C ≤ 10,240 B`.
- PARKED·DRIVE의 `0x18`/`0x2C`·6WB `0x18/0x19`는 `hud_mode_auto.py`의 자체 아틀라스(`m_hud_atlas.py`, RLE32-FLAT 선베이크 스프라이트/글리프)로 그린다. **내비 3D 아틀라스(`atlas_manifest.json`, 65 화살표 패밀리)와는 별개** — 내비 모드의 3D 화살표는 `navi_live`가 그린다.
- 스타일 이름(`kr20`·`c38`… = 내비 아틀라스 글리프 / `kr15`·`p34`·`g28`·`d35`·`d26`… = `m_hud_atlas` 스프라이트)은 각각의 아틀라스에서 미리 구워진 비트맵이다.

---

## 1. NAVI — 안내 중 (3존: `0x18` / `0x2C` / `0x23`)

렌더러: `render_packet_3zone.py` (`render_packet(packet)`, 단계별 자동 간소화 `max_level=5`) + `aux_gauge_21d.py` (하단 진행바).
패킷 입력: NaviHUD `HudDisplayPacket` JSON + 호스트 키 `destination`, `route_progress_pct`.

### 1.1 `0x18` 상단 바 — 286×42, 예산 ≤ 6,144 B (최악 4,248 B)

| 요소 | 좌표 / 기준 | 크기·스타일 | 색 | 코드 위치 |
|---|---|---|---|---|
| 핀 아이콘 (`ico_pin`) | `x0`, y=13 (요약 모드) / y=10 (도로명 모드) | 10×15 마스크, 핀 폭 10·간격 5(요약) / 4(도로명) | CYAN `#22E5FF` | `build_18` L676–776 |
| **목적지 요약 (kr20)** — v1.0.19 | 핀 + 텍스트 **그룹이 영역 가운데 정렬**, 텍스트 ink 좌상단 `(x0+15, 21)` 앵커=좌중(`lm`) | **`kr20` Pretendard-Bold 20 px**, 예 `3시간 19분 · 264km` ink 170×18 bbox [65,12,235,30] | CYAN | L709–745 |
| 요약 문자열 규칙 | `fmt_remain_min(remain_min)` + `" · "` + `fmt_km(remain_km)` → `3시간 19분 · 264km`; `remain_min` 199 & 배지 있으면 압축형 `199분 · 264km`; `180`→`3시간`; `45`→`45분`; 둘 다 없으면 생략 | `split_street_text()`가 R0 `street`의 ETA(`00:13`)·중복 `264km` 토큰을 제거 | — | L496–538, L709–722 |
| 도로명 폴백 행 (요약 없을 때) | 도로명 있으면 pin y=10 + 텍스트 `(x0+14, 14)` 앵커 좌상(`lt`); 도로명 없이 거리만 있으면 텍스트 `(region_right/2, 21)` 앵커 중앙(`cm`) | `kr14` 14 px, `도로명 + ` ` + km`; 넘치면 뒤를 `…`로 잘라 맞춤 | CYAN | L748–776 |
| **안전 배지 필 (amber)** — 선택 | 우측 정렬 `x0 = 278 − w`, y=11, 높이 **20** (`pill20_*` 9-슬라이스 테두리 + `ico_warn`/`ico_bus` + 텍스트) | 텍스트 `kr14`, pad 5/5, 아이콘 간격 3; `버스…`로 시작하면 `ico_bus`, 그 외 `ico_warn` (10×8). 배지가 있으면 텍스트 영역 `region_right = x0 − 10` | AMBER `#FF8A00` | L693–707, `draw_pill` L643–674 |
| 배지 문구 | `safety_badge_text` 우선, 없으면 `warn_label(warning_zone_type)`+`fmt_dist(warning_dist_m)` 예 `보호 225m` | 보호=어린이보호구역(`school`/`child`/`child_zone`/`school_zone`), 노인, 미끄럼 | — | `WARN_LABEL` L119 |

### 1.2 `0x2C` 메인 존 — 286×115, 예산 ≤ 10,240 B (최악 10,240 B = 자동 간소화 발동)

**고정 앵커(불변):** 3D 주 화살표 슬롯 x 5–85 · 가운데 텍스트 열 중심 `CX_MID = 155` (좌한 `COL_L=98`, 우한 `COL_R=212`, 가용 114 px) · 속도 링 중심 `(238, 28)` 반경 22 (46×46 셀) · 차선 행 중심선 y=101.5, 우측 정렬 끝 x=276.

| 요소 | 좌표 / 기준 | 크기·스타일 | 색 | 비고 |
|---|---|---|---|---|
| **주 화살표** `main_<family>` | 아틀라스 기본 앵커 `(ox, oy)` — 예 `straight` ox=30, oy=13, 54×85 | 4색 팔레트 팔레트(`'1'` RIM `#B8FCFF` · `'2'` CORE `#00C4E8` · `'3'` RIB `#5CF2FF` · `'4'` DARK `#007594`) | 팔레트 | 65 패밀리 전수: `all_arrows_sheet_v1019.png`, `ATLAS_SPEC_v1019.md` §4. 간소화 단계에 따라 `main` → `__lite` → `__flat` → `__solo` (main/lite 54×85~88×92, flat 동일 bbox, solo는 `bbox_solo`) |
| **주 거리** | 가운데 열 가운데 정렬, y는 스택 계산(아래) | 숫자 Chakra `c38` (→ 폭 넘치면 `c30`) **WHITE `#FFFFFF`**; 단위 `m`/`km` `c20` CYAN, 숫자 ink 우하단에 좌하(`lb`) 정렬 +4 px | WHITE / CYAN | 예 `225m` → dist [112,14,199,40] |
| **비보호 배지** (선택) | 가운데 열 가운데, 높이 19 (`pill19_*`), 테두리 | `kr14`, pad `pad_turn` (7→6→5→3) | AMBER `#FF8A00` | 문구 `비보호` (`unprotected_turn`) |
| **다음 턴 행** — v1.0.19 2× | 미니 화살표 + 간격 6(리트 4) + 거리 블록, 가운데 정렬 | `minibig_<family>` 21×32~28×23 **1비트 마스크 → CYAN**; 거리 Chakra `c30 → c24 → c17 → n13` + 단위 `c20`, CYAN | CYAN `#22E5FF` | 기준 패킷 `↰ 69m` → arrow [110,58,138,81], dist [144,60,199,81] (ink 55×21); `next_big=False`면 레거시 `mini_*`+`n13` |
| **세로 스택** | 영역 y 4–88 안에서 수직 중앙 정렬, 행 간 `gap_v` 6(level 0)/5 | v1.0.19 간격 보정: dist·badge 행 **최대 −4 px 상승**(`NEXT_RAISE_PX`, 잉크 상단 ≥ `NEXT_TOP_MIN` 14), next 행 **최대 +8 px 하강**(`NEXT_DROP_PX`, 잉크 하단 ≤ `NEXT_BOTTOM_MAX` 92). 차선 행(잉크 ~94+) 침범 금지 | — | L971–991 |
| **속도 제한 링** (선택) | 중심 `(238, 28)` | `speed_disc` 34×34 마스크 **WHITE** → 숫자를 **투명 펀치아웃**(`c24` 2자리 / `c17` 3자리, 앵커 중앙) → `speed_ring` 44×44 마스크 **RED** (셀 46×46, 앵커 −22,−22) | WHITE / RED `#FF2B30` | `speed_limit_kmh>0`일 때만 |
| **카메라·단속 / 터널 배지** (선택) | 우측 정렬 `x0=278−w`, y 후보 **54 → 74** (빈 자리 탐색; 겹치면 아이콘 제거 → 거리만 → 패딩 4) | amber 필 높이 19 (`pill19_*`), `kr14` + `ico_camera` 11×9 (터널은 `ico_tunnel` 10×9) | AMBER | 문구 예 `과속 120m`·`신호`·`구간`·`이동식`·`터널 300m`; `CAM_LABEL` L121, `CAM_LABEL_FROM_TEXT` L122 |
| **차선 행** (선택) | 우측 정렬 끝 x=276, 중심 y=101.5; 슬롯 폭 arrow 9 / box 17 / div 2 / ell 11 / hp 14; 간격 level0 gap 15·boxgap 5, 우측에 `hp` 앞 5 | `lane_arrow` 9×14 **LANE `#C9D8E8`**, `lane_box` 17×17 **CYAN `#22E5FF`**(권장 차선), `lane_div` 2×15 DIV `#7E8FA6`, `lane_ell` 11×4 LANE, `lane_hp` 14×8 LANE; 2~8차선, 권장 없으면 `lane_active_flags`, 말줄임은 중앙 근처 슬롯을 `ell`로 치환 | LANE / CYAN / DIV | L778–851 |
| **간소화 사다리 L0→L5** | L0: main, gap 15, boxgap 5, div·ell·hp·cam_icon·pill_border, big `c38`, pad_turn 7, pad_cam 5 → L1: gap 10, div 끔 → L2: `__lite` → L3: gap 6, boxgap 2, ell 끔, cam_icon 끔 → L4: `__flat`, gap 5, pill_border 끔, big `c30` → L5: `__solo`, gap 4, hp 끔 | 예산 초과 시 한 단계씩 재렌더, next_big 폴백은 같은 단계에서 소형 next 행으로 먼저 시도 | — | `LADDER` L853–868, `render_packet` L1281–1326 |

### 1.3 `0x23` 하단 보조 게이지 — 208×32, **21D 벡터** (BMW 오렌지 단색, 흰색 0%)

렌더러: `aux_gauge_21d.py` v1.4 — 실차 확인(2026-12-30, IMG_1131/1132): `0x23`은 **21D 벡터만 표시**(`0xC05` 비트맵은 ACK OK지만 안 보임). 색 코드는 `21B`로 지정, `0x02` = BMW 오렌지.

| 요소 | 좌표 (`x1,y1` 미포함) | 색 | 비고 |
|---|---|---|---|
| 시작 기준봉 | `(10, 6)–(12, 26)` 2 px 폭 | `0x02` | 항상 |
| 도착 기준봉 | `(188, 6)–(190, 26)` 2 px 폭 | `0x02` | 항상 |
| 25/50/75% 바닥 점 | `(55/100/145, 23)–(57/102/147, 26)` 2×3 px | `0x02` | 항상 |
| **메인 바 (8 px)** | `(fill_x, 12)–(190, 20)` 우측 고정, 왼쪽이 오른쪽으로 줄어듦: `fill_x = clamp(10 + round(elapsed_frac × 180), 10, 190)` | `0x02` | `pct=0` 180 px 만땅(10..190) → `38%` 78..190(112 px) → `62%` 122..190(68 px) → `91%` 174..190(16 px) → **`100%`(도착) 메인 바 없음** |
| 명령 형태 | 사각형마다 `0x21B`(inst=0x23, 색 u8) + `0x21D`(inst, item 1..N, type 3=채움, n=4, 4점 `(x0,y0)(x1,y0)(x1,y1)(x0,y1)` 빅엔디언) 쌍; 송신 전 `0x220 0x23` 클리어 → `0x204 0x23 01` 표시 | — | `pct=0..99`: 6 사각형 / 12 명령 / **150 B**; `pct=100`: 5 / 10 / **125 B** (예산 ≤ 1,008 B). `progress` 없음/비숫자/NaN이면 그리지 않고 **레이어 숨김** (`0x220` clear + `0x204 0x23 00`) |
| 레거시 `0xC05` aux (200×32) | `render_packet_3zone.py` `build_aux` L1210–1244: `--aux-id 0xC05` 시험 경로에만 잔존 (흰 `#FFFFFF` + 오렌지 `#FF8A00` 2색, `aux_fill_l/m/r`, `aux_frame`, `aux_marker` 마스크) | 2색 | 운영 아님 |

### 1.4 NAVI 화면 전체 미리보기

- `v1019_final_spacing_3x.png` — 4패널: ① v1.0.18(이전) ② v1.0.19 1차 ③ 최종 간격(18 px, dist [112,14,199,40] · next arrow [110,58,138,81] · next dist [144,60,199,81]) ④ 최종+안전 배지(`199분 · 264km` 압축, 18 px 간격, RLE 6,480 B, 겹침 0). 3× 확대, 기준 패킷: 225 m 우회전 · ↰ 69 m · 제한 30 · 진행률 35% · remain 199분/264 km.
- `v1018_roundabout_clock_12_preview.png` — 회전교차로 24방향(12시계 × cw/ccw) 실제 렌더러 + 65-family 아틀라스, 286×115.
- `all_arrows_sheet_v1019.png` — 65 패밀리 전수(주 화살표 + minibig + mini + 코드/라벨/크기/RLE).
- `all_ui_masks_sheet_v1019.png` — UI 마스크 23종(핀·카메라·터널·경고·버스·차선 5종·필 6종·속도 디스크/링·aux 5종).

---

## 2. PARKED — 정차 중 (`0x18` 연비 스트립 + `0x2C` 오일 게이지 + 2×2 그리드)

렌더러: `parked_drive_renderer_v492.py` → `render_parked_18` (원본 `hud_mode_auto.py` L1938) + `render_parked_2c` (L2132). 미리보기: `v4_9_final_parked_dpf_red_3x.png`(v1.0.19 최종), `v1013_parked_overlap_compare_3x.png`(실차 상단 겹침 BEFORE/AFTER).

> **실차 제약(v4.9)**: 실차에서 `0x2C` 레이어는 `0x18` 스트립의 약 30행에서 시작한다(`0x2C` 행 0 = `0x18` 행 30) → `0x2C` 행 0..11은 `0x18` 뒤에 가려진다. 그래서 PARKED `0x2C`의 **모든 픽셀은 `PARKED_SAFE_TOP = 12` .. 114** 안에만 둔다(상단 여백 12행 비움).

### 2.1 `0x18` 연비 스트립 — 286×42 (PARKED)

| 요소 | 좌표 (ink 기준) | 스타일·크기 | 색 |
|---|---|---|---|
| `ico_avg` 아이콘 | (4, 7), tight 13×13 | `m_hud_atlas` `ico_avg` | `PK_C_AVG` **#22E568** (에메랄드) |
| 라벨 `연비` | (20, 7) | `kr15` (Pretendard Black 톤 한글) | #22E568 |
| 큰 숫자 `16.0` | (93, 1) ink 좌상단 | `p34` 34 px, **흰 코어 `PK_NUM_CORE` #F7FBFF** + 1단계 에메랄드 헤일로(`glow=#22E568`, alpha 255). 값 없으면 `--` + MUTED #8A93A6 | 코어 #F7FBFF / 헤일로 #22E568 |
| 단위 `km/L` | (159, 14) | `p15` | #22E568 |
| `///M` 로고 | (242, 5), tight 40×15 | `m_logo_t` (v4.5.1 공식 비례: `#0099E5` / `#1D3F9E` / `#E22718` 사선 3줄 + 흰 M) | 트라이컬러 + WHITE |
| 16칸 사선 바 | `p18_c0..p18_c15` 스프라이트 기본 위치(홈), 0..25 km/L 전 스케일 | `lit = round(gauge_fraction("avg", avg) × 16)`; 예 16.0 km/L → 10칸 점등 | 점등 #22E568 / 미점등 `PK_DIM_CELL` **#4B5464** |
| `STALE` 표시 | (236, 2) 우측 정렬 ink | `xs` 스타일, 텔레메트리 오래됨일 때만 | ORANGE **#FF6B1A** |

### 2.2 `0x2C` 왼쪽 원형 오일 게이지 (중심 59, 62)

| 요소 | 좌표 / 규격 | 색 | 비고 |
|---|---|---|---|
| 아크 밴드 | 중심 (59, 62), **r 41.5..50** (v4.9: r_out 54→50, r_in 45→41.5), **300° 스윕**, 시작 120°, 40..140 °C; 12개 평면 열 파셋 (`ARC_NDIR=12`) | **점등 파셋** = 진행률까지만 `ARC_STOPS` 보간 12색: 0.00 `#22D3EE` → 0.18 `#38BDF8` → 0.42 `#22E568` → 0.68 `#FFD426` → 0.86 `#FF8A1E` → 1.00 `#FF3B30`; **빈 트랙** `PK_TRACK` **#2C3440** | `GAUGE.arc_pixels()` 2,066 px 픽셀 테이블; `fill_q = frac × 300 × 100` |
| 눈금 10 °C × 11개 (40..140) | `g_tick_<t>` 스프라이트 홈 위치 | 90 °C 정상 = **#22E568**; 짝수 k(40,60,…) = `PK_ICE` **#E8F2FF**; 홀수 k = `PK_TICK_MINOR` **#8A94A6** | |
| 바늘 | `g_needle_<int(temp)>` 홈 위치 (40..140 클램프) | **흰색 #FFFFFF** (외곽 아크 밴드 위) | |
| 스케일 끝 라벨 `40` / `140` | (29, 108) / (78, 108) | `gs_40`·`gs_140` 또는 `g9`; `PK_SCALE_LABEL` **#9AA6B8** | |
| 중앙: `ico_oil` | (36, 36) tight | **아크 팁 파셋 색**(`oil_tip_color(temp)`) | v4.9 +3행 |
| `오일` 라벨 | (57, 34) `gs_oil` 또는 `kr15` | 팁 색 | |
| 큰 숫자 | `gn<N>` + 헤일로 `gn<N>h` (없으면 `g36` 폴백), ink top y=51, **중심 x = 59** (반올림 half-up), 19행 `PK_NUM_ROWS`; 값 없으면 `--` | 코어 `PK_NUM_CORE` **#F7FBFF**, 헤일로 = 아크 팁 색 | 예 `92` |
| `°C` | (53, 80) `gs_degc13` 또는 `g13` | 팁 색 | |

### 2.3 `0x2C` 오른쪽 2×2 크로스헤어 그리드

- 열 x 시작 **`PK2_GRID_COL_X = (125, 208)`**, 행 y 시작 **`PK2_GRID_ROW_Y = (12, 64)`** (v4.9: 2/61 → 12/64, 피치 61→52), 셀 폭 74 (`PK2_CELL_W`), 바 폭 72·기울기 3·8행·6칸.
- 구분선 `PK_DIVIDER` **#5F6979**: 세로 `x 202..203, y 12..113` / 가로 `y 61..62, x 122..284`.

| 셀 (열,행) | 라벨·아이콘 | 색 (라벨·숫자·단위·점등 칸) | 스케일 / 존 컬러 | 눈금 ▼ (흰색, y0+35..38) |
|---|---|---|---|---|
| **연료** fuel (0,0) | `ico_fuel` + `연료`(`gl_fuel`) | `PK_C_FUEL` **#00CFFF** (시안) | 0..70 L, `0..10` RED / `10..20` AMBER / `>20` GREEN(존컬러) — 셀 자체 색은 #00CFFF 고정 | 없음 |
| **수온** cool (1,0) | `ico_cool` + `수온`(`gl_cool`) | `PK_C_COOL` **#2B8CFF** (블루) | 0..120 °C, `<88` CYAN #22D3EE / `88..104` GREEN #2CEB68 / `105..109` AMBER #FFB020 / `≥110` RED #FF2438 | **90 °C** (`PK18_WHITE` #FFFFFF) |
| **배터리** battery (0,1) | `ico_bat` + `배터리`(`gl_battery`) | `PK_C_BAT` **#FFD426** (옐로) | 0..100 %, `<30` RED / `30..59` AMBER / `≥60` GREEN | **80 %** (흰색) |
| **DPF** soot (1,1) | `ico_dpf` + `DPF`(`gl_dpf`) | **`RED_DPF` #FF3B30** (v4.6 DPF 레드) | soot 0..45 g, `<20` GREEN / `20..38` AMBER / `≥38` RED | **30 g** 재생 주의 (흰색) |

**셀 내부 레이아웃 (y0 기준):**
1. 라벨 행 — 아이콘 tight 상단 `y0 + round(7 − ih/2)`, 라벨 ink x = `x0 + iw + 3`, y = `y0 + 1`(+세로 중앙 보정, 12행 밴드); `kr14` 폴백. 값 없으면 MUTED.
2. 숫자 — `g28` 28 px 사전 베이크 통짜 스프라이트 `gnf0..70`(연료) · `gnc0..120`(수온) · `gnb0..100`(배터리) · `gns0..450`(DPF ×10, `12.4g`→`gns124`), ink 좌상단 `(x0, y0+15)`, 높이 19행; 없으면 `parked_number()` → `--`. 형식: 연료 `%dL`, 수온 `%d°C`, 배터리 `%d%%`, DPF `%.1fg`(≥100이면 `%d`).
3. 단위 — `gu_L` / `gu_degC` / `gu_pct` / `gu_g` (폴백 `g12`), **우측 정렬 우끝 = x0+74**, 하단 = 숫자 ink 하단(`y0+15+19`).
4. 6칸 사선 바 — `g_cell` 12 px 피치, 첫 칸 `(x0, y0+39)`, 점등 = `round(frac × 6)`, 점등 셀 = 셀 색 / 미점등 = `PK_DIM_CELL` **#4B5464**.
5. 목표 눈금 ▼ — `g_tick` 3 px 폭, x = `x0 + 3 + frac_t × (72 − 3)`, y = `y0 + 35`, 색 `PK18_WHITE` 흰색.

**데이터 소스(디자인 참고):** 수온 = DDE `nbt_sport` 0x461B 우선 → CDS `engine.temperature.engine`; 오일 = 0x4517 → `engine.temperature.oil`; DPF soot = DDE 0x44BE × 0.015259 g; 연료 = `sensors.fuel.tanklevel`(70 L 탱크); 배터리 = `sensors.battery` %; 연비 = `driving.averageConsumption.averageConsumption1` (참조 마크 16.0 km/L, 최대 25).

### 2.4 PARKED 상태 규칙

- 단일 페이지(v4.6): 2페이지 교대 없음(`PARKED_PAGE_COUNT = 1`), 5초 스왑 폐지.
- 재전송 게이트: `PARKED_MIN_SEND_MS = 3000 ms`, 수온·오일은 `int(round(v))` ±2 °C 히스테리시스, SOOT 0.1 g 단위 비교 → 미세 진동으로 재전송/깜빡임 없음.
- NAV → PARKED 복귀 첫 프레임은 공유 부모 `0x204 0x17 01` + `0x204 0x26 01` 재표시(v4.9.1).

---

## 3. DRIVE — 주행 중 (내비 비활성)

렌더러: `render_drive_18` (L2306) + `render_drive_2c` (L2351). 미리보기: `v4_6_drive_1850_green_4_blue_3x.png`, `v4_6_drive_2350_amber_P_green_3x.png`, `v4_6_drive_2800_red_R_red_3x.png`.

### 3.1 `0x18` — B47 5단계 RPM 컬러 + 고정색 기어 배지 (286×42)

| 요소 | 좌표 | 스타일·색 |
|---|---|---|
| 큰 RPM 숫자 | 중심 x=`DRV18_RPM_CX` **112**, cap-top y=`DRV18_NUM_CAP_Y` **2**, 가운데 정렬, 천 단위 콤마(`format_rpm(2350)`→`2,350`) | `d35` 35 px 이탤릭. **코어 = `_mix_white(accent, 45)`**(강조색을 흰색 쪽 45% 혼합), **헤일로 = accent** (1스텝 flat, alpha 255). 값 없으면 `--` MUTED |
| **B47 5단계 accent** (숫자 헤일로·라벨·밑줄에만 적용) | `< 1100` `ST_IDLE` **#7DD3FC** · `1100–1599` `ST_SKY` **#38BDF8** · `1600–1999` `ST_GREEN` **#22E568** · `2000–2599` `ST_AMBER` **#FF9F1C** · `≥ 2600` `ST_RED` **#FF3B30** | `B47_RPM_STAGES` L2207–2214, `b47_rpm_stage` L2216 |
| `RPM` 라벨 | 중심 x=112, cap-top y=`DRV18_LABEL_CAP_Y` **31** | `d10` 10 px, 색 = `_mix_white(accent, 55)` |
| 밑줄 2획 | y **35..36** (`DRV18_UNDER_Y0=35, Y1=37`), 왼쪽 `112−58 .. 112−22`, 오른쪽 `112+22 .. 112+58` (각 36×2 px) | accent 원색 |
| **기어 배지** | 프레임 `frame_gear` 마스크 좌상단 **(226, 5)**; 글리프 `d26` 가운데 정렬 중심 x=`258.5`, cap-top y=12 | 프레임·글리프 모두 **고정 기어색**(RPM 컬러와 무관): `P`/`N` **#22E568**, `R` **#FF3B30**, 전진 `1..8` **#2B9BFF**, 그 외 `GEAR_MUTED` **#9AA3B4**; 글리프 코어 `_gear_core`(초록→#F2FFF2, 빨강→#FFF2F0, 파랑→`_mix_white(파랑,86)`) |
| `[ DEMO ]` 배지 (데모 값일 때만) | 프레임 `frame_demo` (8, 4); `DEMO` `xs` 가운데 x=8+21, y=4+5.5 | 프레임 `DEMO_LINE` **#FFB454**, 글자 `DEMO_CORE` **#FFD9A6** |
| 기어 표시 규칙 | `format_gear_display`: `D4/M3/S2 → 4/3/2` (**숫자만**, 접두사 없음), `P`/`R`/`N`/`D`는 그대로, 미확인 `--` | `gear_fixed_color` L2230 |

### 3.2 `0x2C` — 대형 flat_tall 타코미터 (286×115)

| 요소 | 좌표 / 규격 | 색 |
|---|---|---|
| `///M` 로고 | `m_logo_pk` 홈 **(5, 7)** | 트라이컬러 + 흰 M |
| 눈금 숫자 1..6 | x = `5 + round(272 × k / 6)` (= 5, 50, 96, 141, 186, 232, 277 기준; k=1..6), cap-top y=`DRV_RULER_CAP_Y` **5**, 가운데 정렬 | `d27` 27 px; `rpm ≥ k×1000`이면 `MARK_LIT` **#F4F7FF**, 아니면 `MARK_DIM` **#8D96A6** |
| 500 rpm 틱 12개 | x = `5 + round(272 × j / 12)`; 1,000 rpm(짝수 j)은 **굵게 3 px** `(tx−1, 44)–(tx+2, 54)`, 500 rpm(홀수)은 **2 px** `(tx−1, 49)–(tx+1, 54)` | 굵은 틱 `RULER_TICK_MAJOR` **#9AA6B8** / 얇은 틱 `RULER_TICK` **#6C7788** |
| **20 세그먼트** (각 300 rpm, 0..6,000, `RPM_MAX=6000`) | `xa = 5 + round(i × 13.6 + (13.6 − 8) × 0.5)`, 폭 8 px; 바닥 `DRV_BAR_BOT = 108`(마지막 행 107) | — |
| 점등 세그먼트 | **y 58..107 (50 px 높이)**, 세그먼트 중심 rpm `mid=(i+0.5)×step`으로 `drive_zone_color(mid)` — IMG_1057 그라디언트(경계 하드): `0..3000` ICE #FFFFFF→SKY #38BDF8 · `3000..4000` YELLOW #FFD43B→GOLD #FFA818 · `4000..5000` GOLD→ORANGE #FF6B1A · `5000..6000` CRIMSON #FF1F3A→#FF3B55 | `drive_zone_color` L1704, `ZONE_*` L336–342 |
| 비점등 세그먼트 | **y 100..107 (8 px)**: 첫 행(100) 1 px 테두리 + 7행 옅은 채움; 일반 `DRIVE_OFF` **#6F7787** / `#3A414D`, 적색존(`mid ≥ RPM_REDLINE 5000`) `DRIVE_OFF_RED` **#7A2B33** / `#4A2026` | |
| 점등 상단 레일 | y **56..57** (2 px), 점등 구간 각 세그먼트 폭으로, 500 rpm 밴드 색 = `_mix_white(drive_zone_color(band), 55)` | 밝은 혼합색 |
| 45° 하강 대각 | 경계 `edge_x = 5 + round(lit × 13.6)`에서 y 56→98까지 42행(`DRV_DIAG_DROP`), 폭 2 px, x 이동 `edge_x + t` | 끝 밴드색 `_mix_white(...,55)` |
| 비점등 상단 레일 | y **98..99** (2 px), `edge_x..278` | `RAIL_DIM` **#7E8899** |
| 비점등 `0x2C` 재전송 게이트 | `DRIVE_MIN_SEND_MS = 1500 ms`, RPM 데드밴드 ±10 rpm, **0↔양수 RPM 경계는 즉시 전송** | |

> `0x18`의 B47 5단계(1100/1600/2000/2600)와 `0x2C` 바 그라디언트(3000/4000/5000)는 **의도적으로 다른 스케일**이다 — 상단 숫자는 일상 주행 체감용, 타코 바는 고회전 레드라인(5000+) 강조.

---

## 4. 6WB — 계기판 (듀얼 존: `0x18/0x19` 비트맵 + `0x1F/0x20` 21D 벡터)

단말 0x00, 컨테이너 `0x17`. 미리보기: `v4_7_6wb_dual_preview_8_188_3x.png` (기어 8, 188 km/h). 렌더러: `render_cluster_18_dual_gear` (L2526) + `m_6wb_vector.build_plane` (v4.7). 레거시 v4.4 `render_cluster`(0x18/0x19에 속도 숫자까지 넣던 단일 비트맵)는 `CLUSTER_VEC_ENABLE=0`일 때만.

### 4.1 `0x18 / 0x19` 상단 스트립 — 305×44, `0xC05` NBT_RLE32 (더블 버퍼)

| 요소 | 좌표 / 규격 | 색 |
|---|---|---|
| 다크 글래스 패널 | `panel_cl` at **(2, 2)** (305×44 안, 사방 2 px 여백) | `CLUSTER_BG` **#070A10** |
| 1 px 헤어라인 엣지 | `panel_cl_edge` at **(2, 2)** | `CLUSTER_EDGE` **#243040** |
| `///M` 트라이컬러 로고 | `M6V.logo_art()` — 벡터 폴리곤을 픽셀로 구운 아트, **잉크 높이 22 px**(`CLUSTER_DUAL_LOGO_H`), 세로 중앙(`(44 − ink_h)/2`, half-even), 가로는 아래 그룹 중앙 정렬 | `#0099E5` / `#1D3F9E` / `#E22718` + 흰 M |
| 기어 태그 프레임 | `frame_gear_cl` 60×36, y = **4** (`CLUSTER_DUAL_GEAR_Y`); **로고 잉크와 기어 프레임 잉크 사이 간격 26 px**(`CLUSTER_DUAL_GEAR_GAP`); 그룹 총 잉크 폭 `로고 잉크 + 26 + 프레임 잉크`를 x 중앙 정렬 | 고정 기어색 |
| 기어 글리프 | `d26` 26 px, 중심 x = `gx + 12.5 + (60 − 12.5 − 3)/2`, cap-top `gy + (36 − cap_h)/2` | 프레임과 같은 색(코어 `_gear_core`): P/N **#22E568**, R **#FF3B30**, 1..8 **#2B9BFF** |
| (레거시 v4.4 전용) | `m_logo_cl` (10,11), 기어 태그 (76,4), `div_slant` (146,8), `km/h` `sm` 우측정렬 x=294 y=27 `CLUSTER_KMH` #8FE3FF, 속도 숫자 `cs` 우측정렬 `CLUSTER_SPEED_CORE` #FFFFFF | — |

- RLE32 크기: **P 2,784 / 4 2,792 / R 2,840 / 8 2,832 B** (≤ 5,120 B). 기어 표시가 바뀔 때만 재전송.

### 4.2 `0x1F / 0x20` 벡터 속도면 — 221×158, **21D 폴리곤만** (비트맵 미표시)

`m_6wb_vector.py` v4.7: Chakra Petch Bold Italic 글리프를 정수 픽셀 폴리곤으로 베이크.

| 요소 | 좌표 / 규격 | 21B 색 인덱스 (팔레트 RGB는 문서용) |
|---|---|---|
| **대형 속도 숫자** | **124 px** (`SPEED_PX`), 잉크 가로 중심 = 평면 중심 x=110.5, 세로는 `숫자 잉크 + 10(KMH_GAP) + km/h 잉크` 블록을 평면 세로 중앙(`(158 − block_h)/2`, half-even). 카운터 구멍(0·4·6·8·9)은 별도 홀 폴리곤 | `0x04` WHITE (야간 Comfort 고정 흰색 오버라이드 `0x0B`), RGB #FFFFFF / #FBFBFB |
| `km/h` | **38 px** (`KMH_PX`), 숫자 아래 10 px 간격, 같은 중심 | `0x05` 회색 (#B5B5B5) |
| 좌우 빨간 강조 스트로크 | `km/h` 잉크 하단 +1 y에서 두께 3 px(`ACCENT_H`), 폭 26(`ACCENT_W`), 좌우 각각 `km/h` 잉크 가장자리에서 8 px(`ACCENT_PAD`) 바깥으로 | `0x02` 빨강 (#E12237) |
| 카운터 구멍 | 숫자 홀 폴리곤을 마지막에 덮어 씀 | `0x0A` 검정 (#0A0A0A) |
| 3자리 속도(≥100) | 잉크 폭이 x 2..218을 넘으면 **균일 축소**(`FIT_TARGET_W=212`, 0.985씩, 예 188은 124 px 원본 그대로) | — |
| 좌표 가드 | 모든 정점 x 2..218, y 2..155; 폴리곤당 정점 ≤ 100 (`Stream(400)`) | — |
| 프레임 시퀀스 | `0x220 [inactive]` clear → (그룹마다 `21B` + `21D` type 03 채움) → `0x20E [old][new]` 표시 스왑 → `0x220 [old]` clear. 선택 `0x204 0x17 01` | — |
| 갱신 규칙 | 정수 km/h가 바뀔 때만 재도색(더블버퍼 스왑), 같은 값이면 0프레임 | 속도 0..999 (`normalize_speed`) |

---

## 5. 모드 전환·타이밍 (디자인에 영향 주는 경계조건)

| 규칙 | 값 | 의미 |
|---|---|---|
| NAV_ACTIVE | NaviHUD가 0x02 HUD를 소유 | `hud_mode_auto`는 HUD(`0x18/0x2C`) 송신 정지, 6WB(0x00)는 계속 |
| NAV → PARKED/DRIVE 복귀 | 첫 프레임 `0x204 0x17 01` + `0x204 0x26 01` 강제 재표시 | 공유 부모 숨김 방지 |
| PARKED 재전송 | ≥ 3,000 ms, 수온·오일 ±2 °C 히스테리시스, soot 0.1 g | 깜빡임 방지 |
| DRIVE 재전송 | ≥ 1,500 ms, RPM ±10 rpm 데드밴드, 0↔양수 경계 즉시 | 깜빡임 방지 |
| 6WB 클러스터 | 기어 텍스트 변경 시 비트맵, 정수 속도 변경 시 벡터 스왑 | 0프레임 = 무변화 |
| ACK 타임아웃 | 1.0 s (`ACK_TIMEOUT_SECONDS`), 실패 레이어는 다음 루프에 재시도 | |

## 6. 좌표·색·폰트 빠른 참조 (요약)

- **폰트 계열**: Pretendard Bold/Black 계열(한글 `kr12/kr14/kr15/kr20`, 숫자 `n13`, PARKED 숫자 `p34/p15/pn/g28/g36/gn*`) + Chakra Petch Bold Italic(거리 `c17/c20/c24/c30/c38`, 6WB 속도 124 px, RPM `d35/d27/d26/d10/cs`, km/h 38 px). 전부 **사전 베이크 1비트/4색 비트맵** — 런타임에는 폰트 파일 없음.
- **공용 색**: CYAN `#22E5FF`(내비 주 텍스트) / AMBER `#FF8A00`(내비 배지, `0x23` 0x02) / WHITE `#FFFFFF`(내비 주 거리, 속도판 디스크) / RED `#FF2B30`(내비 속도 링) / LANE `#C9D8E8` / DIV `#7E8FA6`; PARKED·DRIVE 색표는 §2·§3, 6WB 색표는 §4.
- **해상도**: HUD 3존은 286 px 폭(실차 HUD 윈드실드 투사), 6WB는 305×44 스트립 + 221×158 속도면. 미리보기 PNG는 3× 또는 4× 최근접 확대.

---

*출처: `F10_HUD_AllInOne_Installer_v1.0.19.zip` — `f10_hud_navi_live_v1_1/render_packet_3zone.py`, `aux_gauge_21d.py`, `atlas_manifest.json`; `afternoon_kit_v4_7/hud_mode_auto.py` v4.9.2, `m_6wb_vector.py`, `m_v46_gauge.py`. 비밀값·개인정보 없음.*
