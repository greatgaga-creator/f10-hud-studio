# README_DESIGN_INDEX — F10 HUD 디자인 검토 자료 인덱스 (v1.0.19 / v4.9.2 / NaviHUD v2.1.3)

> 제미나이 엔터프라이즈가 **요약이 아닌 실제 운행 코드와 실제 렌더 미리보기**를 1:1로 보고
> ① 안내 중(NAVI) ② 정차(PARKED) ③ 주행(DRIVE) ④ 계기판(6WB) 의 **모든 요소를 처음부터 다시 설계**할 수 있게 모은 공개 검토 패킷입니다.
> 이 저장소는 **Public** — 비밀값·개인정보·실차 사진·로컬 경로는 전부 제거하고 스캔 0건을 확인했습니다.

---

## 0. 파일 목록 (review/design/)

| 파일 | 종류 / 크기 | 무엇을 담고 있나 | 대응 모드 · 요소 |
|---|---|---|---|
| `render_packet_3zone.py` | 코드 · 1,404줄 · 57 KB | **v1.0.19 실제 3존 내비 렌더러 원본** (변형 없음). `Atlas`/`blit_pal`/`blit_mask`/`build_18`/`build_2c`/`build_aux`/`render_packet` + `LADDER` 간소화 사다리, 좌표 상수 L100–118 | NAVI — `0x18`·`0x2C`·레거시 aux |
| `aux_gauge_21d.py` | 코드 · 228줄 · 9.6 KB | **v1.0.19 실제 `0x23` 8 px BMW 오렌지 바 렌더러 원본** (21B/21D 21D 벡터, v1.4) | NAVI — `0x23` 하단 진행바 |
| `parked_drive_renderer_v492.py` | 코드 발췌 · 1,840줄 · 71 KB | **`hud_mode_auto.py v4.9.2`의 PARKED·DRIVE·6WB 순수 렌더링/레이아웃 발췌** (원본 줄번호 `# --- [hud_mode_auto.py L…-L…] ---` 병기; 설정·통신·CLI 생략). 색표·치수·`,` `render_parked_18`·`render_parked_2c`·`render_drive_18`·`render_drive_2c`·`render_cluster`·`render_cluster_18_dual_gear`·`cluster_vector_speed` | PARKED · DRIVE · 6WB 전체 |
| `atlas_manifest.json` | 원본 JSON · 57 KB | v1.0.19 아틀라스 **전체 매니페스트 원본** — 65 families(+bbox/크기/RLE 바이트/노트), 413 sprites 메타, 9 glyph styles, palette, code_map/label_map, bearing map, v1019_additions | NAVI 아틀라스 데이터 원본 |
| `ATLAS_SPEC_v1019.md` | 문서 · 22 KB | 매니페스트 + 실제 `sprites.bin`에서 기계 추출한 전수 표: **패밀리 65**(#·key·라벨·codes·크기·RLE·mini/minibig·설명) · **UI 마스크 23** · **글리프 스타일 9** · 팔레트 10색 · code_map · label_map · 회전교차로 방위표 · 아틀라스 읽는 법 | NAVI 아틀라스 사전 |
| `ALL_MODES_DESIGN_SPEC_v1019.md` | 문서 · 26 KB | **4대 화면 모드 전수 규격**: NAVI `0x18`/`0x2C`/`0x23` 모든 요소 좌표·색·스타일·예산·간소화 사다리 / PARKED 연비·오일 게이지·2×2 그리드 / DRIVE 5단계 RPM·타코·기어 배지 / 6WB `0x18/0x19`+`0x1F/0x20` 벡터 + 전환·타이밍 | 전 모드 설계 청사진 |
| `all_arrows_sheet_v1019.png` | 미리보기 · 1804×3956 · 419 KB | **65 화살표 패밀리 전수 일람** — 실제 `sprites.bin`의 `main_<family>`(2×, 팔레트) + `minibig_<family>`(2×) + `mini_<family>`(3×), 번호·key·한글 라벨/시계각·maneuver code·main 크기·RLE 바이트 | NAVI 주 화살표 / 다음 턴 화살표 |
| `all_ui_masks_sheet_v1019.png` | 미리보기 · 1898×1088 · 81 KB | **UI 마스크 23종 전수** (`aux_fill_l/m/r`, `aux_frame`, `aux_marker`, `ico_bus/camera/pin/tunnel/warn`, `lane_arrow/box/div/ell/hp`, `pill19/20_l/m/r`, `speed_disc`, `speed_ring`) 실제 스프라이트 + 크기·앵커·셀 | NAVI 아이콘·배지·차선·속도링 |
| `v1019_final_spacing_3x.png` | 미리보기 · 1878×1492 · 73 KB | v1.0.19 최종 `0x2C`+`0x18` 4패널: ①이전 ②1차 ③최종 간격(18 px) ④최종+안전 배지(`199분 · 264km` 압축). 기준 패킷 225 m · ↰ 69 m · 제한 30 · 35% | NAVI `0x18`·`0x2C` 배치 기준선 |
| `v1018_roundabout_clock_12_preview.png` | 미리보기 · 2582×608 · 51 KB | 회전교차로 **12시계 × cw/ccw 24방향** 실제 렌더러(286×115) 한눈에 | NAVI 회전교차로 화살표 |
| `v1016_0x23_optionB_8px_4x.png` | 미리보기 · 2480×1000 · 157 KB | `0x23` 208×32 **최종 Option B**: 0/38/62/91/100% 5단계, 8 px 오렌지 바·양끝 봉·25/50/75% 점, 명령/바이트 수 | NAVI `0x23` 진행바 |
| `v4_9_final_parked_dpf_red_3x.png` | 미리보기 · 858×492 · 8 KB | **PARKED 최종 3존** (v1.0.19 수록본): `0x18` 연비 스트립 + `0x2C` 오일 게이지·2×2 그리드(DPF RED) | PARKED 전체 |
| `v1013_parked_overlap_compare_3x.png` | 미리보기 · 1816×1184 · 125 KB | PARKED 실차 상단 겹침 **BEFORE(v4.8) / AFTER(v4.9)** — 왜 `0x2C` 상단 12행을 비워야 하는지 시각 근거 | PARKED 상단 여백 제약 |
| `v4_6_drive_1850_green_4_blue_3x.png` | 미리보기 · 858×492 · 5.8 KB | **DRIVE** 1,850 rpm(에메랄드 단계) + 기어 `4`(파랑) | DRIVE `0x18`·`0x2C` |
| `v4_6_drive_2350_amber_P_green_3x.png` | 미리보기 · 5.9 KB | DRIVE 2,350 rpm(앰버 단계) + 기어 `P`(초록) | DRIVE 5단계·고정 기어색 |
| `v4_6_drive_2800_red_R_red_3x.png` | 미리보기 · 6.2 KB | DRIVE 2,800 rpm(크림슨 단계) + 기어 `R`(빨강), 타코 바 그라디언트 | DRIVE |
| `v4_7_6wb_dual_preview_8_188_3x.png` | 미리보기 · 915×648 · 5.9 KB | **6WB 듀얼 존 최종**: `0x18/0x19`(패널+///M+기어 `8`) + `0x1F/0x20` 벡터 속도 `188` km/h | 6WB 전체 |

**포함하지 않은 것(의도적):** 바이너리 아틀라스(`atlas/sprites.bin`, `glyphs.bin`), PARKED/DRIVE/6WB용 선베이크 아틀라스(`m_hud_atlas.py`, `m_v46_gauge.py`, `m_6wb_vector.py`), 설치기 ZIP/APK, 실차 사진·진단 로그. 필요한 픽셀 정보는 위 PNG·매니페스트·코드 상수가 전부 담고 있습니다.

---

## 1. 무엇을 어디서 보고 설계하나 (요소별 진입점)

### A. NAVI 주 화살표 — 3D 65 패밀리 (`0x2C`, 슬롯 x 5–85)
- **데이터**: `atlas_manifest.json` → `families[]` (key, label, names, codes, main/main_lite/main_flat/main_solo/mini, bbox, bbox_solo, size, rle_bytes…), `ATLAS_SPEC_v1019.md` §4.
- **시각**: `all_arrows_sheet_v1019.png`(전수), `v1018_roundabout_clock_12_preview.png`(24방향).
- **코드**: `render_packet_3zone.py` — `PAL_MAIN` L109(4색: RIM `#B8FCFF`/CORE `#00C4E8`/RIB `#5CF2FF`/DARK `#007594`), `blit_pal` L299, 화살표 선택 `build_2c` L869–905(`main` → `__lite` → `__flat` → `__solo`).
- **제약**: `main_*`은 4색 팔레트 인덱스(`'1'..'4'`)만, 나머지 투명. 팔레트 색을 바꾸면 `PAL_MAIN`·아틀라스 `pal` 둘 다 일치해야 함. 크기 54×85~88×92(슬롯 x 5–85, y 13–98 안). RLE 바이트가 예산에 직접 영향 — 새 디자인은 `rle_bytes`(main/lite/flat/solo)를 함께 제시.
- **확인 포인트**: ① 65패밀리 중 기본 41 + 시계각 24의 일관성 ② 4단계 변형(main/lite/flat/solo)의 외곽·선 두께 규칙 ③ 회전교차로 cw/ccw·12시계 방향 정확성 ④ 팔레트 4색 대비(윈드실드 주간 가독) ⑤ solo(최소 예산) 형태.

### B. NAVI 다음 턴 화살표 (`minibig_<family>` / `mini_<family>`)
- **데이터**: manifest `mini_*`, `minibig_*` (1비트 마스크, 박스 28×32, threshold 105), `ATLAS_SPEC` §2·§4.
- **시각**: `all_arrows_sheet_v1019.png` 각 셀 오른쪽 `minibig`/`mini` 열.
- **코드**: `render_packet_3zone.py` L90–98(`NEXT_MINI_PREFIX`, `NEXT_DIST_STYLES`, `NEXT_TOP_MIN/BOTTOM_MAX/RAISE/DROP`), 다음 행 조립 `build_2c` L920–1010, 거리 블록 `_next_dist_block` L1136.
- **제약**: 1비트 마스크 → CYAN `#22E5FF`, 21×32~28×23, 가운데 열 114 px 안에서 거리(`c30` 55 px 기준)와 나란히. 세로: 잉크 하단 ≤ 92(차선 행 보호).
- **확인 포인트**: ① 21~28 px 폭에서 직진/유턴/분기 어느 것이 읽히는가 ② `mini`(레거시 10×16)와의 픽셀 호환 ③ 69m 같은 3글자 거리와의 비율 ④ 다음 턴이 없을 때/거리만 있을 때 배치.

### C. NAVI `0x18` 상단 바 — 286×42 (예산 ≤ 6,144 B)
- **코드**: `render_packet_3zone.py` `build_18` L676–776, `pill_layout` L634, `draw_pill` L643, `split_street_text` L496, `fmt_remain_min` L522, `fmt_dist` L459, `fmt_km` L477, `WARN_LABEL` L119.
- **시각**: `v1019_final_spacing_3x.png` 상단 행(패널 1~4), `all_ui_masks_sheet_v1019.png`의 `ico_pin`, `ico_warn`, `ico_bus`, `pill19_*`/`pill20_*`.
- **요소**: ① `ico_pin` ② **kr20 목적지 요약** `3시간 19분 · 264km`(배지 동시 시 `199분 · 264km` 자동 압축) ③ 도로명 폴백 `kr14`(끝 `…`) ④ 우측 정렬 안전 배지(amber 9-슬라이스 필 h=20, `ico_warn`/`ico_bus`+`kr14`, x0=278−w, y=11) ⑤ (없을 때) `STALE` 아님·빈 영역.
- **확인 포인트**: ① kr20 20 px의 42 px 바 안 세로 균형(ink y 12..30) ② 배지+요약 동시 표시 폭 경계(region_right = x0−10) ③ `3시간 19분 · 264km` 중점 `·` 간격 ④ 긴 도로명 `…` 처리 ⑤ amber 배지 대비.

### D. NAVI `0x2C` 텍스트 스택 — 주 거리 · 비보호 · 다음 턴 · 카메라/터널 배지
- **코드**: `build_2c` L869–1117, `LADDER` L853–868, `_place_side_badge` L1166, `cam_label` L617, `CX_MID/COL_L/COL_R` L112–114.
- **시각**: `v1019_final_spacing_3x.png` (특히 패널 3·4의 dist [112,14,199,40] · next arrow [110,58,138,81] · next dist [144,60,199,81] · 간격 18 px).
- **요소**: 주 거리 `c38` WHITE + 단위 `c20` CYAN / 비보호 amber 필 h=19 / 다음 턴 행 / 우측 하단 카메라·터널 amber 필 h=19 (y=54→74 빈 자리 탐색).
- **확인 포인트**: ① 세로 예산(잉크 상단 ≥14, 다음 행 잉크 하단 ≤92, 차선 잉크 ~94+) ② 3자리 거리 `999m`·`1.2km` 폭 ③ 배지 문구 길이 폴백(아이콘 제거→거리만→패딩 4) ④ L0~L5에서 요소가 사라지는 순서 ⑤ 카메라 배지와 속도링(238,28) 사이 여백.

### E. NAVI 속도 제한 링 (`0x2C` 고정 위치)
- **코드**: `build_2c` L1035–1052 (`SPEED_CX=238`, `SPEED_CY=28`, `SPEED_R=22`), 스프라이트 `speed_disc`(34×34)·`speed_ring`(44×44, 셀 46×46).
- **시각**: `all_ui_masks_sheet_v1019.png`, `v1019_final_spacing_3x.png`의 `30` 링.
- **확인 포인트**: ① 흰 디스크 + 투명 펀치아웃 숫자(`c24` 2자리/`c17` 3자리) + RED 링 구조 ② 2자리·3자리(`100`) 숫자 맞춤 ③ 주 거리와의 좌우 간격.

### F. NAVI 차선 행 (`0x2C` 하단, 중심 y=101.5, 우측 정렬 x=276)
- **코드**: `_lane_items` L778, `_lane_measure` L826, 배치 L1060–1115.
- **시각**: `v1019_final_spacing_3x.png` 하단(표시 없음 상태) · `all_ui_masks_sheet_v1019.png` `lane_*` 5종.
- **요소**: `lane_arrow` 9×14 LANE `#C9D8E8`, `lane_box` 17×17 CYAN `#22E5FF`(권장 차선), `lane_div` 2×15 DIV `#7E8FA6`, `lane_ell` 11×4, `lane_hp` 14×8, 2~8차선, 슬롯 폭/간격(level0 gap 15, boxgap 5).
- **확인 포인트**: ① 최대 8차선 + 구분선 + 말줄임 + 하이패스가 276−98=178 px에 드는지 ② 권장 차선 강조가 CYAN 박스로 충분한지 ③ 2색(LANE/CYAN) 역할 구분.

### G. NAVI `0x23` 하단 진행바 — 208×32, 21D 벡터 오렌지 단색
- **코드**: `aux_gauge_21d.py` 전체 (`BAR_X0/X1 10/190`, `BAR_Y0/Y1 12/20`, `MARK_*`, `DOT_*`, `fill_x`, `gauge_rects`, `build_aux_commands`).
- **시각**: `v1016_0x23_optionB_8px_4x.png` (최종 Option B), `v1019_final_spacing_3x.png` 하단 바.
- **제약**: 색은 `21B` 인덱스 **`0x02` BMW 오렌지 단색만**(흰색 `0x04` 0개), 8 px 바, 오른쪽 고정(x1=190) 왼쪽이 줄어듦, 사각형만(정점 4개), 최대 6 사각형=150 B, `100%`에서 메인 바 없음.
- **확인 포인트**: ① 양끝 봉 2 px·25/50/75 점 2×3 px의 가독 ② 8 px 두께(208×32 레이어)의 존재감 ③ 진행률 0/38/62/91/100% 형태 ④ 다른 요소 없이도 "남은 주행"이 읽히는가.

### H. PARKED 화면 — `0x18` 연비 + `0x2C` 오일 게이지·2×2 그리드
- **코드**: `parked_drive_renderer_v492.py` — 색표 L122–212, `ITEM_DEFS`/`GAUGE_DEFS`/`gauge_zone_color` L358–553, `render_parked_18` L1173, `_draw_gauge_numeral` L1207, `_draw_oil_gauge` L1230, `_draw_grid_cell` L1280, `render_parked_2c` L1367, 좌표 상수 L1047–1106.
- **시각**: `v4_9_final_parked_dpf_red_3x.png`(최종), `v1013_parked_overlap_compare_3x.png`(상단 겹침 제약).
- **요소**: ① 0x18: `ico_avg`+`연비` `kr15`·`16.0` `p34`(흰 코어+에메랄드 헤일로)·`km/L`·`///M` `m_logo_t`·16칸 사선 바 `p18_c0..15`·`STALE` ② 0x2C 좌: 300° 오일 아크(12 열 파셋, 빈 트랙 `#2C3440`, 10 °C 눈금 11개·90 °C 에메랄드·흰 바늘·40/140 라벨·`ico_oil`·`오일`·`gnN` 숫자·`°C`, 전부 팁 파셋 색 동기) ③ 0x2C 우: 2×2 크로스헤어(연료 `#00CFFF`/수온 `#2B8CFF`/배터리 `#FFD426`/DPF `#FF3B30`) — 아이콘+라벨·`g28` 숫자·단위·6칸 사선 바·목표 눈금 ▼.
- **확인 포인트**: ① `PARKED_SAFE_TOP=12`(상단 12행 비움) ② 게이지 r 41.5..50·중심 (59,62) ③ 색존 경계값(수온 88/105/110, 오일 90/111/120, 배터리 30/60, 연료 10/20, soot 20/38) ④ DPF 레드 강조와 30 g 주의 눈금 ⑤ `opacity 0` 투명 배경 위 가독 ⑥ 각 셀 y0+15 숫자/우끝 x0+74 단위/바 y0+39/눈금 y0+35 정렬.

### I. DRIVE 화면 — `0x18` B47 5단계 RPM + `0x2C` 대형 타코
- **코드**: `parked_drive_renderer_v492.py` — 색표 L144–208, `drive_zone_color` L939, `B47_RPM_STAGES` L1442, `gear_fixed_color` L1465, `drive_lit_segments` L1481, `render_drive_18` L1541, `render_drive_2c` L1586, 좌표 L1412–1439.
- **시각**: `v4_6_drive_1850_green_4_blue_3x.png`, `v4_6_drive_2350_amber_P_green_3x.png`, `v4_6_drive_2800_red_R_red_3x.png`.
- **요소**: ① 0x18: `d35` RPM 숫자(중심 x112, 코어 45% 흰 혼합·헤일로 accent)·5단계 색(1100/1600/2000/2600 임계)·`d10` `RPM`·밑줄 2획(y35–36, x±22..±58)·`frame_gear`(226,5)+`d26` 기어 글리프(고정색 P/N 초록·R 빨강·1..8 파랑)·`[DEMO]` 배지 ② 0x2C: `m_logo_pk`(5,7)·`d27` 눈금 1..6(점등 #F4F7FF/미점등 #8D96A6)·500 rpm 틱 12개(굵기 3/2)·20 세그먼트 폭 8(점등 y58–107 높이 50, 미점등 y100–107 높이 8)·그라디언트(ZONE_* 3000/4000/5000)·상단 레일 2 px(점등 y56–57, 미점등 y98–99)·45° 하강 대각(y56→98).
- **확인 포인트**: ① 0x18 5단계 색 경계의 시각 구분(1100/1600/2000/2600) ② 기어 고정색과 RPM 색 분리 ③ 20칸 × 8 px 바의 밀도·빈칸 대비 ④ 레일·대각의 연속성 ⑤ 빈 값 `--` 상태.

### J. 6WB 계기판 — 듀얼 존 (`0x18/0x19` 비트맵 + `0x1F/0x20` 21D 벡터)
- **코드**: `parked_drive_renderer_v492.py` — `CLUSTER_*` 색/상수 L105–119·L263–271, `render_cluster`(레거시) L1673, `render_cluster_18_dual_gear` L1761, `cluster_vector_speed` L1804. 벡터 기하는 `ALL_MODES_DESIGN_SPEC_v1019.md` §4.2 (원본 `m_6wb_vector.py`: `SPEED_PX=124`, `KMH_PX=38`, `KMH_GAP=10`, `ACCENT_W=26/H=3/PAD=8`, 색 인덱스 0x04/0x0B/0x05/0x02/0x0A, 평면 221×158, x2..218 y2..155, 정점 ≤100).
- **시각**: `v4_7_6wb_dual_preview_8_188_3x.png`.
- **요소**: ① `0x18/0x19` 305×44: 다크 글래스 패널 `#070A10`(2,2)+1 px 엣지 `#243040`, `///M` 벡터 로고(잉크 높이 22, 세로 중앙), `frame_gear_cl` 60×36(y=4) 기어 태그(로고 잉크와 26 px 간격, 그룹 x 중앙), `d26` 기어 글리프 고정색 ② `0x1F/0x20` 221×158: 124 px 속도 숫자(흰색) + 38 px `km/h`(회색) + 좌우 26×3 빨간 강조선 + 카운터 홀 검정, 3자리 자동 축소, 더블버퍼(220→21B/21D→20E→220).
- **확인 포인트**: ① 305×44 스트립에서 로고+기어 태그 수평 중앙 정렬 ② 124 px 숫자+38 px km/h 블록의 세로 중앙·하단 빨간선 위치 ③ 3자리 속도(≥100) 축소 규칙 ④ 비트맵 RLE ≤5,120 B ⑤ 레거시 단일 비트맵과의 구별.

### K. 공용 요소 (여러 모드 재사용)
- `///M` 로고: `m_logo_t`(PARKED 0x18, 40×15) · `m_logo_pk`(DRIVE 0x2C, 5,7) · 6WB 벡터 로고(h=22) — 같은 공식 비례(#0099E5/#1D3F9E/#E22718 + 흰 M, 23° 사선).
- 기어 태그: `frame_gear`(HUD DRIVE 0x18) · `frame_gear_cl`(6WB) — 사선 챔퍼 프레임 + `d26`/`lg` 글리프.
- amber 배지 필: 내비 `pill19/20_*` 9-슬라이스(`all_ui_masks_sheet_v1019.png`) vs PARKED/DRIVE 자체 아틀라스(`frame_demo` 등) — **두 아틀라스는 별개**임을 유의.

---

## 2. 제미나이에게 보내는 방법 (권장 순서 · 복붙 1줄)

- `review/03_GEMINI_REVIEW_GUIDE.md` §6 규칙대로 **한 번에 요소 1개 + 확인 포인트 3~5개**. 원본 코드가 57~71 KB라 통째로 붙이지 말고 **파일 경로 + 줄 범위**를 지정하세요(공개 저장소 raw URL로 직접 읽을 수 있음).
- 추천 순서: **A 주 화살표 → B 다음 턴 화살표 → C `0x18` → D `0x2C` 텍스트/배지 → E 속도링 → F 차선 → G `0x23` → H PARKED → I DRIVE → J 6WB**.
- 줄번호 인용: `render_packet_3zone.py`·`aux_gauge_21d.py`는 파일 줄번호 그대로. `parked_drive_renderer_v492.py`는 파일 줄번호 + 각 블록 머리의 원본 `hud_mode_auto.py L…` 병기(가이드 형식 `파일명:줄번호`에 그대로 사용 가능).
- 답변 형식은 `review/03_GEMINI_REVIEW_GUIDE.md` §5 템플릿(치명/높음/중간/낮음 + 파일:줄 + 최소 diff + `## 디자인 제안` + 결론 한 줄).

**복붙 1줄 (전체 패킷 첫 요청):**
```text
F10 HUD v1.0.19 디자인 전수 리뷰: 공개 저장소 greatgaga-creator/f10-hud-studio 의 review/design/ 폴더를 읽어줘 — README_DESIGN_INDEX.md(인덱스), ALL_MODES_DESIGN_SPEC_v1019.md(4모드 전수 규격: NAVI 0x18/0x2C/0x23 · PARKED · DRIVE · 6WB), ATLAS_SPEC_v1019.md + atlas_manifest.json(65 화살표 패밀리·413 스프라이트·9 스타일), render_packet_3zone.py + aux_gauge_21d.py(실제 렌더러), parked_drive_renderer_v492.py(PARKED/DRIVE/6WB 렌더러 발췌), all_arrows_sheet_v1019.png + all_ui_masks_sheet_v1019.png + v1019_final_spacing_3x.png + v1018_roundabout_clock_12_preview.png + v1016_0x23_optionB_8px_4x.png + v4_9_final_parked_dpf_red_3x.png + v1013_parked_overlap_compare_3x.png + v4_6_drive_*_3x.png(3장) + v4_7_6wb_dual_preview_8_188_3x.png. 먼저 ① NAVI 주 화살표(65패밀리)부터 디자인 검토를 시작하고, README_DESIGN_INDEX.md §1의 A~J 요소를 하나씩 같은 형식(치명/높음/중간/낮음 + 파일:줄 + 최소 diff + 디자인 제안 좌표·크기·폰트·색 + 결론 한 줄)으로 답해줘.
```

---

*비밀값·개인정보·로컬 절대경로 0건 스캔 완료. 원본 패키지: `F10_HUD_AllInOne_Installer_v1.0.19.zip` (2026-12-31).*
