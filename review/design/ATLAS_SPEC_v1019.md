# ATLAS_SPEC_v1019 — F10 HUD 3존 아틀라스 v1.0.19 명세 (atlas_manifest.json 요약)

> 원본: `F10_HUD_AllInOne_Installer_v1.0.19.zip` → `f10_hud_navi_live_v1_1/atlas_manifest.json` (원본 그대로 `review/design/atlas_manifest.json`에 동봉).
> 바이너리(`atlas/sprites.bin`, `atlas/glyphs.bin`)는 용량 때문에 생략 — 아래 표는 매니페스트와 실제 스프라이트에서 기계 추출한 **전수** 요약이다.
> 시각 일람: `all_arrows_sheet_v1019.png` (65 화살표 패밀리 전수), `all_ui_masks_sheet_v1019.png` (23 UI 마스크 전수).

## 1. 기본 정보

| 항목 | 값 |
|---|---|
| schema | `f10-hud-3d-atlas-v1` |
| version | `1.0.0` |
| built_utc | `2026-12-30T23:25:44Z` |
| source_style | owner-approved NaviHUD 3-zone v2 preview (2026-12-30, flat 4-colour cyan, binary alpha) |
| zones | `0x18` 286×42 · `0x2C` 286×115 · `aux` 200×32 |
| budgets (NBT_RLE32) | `0x18` ≤ 6,144 B · `0x2C` ≤ 10,240 B · `aux` 최대 색 2 (레거시 0xC05 비트맵만; 운영 0x23은 21D 벡터) |
| 파일 | `atlas/sprites.bin` 78,242 B (sha256 `9564140efc8d0e39c1e9419a06f27ff418334d534d2a1e0fe3ec8359d2e542a3`) · `atlas/glyphs.bin` 108,848 B (sha256 `0d6c1dfa9a5072d1e40ad3d185ccebde0be94b6a40c3e442376686324ee74802`) — **바이너리 생략** |

## 2. 스프라이트 구성 (총 413)

| 종류 | 개수 | 스프라이트 이름 | 크기/형식 |
|---|---|---|---|
| main 화살표 (`main_<family>`) | 65 | 4색 팔레트(`p`, RIM/CORE/RIB/DARK) | 54×85 ~ 88×92 |
| main lite (`main_<family>__lite`) | 65 | 4색 팔레트 | main과 동일 bbox |
| main flat (`main_<family>__flat`) | 65 | 4색 팔레트 | main과 동일 bbox |
| main solo (`main_<family>__solo`) | 65 | 4색 팔레트 | bbox_solo |
| mini 다음 턴 레거시 (`mini_<family>`) | 65 | 1비트 마스크(`m`), 렌더 시 색 틴트 | 10×16 (패밀리별 10×16~23×18) |
| minibig 다음 턴 v1.0.19 (`minibig_<family>`) | 65 | 1비트 마스크(`m`), CY `#22E5FF` | 21×32 ~ 28×23 (박스 28×32, threshold 105) |
| UI 마스크 (`ui`) | 23 | 1비트 마스크(`m`) | 아래 §5 표 |
| **합계** | **413** | 65×6 + 23 = 413 | |

- v1.0.19 추가분: `minibig_*` 65개 + `kr20` 글리프 스타일 1개(`v1019_additions`).
- 보존 검증(`v1019_additions.preserved`): 기존 348 스프라이트 sha256 `8bbc30c7d64fe11ddd6e99aea4466a506b14d506038b8135fb6d10ec3d331811`, 65 패밀리 sha256 `dc60dce3f84ab89862b42c71c60a179073ce12b203b3a9e0ff7c8783be7f145a`, 기존 8스타일 글리프 원시 접두 390,250 B **바이트 동일**.

## 3. 색상 팔레트

| 이름 | HEX | 용도 |
|---|---|---|
| RIM | `#B8FCFF` | main 화살표 외곽 림(팔레트 인덱스 1 / `'1'`) |
| CORE | `#00C4E8` | main 화살표 몸통(인덱스 2 / `'2'`) |
| RIB | `#5CF2FF` | main 화살표 리브 하이라이트(인덱스 3 / `'3'`) |
| DARK | `#007594` | main 화살표 그림자(인덱스 4 / `'4'`) |
| CY | `#22E5FF` | 주요 텍스트·거리·거리 숫자·next 화살표 |
| WHITE | `#FFFFFF` | 보조 흰색(레거시 0xC05 aux 첫째 색, 일부 라벨) |
| AMBER | `#FF8A00` | 안전/카메라/터널 배지, 경고 텍스트, 0x23 게이지(21B 색코드 0x02=BMW 오렌지) |
| RED | `#FF2B30` | 제한속도 링·위험 강조 |
| LANE | `#C9D8E8` | 차선 행(레인 화살표/박스) |
| DIV | `#7E8FA6` | 차선 구분선 |

## 4. 화살표 패밀리 65 전수 목록

- 기본 41 + 회전교차로 시계각 24(`roundabout_cw_clock_01..12`, `roundabout_ccw_clock_01..12`) = 65.
- `codes` 는 NaviHUD maneuver code → 이 패밀리 후보 매핑(`code_map`). 36/34/32/26/4/0/1/2/29/30/31 등 다중 후보 코드는 라벨로 최종 선택.
- 회전교차로 24방향은 `angle = 30°×h`(12=0°), `roundabout_bearing_map`에서 `cw`/`ccw`를 고른다(검증된 30° 배수 각도일 때만).

| # | key | 라벨 | codes | main 크기 | rle B (main/lite/flat/solo) | mini | minibig | 설명 |
|---|---|---|---|---|---|---|---|---|
| 1 | `straight` | 직진 | 0, 1, 2, 29, 30, 31, 36 | 54×85 | 2440/2016/1408/968 | 10×16 | 21×32 | OEM BMW 대칭 직진 (승인 Case B 고정본 그대로) |
| 2 | `left` | 좌회전 | 7, 15 | 80×69 | 2240/1896/1368/880 | 14×12 | 28×23 | 승인 Case A 우회전 거울상 |
| 3 | `right` | 우회전 | 8, 16 | 80×69 | 2168/1824/1328/880 | 14×12 | 28×23 | 승인 Case A 3D 우회전 그대로 |
| 4 | `slight_left` | 완만한 좌회전 | 5, 13 | 61×79 | 2032/1664/1072/848 | 13×16 | 25×32 | 24° 기울인 직진 화살 |
| 5 | `slight_right` | 완만한 우회전 | 6 | 61×79 | 2144/1776/1328/848 | 13×16 | 25×32 | 완만한 좌회전 거울상 |
| 6 | `sharp_left` | 급좌회전 | 9, 17 | 76×71 | 2040/1768/1280/856 | 14×13 | 28×25 | 120° 훅 |
| 7 | `sharp_right` | 급우회전 | 10, 18 | 76×71 | 2032/1760/1256/856 | 14×13 | 28×25 | 급좌회전 거울상 |
| 8 | `uturn` | 유턴 | 11, 19 | 61×71 | 2928/2504/1864/1208 | 14×16 | 28×32 | 한국식 유턴 (오른쪽 다리 상행 → 위 아치 → 왼쪽 하강 화살촉, v1.3 거울상) |
| 9 | `uturn_right` | 유턴 (우측) | 20 | 61×71 | 2944/2512/1864/1208 | 14×16 | 28×32 | 승인 Case C 유턴 그대로 (왼쪽 다리 상행) |
| 10 | `fork_left` | 좌측 분기 | 25 | 56×70 | 2304/2040/1496/976 | 13×16 | 26×32 | 직진 + 좌측 갈래 화살촉 |
| 11 | `fork_right` | 우측 분기 | 26, 4 | 56×70 | 2216/1960/1480/976 | 13×16 | 26×32 | 좌측 분기 거울상 |
| 12 | `exit_left` | 좌측 출구 | 21, 23 | 60×82 | 2448/2192/1696/1032 | 12×16 | 24×32 | 본선 직행 + 좌측 램프 화살촉 |
| 13 | `exit_right` | 우측 진출 | 22, 24 | 60×82 | 2352/2088/1576/1040 | 12×16 | 24×32 | 본선 직행 + 우측 램프 화살촉 |
| 14 | `y_fork` | 분기 | 36 | 58×75 | 2456/2336/1752/1144 | 13×16 | 25×32 | 대칭 Y 두 갈래 화살촉 |
| 15 | `fork_merge` | 분기 후 합류 | 36 | 50×88 | 2600/2600/1832/1232 | 9×16 | 18×32 | 다이아몬드 합류 루프 + 화살촉 |
| 16 | `curve` | 연속 커브 | 36 | 64×88 | 2656/2176/1504/1040 | 11×16 | 24×32 | S자 연속 커브 |
| 17 | `merge_left` | 합류 좌 | 27 | 70×88 | 2912/2640/1968/1296 | 12×16 | 26×32 | 왼쪽에서 합류 |
| 18 | `merge_right` | 합류 우 | 28 | 70×88 | 2928/2656/1880/1296 | 12×16 | 26×32 | 오른쪽에서 합류 |
| 19 | `keep_left` | 좌측 유지 | 3 | 47×87 | 2416/2152/1536/1056 | 8×16 | 17×32 | 살짝 좌측 + 막힌 우측 가지 |
| 20 | `keep_right` | 우측 유지 | 4 | 47×87 | 2368/2112/1576/1056 | 8×16 | 17×32 | 좌측 유지 거울상 |
| 21 | `under_side` | 지하차도 옆길 | 26 | 88×82 | 3752/3504/2656/1752 | 14×13 | 28×25 | 교량 밑 본선 + 우측 옆길 |
| 22 | `roundabout_ccw` | 회전교차로 | 34, 35, 45, 46 | 58×78 | 2800/2352/1648/1200 | 12×16 | 24×32 | 반시계 링 + 좌하단 화살촉 (기본) |
| 23 | `roundabout_ccw_right` | 회전교차로 우회전 | 34 | 72×78 | 2760/2272/1576/1128 | 14×15 | 28×30 | 3시 출구 (NaverRoundaboutExit 검증 3 o'clock) |
| 24 | `roundabout_ccw_straight` | 회전교차로 직진 | 34 | 58×91 | 2880/2352/1600/1176 | 10×16 | 21×32 | 12시 출구 |
| 25 | `roundabout_ccw_left` | 회전교차로 좌회전 | 34 | 73×78 | 2792/2312/1648/1128 | 14×15 | 28×29 | 9시 출구 |
| 26 | `roundabout_ccw_back` | 회전교차로 (반시계) 유턴 | 34 | 60×78 | 3272/2784/1960/1368 | 13×16 | 25×32 | 6시 출구 (U턴) |
| 27 | `roundabout_cw` | 회전교차로 (시계방향) | 32, 33, 43, 44 | 58×78 | 2888/2440/1704/1192 | 12×16 | 24×32 | 시계방향 링 (mirror) |
| 28 | `roundabout_cw_left` | 회전교차로 (시계) 좌회전 | 32, 33, 43, 44 | 72×78 | 2856/2368/1680/1128 | 14×15 | 28×30 | 시계방향 9시 출구 |
| 29 | `roundabout_cw_straight` | 회전교차로 (시계) 직진 | 32, 33, 43, 44 | 58×91 | 2912/2384/1640/1176 | 10×16 | 21×32 | 시계방향 12시 출구 |
| 30 | `roundabout_cw_right` | 회전교차로 (시계) 우회전 | 32, 33, 43, 44 | 73×78 | 2808/2320/1584/1128 | 14×15 | 28×29 | 시계방향 3시 출구 |
| 31 | `roundabout_cw_back` | 회전교차로 (시계) 유턴 | 32, 33, 43, 44 | 60×78 | 3288/2800/1984/1360 | 13×16 | 25×32 | 시계방향 6시 출구 |
| 32 | `tunnel` | 지하차도·터널 직진 | 36 | 70×78 | 3888/3568/2504/1776 | 14×15 | 28×30 | 터널 문(아치) + 직진 화살 |
| 33 | `tunnel_entry` | 터널 진입 | 36 | 74×76 | 5968/5736/4048/2896 | 14×14 | 28×28 | 이중 아치 터널 입구 (geom_tunnel) |
| 34 | `underpass` | 지하차도 직진 | 36 | 90×78 | 3648/3280/2400/1592 | 14×12 | 28×24 | 교량 상판 사이 + 교각, 직진 화살 |
| 35 | `overpass` | 고가도로 진입 | 36 | 88×84 | 3176/2664/1936/1280 | 14×13 | 28×26 | 램프 + 직진 화살 + 상단 상판 |
| 36 | `tollgate` | 톨게이트 | 36 | 88×92 | 3184/2904/2064/1416 | 14×14 | 28×29 | 차단기 + TG 태그 |
| 37 | `tollgate_auto` | 톨게이트 (하이패스) | 36 | 88×92 | 3488/3208/2280/1616 | 14×14 | 28×29 | 차단기 + AUTO 태그 |
| 38 | `highway_straight` | 고속도로 직진 | 36 | 86×74 | 4648/4368/3200/2112 | 14×12 | 28×23 | 차로 레일 + 직진 화살 |
| 39 | `highway_in` | 고속도로 진입 | 14 | 78×88 | 3480/3240/2400/1672 | 14×15 | 28×31 | 램프 합류 + IN 태그 (AA 14) |
| 40 | `rest_area` | 휴게소 | — | 75×84 | 4888/4888/3632/2544 | 12×16 | 28×31 | 포크·나이프 + 우측 출구 화살 (비화살 복합) |
| 41 | `destination` | 목적지 도착 | 39, 40, 41, 42 | 64×88 | 2408/1704/1216/872 | 12×16 | 24×32 | 체커 깃발 |
| 42 | `roundabout_ccw_clock_01` | 반시계 1시 (30°, ccw) | — | 52×87 | 2864/2528/1824/1232 | 10×16 | 19×32 | explicit clockwise bearing, no ordinal fallback |
| 43 | `roundabout_ccw_clock_02` | 반시계 2시 (60°, ccw) | — | 68×71 | 2712/2352/1688/1152 | 14×14 | 28×28 | explicit clockwise bearing, no ordinal fallback |
| 44 | `roundabout_ccw_clock_03` | 반시계 3시 (90°, ccw) | — | 74×67 | 2560/2192/1528/1080 | 14×12 | 28×24 | explicit clockwise bearing, no ordinal fallback |
| 45 | `roundabout_ccw_clock_04` | 반시계 4시 (120°, ccw) | — | 68×67 | 2688/2336/1608/1128 | 14×13 | 28×27 | explicit clockwise bearing, no ordinal fallback |
| 46 | `roundabout_ccw_clock_05` | 반시계 5시 (150°, ccw) | — | 52×70 | 2840/2496/1752/1216 | 12×16 | 24×32 | explicit clockwise bearing, no ordinal fallback |
| 47 | `roundabout_ccw_clock_06` | 반시계 6시 (180°, ccw) | — | 52×79 | 2720/2408/1712/1192 | 11×16 | 21×32 | explicit clockwise bearing, no ordinal fallback |
| 48 | `roundabout_ccw_clock_07` | 반시계 7시 (210°, ccw) | — | 54×72 | 2704/2408/1696/1216 | 12×16 | 24×32 | explicit clockwise bearing, no ordinal fallback |
| 49 | `roundabout_ccw_clock_08` | 반시계 8시 (240°, ccw) | — | 70×69 | 2640/2312/1632/1136 | 14×13 | 28×27 | explicit clockwise bearing, no ordinal fallback |
| 50 | `roundabout_ccw_clock_09` | 반시계 9시 (270°, ccw) | — | 77×69 | 2552/2200/1560/1056 | 14×12 | 28×24 | explicit clockwise bearing, no ordinal fallback |
| 51 | `roundabout_ccw_clock_10` | 반시계 10시 (300°, ccw) | — | 70×71 | 2632/2304/1608/1120 | 14×14 | 28×28 | explicit clockwise bearing, no ordinal fallback |
| 52 | `roundabout_ccw_clock_11` | 반시계 11시 (330°, ccw) | — | 54×87 | 2752/2408/1664/1184 | 10×16 | 20×32 | explicit clockwise bearing, no ordinal fallback |
| 53 | `roundabout_ccw_clock_12` | 반시계 12시 (0°, ccw) | — | 50×94 | 2880/2520/1752/1256 | 9×16 | 17×32 | explicit clockwise bearing, no ordinal fallback |
| 54 | `roundabout_cw_clock_01` | 시계 1시 (30°, cw) | — | 54×87 | 2808/2464/1752/1184 | 10×16 | 20×32 | explicit clockwise bearing, no ordinal fallback |
| 55 | `roundabout_cw_clock_02` | 시계 2시 (60°, cw) | — | 70×71 | 2672/2344/1656/1120 | 14×14 | 28×28 | explicit clockwise bearing, no ordinal fallback |
| 56 | `roundabout_cw_clock_03` | 시계 3시 (90°, cw) | — | 77×69 | 2560/2208/1496/1056 | 14×12 | 28×24 | explicit clockwise bearing, no ordinal fallback |
| 57 | `roundabout_cw_clock_04` | 시계 4시 (120°, cw) | — | 70×69 | 2720/2392/1632/1136 | 14×13 | 28×27 | explicit clockwise bearing, no ordinal fallback |
| 58 | `roundabout_cw_clock_05` | 시계 5시 (150°, cw) | — | 54×72 | 2824/2520/1712/1216 | 12×16 | 24×32 | explicit clockwise bearing, no ordinal fallback |
| 59 | `roundabout_cw_clock_06` | 시계 6시 (180°, cw) | — | 52×79 | 2712/2408/1688/1192 | 11×16 | 21×32 | explicit clockwise bearing, no ordinal fallback |
| 60 | `roundabout_cw_clock_07` | 시계 7시 (210°, cw) | — | 52×70 | 2840/2496/1752/1216 | 12×16 | 24×32 | explicit clockwise bearing, no ordinal fallback |
| 61 | `roundabout_cw_clock_08` | 시계 8시 (240°, cw) | — | 68×67 | 2704/2344/1624/1128 | 14×13 | 28×27 | explicit clockwise bearing, no ordinal fallback |
| 62 | `roundabout_cw_clock_09` | 시계 9시 (270°, cw) | — | 74×67 | 2616/2256/1576/1080 | 14×12 | 28×24 | explicit clockwise bearing, no ordinal fallback |
| 63 | `roundabout_cw_clock_10` | 시계 10시 (300°, cw) | — | 68×71 | 2776/2424/1672/1152 | 14×14 | 28×28 | explicit clockwise bearing, no ordinal fallback |
| 64 | `roundabout_cw_clock_11` | 시계 11시 (330°, cw) | — | 52×87 | 2912/2576/1768/1232 | 10×16 | 19×32 | explicit clockwise bearing, no ordinal fallback |
| 65 | `roundabout_cw_clock_12` | 시계 12시 (0°, cw) | — | 50×94 | 2936/2568/1768/1256 | 9×16 | 17×32 | explicit clockwise bearing, no ordinal fallback |

## 5. UI 마스크 23 (`manifest.ui` + `sprites.bin`)

| name | 크기 (px) | anchor (ax,ay) | cell | 용도 |
|---|---|---|---|---|
| `aux_fill_l` | 4×12 | (0, 0) | — | 레거시 0xC05 aux 게이지 좌측 채움 조각 |
| `aux_fill_m` | 1×12 | (0, 0) | — | 레거시 0xC05 aux 게이지 중앙 채움(반복) |
| `aux_fill_r` | 4×12 | (0, 0) | — | 레거시 0xC05 aux 게이지 우측 채움 조각 |
| `aux_frame` | 198×28 | (0, 0) | — | 레거시 0xC05 aux 게이지 프레임/눈금 |
| `aux_marker` | 3×28 | (0, 0) | — | 레거시 0xC05 aux 게이지 현재 위치 마커 |
| `ico_bus` | 11×11 | (0, 0) | — | 버스 아이콘 |
| `ico_camera` | 11×9 | (0, 0) | — | 카메라 단속 아이콘 |
| `ico_pin` | 10×15 | (0, 0) | — | 0x18 목적지 핀 |
| `ico_tunnel` | 10×9 | (0, 0) | — | 터널 아이콘 |
| `ico_warn` | 10×8 | (0, 0) | — | 안전 배지 경고 삼각 |
| `lane_arrow` | 9×14 | (0, 0) | — | 차선 행 직진 화살표 |
| `lane_box` | 17×17 | (0, 0) | — | 차선 박스(권장 차선 강조) |
| `lane_div` | 2×15 | (0, 0) | — | 차선 구분선 |
| `lane_ell` | 11×4 | (0, 0) | — | 차선 행 좌회전 표시(L) |
| `lane_hp` | 14×8 | (0, 0) | — | 차선 행 하이패스(HP) |
| `pill19_l` | 7×19 | (0, 0) | — | 배지 19px 좌측 캡 |
| `pill19_m` | 1×19 | (0, 0) | — | 배지 19px 중앙(반복) |
| `pill19_r` | 7×19 | (0, 0) | — | 배지 19px 우측 캡 |
| `pill20_l` | 7×20 | (0, 0) | — | 배지 20px 좌측 캡 |
| `pill20_m` | 1×20 | (0, 0) | — | 배지 20px 중앙(반복) |
| `pill20_r` | 7×20 | (0, 0) | — | 배지 20px 우측 캡 |
| `speed_disc` | 34×34 | (-17, -17) | 46×46 | 속도 링 내부 디스크 |
| `speed_ring` | 44×44 | (-22, -22) | 46×46 | 속도 링(46×46 셀, 중심 23,23, 반경 22) |

## 6. 글리프 스타일 9 (`glyphs.bin`, FHGL)

| style | 폰트 | px | 글리프 수 | 용도 |
|---|---|---|---|---|
| `kr14` | Pretendard-Bold | 14 | 11,275 | 0x18/0x2C 한글 라벨·안전/카메라/터널 배지(주황 배지 포함), 완전 한글+숫자+라틴 |
| `kr12` | Pretendard-Bold | 12 | 185 | 구버전 소형 한글(레거시 배지) |
| `n13` | Pretendard-Bold | 13 | 95 | 소형 숫자(거리 폴백 최하단) |
| `c38` | ChakraPetch-BoldItalic | 38 | 12 | 주 거리 최대 스타일(Chakra) |
| `c30` | ChakraPetch-BoldItalic | 30 | 12 | 주 거리/다음 거리 큰 숫자 |
| `c20` | ChakraPetch-BoldItalic | 20 | 2 | 다음 턴 거리 보조 |
| `c24` | ChakraPetch-BoldItalic | 24 | 12 | 거리 폴백 2단계 |
| `c17` | ChakraPetch-BoldItalic | 17 | 12 | 거리 폴백 3단계 |
| `kr20` | Pretendard-Bold | 20 | 100 | v1.0.19 신규 — 0x18 상단 바 목적지/남은시간·거리 (`3시간 19분 · 264km`) |

## 7. maneuver code → family (`code_map`)

| code | 후보 family |
|---|---|
| 0 | `straight` |
| 1 | `straight` |
| 2 | `straight` |
| 3 | `keep_left` |
| 4 | `fork_right`, `keep_right` |
| 5 | `slight_left` |
| 6 | `slight_right` |
| 7 | `left` |
| 8 | `right` |
| 9 | `sharp_left` |
| 10 | `sharp_right` |
| 11 | `uturn` |
| 13 | `slight_left` |
| 14 | `highway_in` |
| 15 | `left` |
| 16 | `right` |
| 17 | `sharp_left` |
| 18 | `sharp_right` |
| 19 | `uturn` |
| 20 | `uturn_right` |
| 21 | `exit_left` |
| 22 | `exit_right` |
| 23 | `exit_left` |
| 24 | `exit_right` |
| 25 | `fork_left` |
| 26 | `fork_right`, `under_side` |
| 27 | `merge_left` |
| 28 | `merge_right` |
| 29 | `straight` |
| 30 | `straight` |
| 31 | `straight` |
| 32 | `roundabout_cw`, `roundabout_cw_left`, `roundabout_cw_straight`, `roundabout_cw_right`, `roundabout_cw_back` |
| 33 | `roundabout_cw`, `roundabout_cw_left`, `roundabout_cw_straight`, `roundabout_cw_right`, `roundabout_cw_back` |
| 34 | `roundabout_ccw`, `roundabout_ccw_right`, `roundabout_ccw_straight`, `roundabout_ccw_left`, `roundabout_ccw_back` |
| 35 | `roundabout_ccw` |
| 36 | `straight`, `y_fork`, `fork_merge`, `curve`, `tunnel`, `tunnel_entry`, `underpass`, `overpass`, `tollgate`, `tollgate_auto`, `highway_straight` |
| 39 | `destination` |
| 40 | `destination` |
| 41 | `destination` |
| 42 | `destination` |
| 43 | `roundabout_cw`, `roundabout_cw_left`, `roundabout_cw_straight`, `roundabout_cw_right`, `roundabout_cw_back` |
| 44 | `roundabout_cw`, `roundabout_cw_left`, `roundabout_cw_straight`, `roundabout_cw_right`, `roundabout_cw_back` |
| 45 | `roundabout_ccw` |
| 46 | `roundabout_ccw` |

## 8. 라벨 → family (`label_map`)

| 라벨 | family |
|---|---|
| 직진 | `straight` |
| 좌회전 | `left` |
| 우회전 | `right` |
| 완만한 좌회전 | `slight_left` |
| 완만한 우회전 | `slight_right` |
| 급좌회전 | `sharp_left` |
| 급우회전 | `sharp_right` |
| 유턴 | `uturn` |
| 유턴 우 | `uturn_right` |
| 좌측 분기 | `fork_left` |
| 분기 좌 | `fork_left` |
| 우측 분기 | `fork_right` |
| 분기 우 | `fork_right` |
| 출구 좌 | `exit_left` |
| 출구 램프 좌 | `exit_left` |
| 우측 진출 | `exit_right` |
| 출구 우 | `exit_right` |
| 출구 램프 우 | `exit_right` |
| 분기 | `y_fork` |
| 분기 후 합류 | `fork_merge` |
| 연속 커브 | `curve` |
| 합류 좌 | `merge_left` |
| 합류 우 | `merge_right` |
| 좌측 유지 | `keep_left` |
| 우측 유지 | `keep_right` |
| 지하차도 옆길 | `under_side` |
| 회전교차로 | `roundabout_cw` |
| 회전교차로 우회전 | `roundabout_cw_right` |
| 회전교차로 직진 | `roundabout_cw_straight` |
| 회전교차로 좌회전 | `roundabout_cw_left` |
| 회전교차로 유턴 | `roundabout_cw_back` |
| 지하차도·터널 직진 | `tunnel` |
| 터널 | `tunnel` |
| 터널 진입 | `tunnel_entry` |
| 지하차도 직진 | `underpass` |
| 고가도로 진입 | `overpass` |
| 톨게이트 | `tollgate` |
| 하이패스 | `tollgate_auto` |
| 톨게이트 AUTO | `tollgate_auto` |
| 고속도로 직진 | `highway_straight` |
| 고속도로 진입 | `highway_in` |
| 휴게소 | `rest_area` |
| 목적지 도착 | `destination` |
| 도착 | `destination` |

## 9. 회전교차로 방위 매핑 (`roundabout_bearing_map`)

| angle (°) | 시계(cw) | 반시계(ccw) |
|---|---|---|
| 30 | `roundabout_cw_clock_01` | `roundabout_ccw_clock_01` |
| 60 | `roundabout_cw_clock_02` | `roundabout_ccw_clock_02` |
| 90 | `roundabout_cw_clock_03` | `roundabout_ccw_clock_03` |
| 120 | `roundabout_cw_clock_04` | `roundabout_ccw_clock_04` |
| 150 | `roundabout_cw_clock_05` | `roundabout_ccw_clock_05` |
| 180 | `roundabout_cw_clock_06` | `roundabout_ccw_clock_06` |
| 210 | `roundabout_cw_clock_07` | `roundabout_ccw_clock_07` |
| 240 | `roundabout_cw_clock_08` | `roundabout_ccw_clock_08` |
| 270 | `roundabout_cw_clock_09` | `roundabout_ccw_clock_09` |
| 300 | `roundabout_cw_clock_10` | `roundabout_ccw_clock_10` |
| 330 | `roundabout_cw_clock_11` | `roundabout_ccw_clock_11` |
| 0 | `roundabout_cw_clock_12` | `roundabout_ccw_clock_12` |

- `roundabout_exit_map` 는 비어 있음: 출구 서수(exitno)는 더 이상 방향으로 변환하지 않고, 검증된 시계각(`roundabout_angle`/`next_roundabout_angle`)만 사용한다.

## 10. v1.0.19 추가분 (`v1019_additions`)

| 항목 | 값 |
|---|---|
| minibig_sprites | 65 (`minibig_<family>`, 1비트 마스크) |
| minibig_box | 28×32 px |
| minibig_thr | 105 |
| kr20_style | Pretendard-Bold 20 px, 100 글리프 |
| preserved.sprites_348_sha256 | `8bbc30c7d64fe11ddd6e99aea4466a506b14d506038b8135fb6d10ec3d331811` |
| preserved.families_65_sha256 | `dc60dce3f84ab89862b42c71c60a179073ce12b203b3a9e0ff7c8783be7f145a` |
| preserved.glyphs_8_styles_raw_prefix_bytes | 390,250 |

## 11. 렌더러에서 아틀라스를 읽는 방법 (요약)

- `sprites.bin` = zlib 압축 JSON `{"sprites": {name: {k, w, h, rows, ox?, oy?, ax?, ay?, cell?, pal?}}}`. `k="p"` 는 행 문자열 문자가 `'1'..'4'` → `PAL_MAIN[1..4]`(RIM/CORE/RIB/DARK), `k="m"` 은 `'#'` 마스크(런타임 색 틴트).
- `glyphs.bin` = zlib 압축 FHGL 바이너리: `magic[4] 'FHGL' + ver u8 + n_styles u16`, 스타일마다 `name_len u8 + name + px u16 + n_glyphs u32 + n × (cp u32, adv_q u16(1/4 px), xoff i8, yoff i8, w u8, h u8) + 1비트 비트맵`.
- `main_<family>` 스프라이트는 `ox,oy`(0x2C 존 기준 앵커)가 매니페스트/스프라이트에 있고, `blit_pal(zone, atlas, name)` 이 기본 위치로 그린다.

---

*자동 생성: `atlas_manifest.json` + `atlas/sprites.bin` (v1.0.19 원본) 에서 추출. 비밀값·개인정보 없음.*
