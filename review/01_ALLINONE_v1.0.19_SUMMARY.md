# AllInOne Installer v1.0.19 — 변경 요약 · 검증 표 (정제본)

- 기준: 2026-12-31 · 차량 측 설치기 **AllInOne Installer v1.0.19**
- 기반: v1.0.18 실제 자산 위에 v1.0.19 적용, **최종 ZIP 재추출 폴더**에서 전수 검증
- `NaviHUD` 앱 소스는 ChatGPT 담당 그대로 두었습니다(이 문서 범위 밖).

---

## 1. 산출물

| 항목 | 값 |
|---|---|
| ZIP | **87 파일 · 1,982,558 B** · `testzip()` OK · `__pycache__`/`*.pyc` 0 · 비밀값 0 |
| `staging_checksums.txt` | **23파일** 전수 일치 (브리지 포함) |
| 변경 | **변경 26 · 추가 2 · 제거 0** (나머지 **59파일**은 v1.0.18과 바이트 동일) |
| 호스트 검증 | **6,290 PASS / 0 FAIL** (13개 스위트·자체 시험 합산) |

### 추가 파일 (2)
| 파일 | 크기 | 내용 |
|---|---:|---|
| `afternoon_kit_v4_7/test_v4_9_2.py` | 16,319 B | v4.9.2 깜빡임 완화 17 테스트 |
| `f10_hud_navi_live_v1_1/host_build/augment_v1019_atlas.py` | 11,352 B | v1.0.19 아틀라스 증강(+65 `minibig_*`, +`kr20`) |

### 변경 파일 (26) — 주요 파일 크기
| 파일 | 크기 | 비고 |
|---|---:|---|
| `afternoon_kit_v4_7/hud_mode_auto.py` | 215,415 B | **v4.9.2** |
| `afternoon_kit_v4_7/hud_mode.conf` | 7,579 B | `DRIVE_MIN_SEND_MS=1500` 등 |
| `afternoon_kit_v4_7/f10_f303_watchdog.sh` | 13,742 B | **v1.2.1** QNX 경로 수정 |
| `afternoon_kit_v4_7/test_f303_watchdog_host.sh` | — | 26→36 PASS |
| `afternoon_kit_v4_7/README_AFTERNOON_v4_KR.md` | — | v1.0.19 블록 |
| `f10_hud_navi_live_v1_1/f10_hud_navi_udp_daemon.py` | 115,452 B | **navi_live v1.3.6** |
| `f10_hud_navi_live_v1_1/render_packet_3zone.py` | 56,604 B | **v1.0.19 렌더러** |
| `f10_hud_navi_live_v1_1/atlas/sprites.bin` | 78,242 B | 348→413 |
| `f10_hud_navi_live_v1_1/atlas/glyphs.bin` | 108,848 B | 8→9 styles |
| `f10_hud_navi_live_v1_1/atlas_manifest.json` | 57,479 B | counts 413/9 |
| `f10_hud_navi_live_v1_1/test_atlas_renderer.py` · `test_navi_live.py` · `test_actual_angle.py` · `test_py27_compat.py` · `test_r0_bridge_v13.py` | — | v1.0.19 회귀 추가 |
| `f10_hud_navi_live_v1_1/README.md` · `README_FIRST.txt` | — | v1.0.19 블록 |
| `README_INSTALL_KR.md` · `install_f10_hud.sh/.bat` · `uninstall_f10_hud.sh/.bat` · `remote_install.sh` · `remote_uninstall.sh` · `staging_checksums.txt` · `test_installer_host.sh` | — | 1.0.19 통일 · 재기동 안내 |

---

## 2. 구현 상세

### A. 렌더러 `render_packet_3zone.py` (v1.0.19) + 아틀라스 v1.0.19

#### A-1. `0x18` 상단 바 — ETA 제거 · 중복 km 제거 · `kr20` 20 px

| 조건 | v1.0.18 | v1.0.19 |
|---|---|---|
| 문구 | `00:13 264km 264km` (pin + kr14) — ETA + 잔여 km 중복 | **`3시간 19분 · 264km`** (pin + **kr20**) |
| 잉크 | 136×10, x 82–218 | **170×18**, bbox [65, 12, 235, 30] |
| RLE | 2,712 B | **2,984 B** |
| 안전 배지 동시 표시 | 3,936 B (`00:13 264km 264km` + 보호 225m) | **3,712 B** (`199분 · 264km` 자동 압축 + 보호 225m) |

- 입력: `street=00:13 264km` + `remain_km=264.0` → `split_street_text()` · `fmt_remain_min()` 추가.
- 규칙: ETA 토큰과 중복 km를 제거하고, 남은 분(`remain_min`)과 남은 거리만 `kr20`으로 크게 표시. 안전 배지가 오른쪽에 붙으면 같은 줄에 맞도록 `199분 · 264km`로 자동 압축.

#### A-2. `0x2C` 메인 — 다음 턴 2배 확대 (`minibig_<family>` + Chakra `c30/c20`)

| 항목 | v1.0.18 | v1.0.19 |
|---|---|---|
| next_arrow | 14×12 `mini_left` @[133,56,147,68] | **28×23 `minibig_left`** @[110,50,138,73] (2.00× / 1.92×) |
| next 거리 (`69m`) | `n13` 잉크 26×9 @[151,58,177,67] | **`69` c30 + `m` c20** 잉크 55×21 @[144,52,199,73] (2.33× / 2.12×) |
| dist 블록 | [112,22,199,48] | [112,18,199,44] |
| speed ring | [216,6,260,50] | 동일 |

- `minibig_<family>` **65개** (28×23 ~ 21×32): 기본 41 = `downscale_mask` box (28,32), clock 24 = 회전 T에서 동일.
- 거리 폰트: 좁으면 `c30→c24→c17→n13` 자동 축소. 예산 초과 시 **같은 simplify level에서 소형 `next` 행으로 폴백**.
- 최악 `0x2C` **10,240 B** 유지, 65-family simplify histogram v1.0.18과 동일 `{0:155, 1:4, 2:38, 3:3, 4:8, 5:3}`, `OVERLAPS 0`.

#### A-3. `0x2C` 세로 간격 18 px (요청: "next arrow가 위쪽 225m랑 너무 가까움")

- dist 행 최대 **−4 px** 상승 (`NEXT_RAISE_PX=4`, 잉크 상단 ≥ `NEXT_TOP_MIN=14`)
- next 행 최대 **+8 px** 하강 (`NEXT_DROP_PX=8`, 잉크 하단 ≤ `NEXT_BOTTOM_MAX=92`, 차선 행 ~94+ 보존)
- 기준 패킷 조건(실차 캡처 A: 225 m 우회전 · ↰ 69 m · 제한 30 · 진행률 35% · remain_min 199 · remain_km 264.0) 실측:
  **dist [112,14,199,40] · next arrow [110,58,138,81] · next dist [144,60,199,81] → 간격 18 px**
  (v1.0.18 8 px → v1.0.19 1차 6 px → 최종 **18 px**; next 행 +8 px, dist 행 −4 px)
- `0x2C` RLE **6,480 B** / 겹침 0.
- 소형 폴백 행 기하(`next_big=False`)는 v1.0.18 그대로(간격 보정 미적용).

#### A-4. 아틀라스 v1.0.19

| 항목 | v1.0.18 | v1.0.19 |
|---|---:|---:|
| sprites | 348 | **413** (+65 `minibig_*`) |
| glyph styles | 8 | **9** (+`kr20` Pretendard-Bold 20 px) |
| `kr20` 글리프 | — | ASCII 95 + `시간분·…` 5 = **100자** |
| families | 65 | 65 (24방향 포함, 불변) |

- 보존 앵커: 기존 **348 스프라이트 JSON** · 기존 **8 스타일 raw 레코드**(390,243 B) · 65 패밀리 목록 **바이트 동일**.
- `counts.minibig_arrows=65 / total_sprites=413 / glyph_styles=9`.

### B. `hud_mode_auto.py` **v4.9.2** — 1~2초 개별 깜빡임 완화

1. **레이어별 변경 판정 전송**: `changed_top`(0x18) / `changed_main`(0x2C) 분리 → `HudLink.send_layers()` 로 **바뀐 레이어만** `send_bitmap`.
   - DRIVE 기어 변경 = `0x18`만 전송, PARKED 오일 +5 ℃ = `0x2C`만 전송 (테스트 확인).
2. **`0xC05` 실패·무응답 처리**: `send_bitmap` 반환 `True`/`False`/`None`.
   - **`True`(ack)일 때만** 해당 레이어 `last_*_payload` 갱신 → 실패/무응답이면 다음 eligible 루프에 그 레이어만 재시도.
   - `_wait_ack` 타임아웃 상한 **`ACK_TIMEOUT_SECONDS=1.0 s`** (2.0→1.0; `0xC04` 크기 질의는 `--answer-timeout 2.0` 유지).
3. **DRIVE anti-blink**: `DRIVE_RPM_DEADBAND=10 rpm` (마지막 **전송** 프레임 RPM 기준 — 1 rpm씩 흘러도 10 rpm 쌓이면 전송), `DRIVE_MIN_SEND_MS` 기본 **800→1500 ms** (conf `DRIVE_MIN_SEND_MS=1500`), **0↔양수 RPM 경계는 데드밴드·최소간격을 모두 건너뛰고 즉시 전송**.
4. PARKED 게이트(3.0 s · ±2 ℃)는 v4.8 그대로.
5. **`--test-overwrite`** 추가: 기본 전송 경로는 **기존 그대로(`0x220` 포함)**. 실행 시 10초 시퀀스 — ① A 보통전송(RPM 1,400 / 4 파랑, 0x220+0x204+0xC05) ② **0x220 없이 `0xC05`만**으로 B(RPM 5,200 / P 빨강) 덮어쓰기 ③ 0x220 없이 A 덮어쓰기 ④ 0x220 비우기 + 0x204 숨기기 원복. `send_bitmap(..., clear=False)` / `send_bitmap_overwrite()`.

### C. `f10_f303_watchdog.sh` v1.2.1 — QNX 경로 수정

- `dirname`/`basename` **호출 제거** — `${0%/*}` · `${0##*/}` (주석 제외 호출 0), `CDPATH= cd -- … && pwd` 로 `SELF_DIR` 계산.
- `$KIT/run_f303_v5.sh` 가 없으면 **`KIT=<차량 키트>/afternoon_kit_v4_7` 하드 폴백**.
- 원인: QNX `slot-a/boot.sh` 실행 시 `$(dirname "$0")`가 `/fs/ram3/nbt-aa-native`로 잡혀 `run_f303_v5.sh: No such file or directory` 발생.
- `test_f303_watchdog_host.sh` 26→**36 PASS** (dirname/basename 미존재 PATH 모사 + 폴백 + 소스 검사 추가).

### D. `f10_hud_navi_udp_daemon.py` — `navi_live v1.3.6`

- `DEMO_STALE 5.0 → 10.0`, `VERSION = "1.3.6 (2026-12-31)"`.
- **`normalize_render()` 가 `remain_min`(0..1440, 없으면 None) 보존** — v1.3.5는 이 키를 빼서 실제 R0/UDP 경로에서 `0x18`이 `3시간 19분 · 264km`를 그릴 수 없었음(v1.0.18엔 미사용이라 무해).
- `--self-test` 162→**167 PASS** (v1.3.6 항목 5개: demo_stale_10 · atlas 413/9/kr20 · kr20 0 missing · kr20+minibig render · next gap ≥16).

### E. 설치기 · 1.0.19 통일 + 재기동 안내

- `INSTALL_VERSION='1.0.19'`, install/uninstall `.sh/.bat`, `remote_install.sh`, `remote_uninstall.sh`, README 4종, `staging_checksums.txt`(23줄).
- `boot.sh` 훅 10/12/15 시차·QNX 6.5 호환 변경 없음(`sh -n` PASS).
- finalize 완료 메시지 맨 끝에 **재기동 안내**: "설치만으로는 구버전 프로세스가 메모리에 남음 → ① 차량 NBT 재부팅(IGN OFF→ON) 또는 ② 1줄 재기동(`slay …; sleep 1; sh …/f10_f303_watchdog.sh & sh …/run_auto_v5.sh --daemon & sh …/navi_live.sh start &`)".
- `README_INSTALL_KR.md` 에 v1.0.19 블록·`### 재기동 안내` 절 추가.

---

## 3. `0x18` / `0x2C` 1~2초 개별 깜빡임 — 원인 3대와 해결책 (v4.9.2)

증상: PARKED 중 또는 주행 중 `0x18` 화면과 `0x2C` 화면이 **각각 따로** 1~2초 사라졌다가 다시 보임.

### 원인 1 — 전송 순서: 매 재전송마다 레이어를 먼저 지우고, 비트맵은 전송이 끝나야 그려짐

- v4.9.1(`v1.0.18`) `HudLink.send_bitmap()`: `0x220` clear → `0x204` show → `0xC05 ImageAddBitmap` → `_wait_ack` 순서. 전송 중에는 레이어가 비어 보임.
- 실차 실측: `navi_live` SEND **1005 ms**(0x18 2.2 KB + 0x2C 7.2 KB + 2 cmd) / **1376 ms**(1.8 KB + 9.7 KB + 10 cmd). 문서 벤치(tx1 7 KB 360–490 ms, 11 KB 570 ms) → **약 10–18 KB/s**.
- 레이어 크기: PARKED `0x18` 6,186 B(≈0.35–0.5 s) · `0x2C` 13.5–14.0 KB(≈0.75–1.1 s); DRIVE `0x18` 3.9–5.1 KB · `0x2C` 8.6–13.5 KB. 합 1–2 s, 순차 전송이라 `0x18`/`0x2C`가 별도로 사라져 보임.
- **해결(v4.9.2)**: 바뀐 레이어만 전송(아래 원인 2) → 불필요한 clear+재전송 횟수 제거. 근본 대안(`0x220` 생략, 같은 bmpId `0xC05` 덮어쓰기)은 §5의 1회 테스트로 판정.

### 원인 2 — 바뀌지 않은 레이어까지 재전송 + DRIVE anti-blink 게이트 없음

- `cmd_daemon`: `changed = pay_m != last or pay_t != last_top` → `send_frame_pair` 가 **바뀌지 않은 레이어까지** 재전송.
- 시뮬레이션: DRIVE rpm +1 → `0x2C` `0xC05` **5회 전부 동일 payload(8,634 B) 재전송**; PARKED oil 변화 시 `0x18` 동일 payload(6,186 B) 재전송.
- DRIVE anti-blink 게이트 없음 (`min_drive=0.8 s`).
- **해결(v4.9.2)**: `changed_top`/`changed_main` 분리 + `send_layers()` 로 바뀐 레이어만 전송, `DRIVE_RPM_DEADBAND=10 rpm`, `DRIVE_MIN_SEND_MS=1500 ms`, 0↔양수 경계는 즉시 전송.

### 원인 3 — `0xC05` 실패 처리 없음

- v4.9.1: `send_bitmap()` 반환값 무시, `last_payload` 를 성공으로 간주, 재시도 없음, `_wait_ack` 타임아웃 2.0 s만 소모.
- **해결(v4.9.2)**: `send_bitmap` 반환 `True/False/None`, **True(ack)일 때만** `last_*_payload` 갱신, 실패/무응답 시 다음 eligible 루프에 그 레이어만 재시도, ACK 타임아웃 **1.0 s**(`0xC04` 크기 질의 2.0 s 유지).

### 제외한 후보 (원인 아님)

- `0x20E` 스왑(term `0x00 0x1F`/`0x20` 전용·순서 정상), `0x204` hide(업데이트 중 없음; cleanup 때만), 6WB 충돌(같은 CLI 직렬화 → 지연만), f303 stale(`F303_STALE_SECONDS=8` — 간헐 토글 시 추가 재전송 원인 정도).

---

## 4. 테스트 스위트 전수 표 — **6,290 PASS / 0 FAIL**

최종 ZIP 재추출 폴더에서 실행. v1.0.18(6,116 PASS) 대비 **+174**.

| 스위트 | 결과 | v1.0.18 대비 | 비고 |
|---|---:|---:|---|
| `test_installer_host.sh` | **600 PASS / 0 FAIL** | +25 | 신규 `[27]` v1.0.19: 로컬 설치·state·boot 훅·atlas 413/kr20·렌더 폭 170/간격 18/상·하한·`remain_min` 보존·복원 199분·v4.9.2/v1.3.6/watchdog/재기동 안내 grep + python 12항목 |
| `test_navi_live.py` | **519 PASS / 0 FAIL** | +18 | v1.0.19 회귀: atlas 413/9·kr20 0 missing·기준 패킷 R0→렌더 폭 170·배지 압축 199분·minibig 28×23·간격 ≥16·상단 ≥14/하단 ≤92·budget·v1.3.6 DEMO_STALE 10 + self-test 167 |
| `--self-test` (navi_live) | **167 PASS / 0 FAIL** | +5 | demo_stale_10 · atlas 413/9/kr20 · kr20 0 missing · kr20+minibig render · next gap ≥16 |
| `test_atlas_renderer.py` | **4,518 PASS / 0 FAIL** | +94 | 신규 `[7]` v1.0.19: 65 minibig·348·8스타일 바이트 앵커·kr20 100자·0x18 kr20 폭/배지 압축·next 2x·간격 18·경계 14/92·소형 폴백 기하·legacy/최종 RLE. 최악 0x18 4,248 B · 0x2C 10,240 B · aux 1,008 B · **OVERLAPS 0** |
| `test_actual_angle.py` | **31 PASS / 0 FAIL** | +1 | `next_row_minibig_24_of_24` · worst RLE 6,232→**6,792 B** (<10,240) · 48/48·24/24 유지 |
| `test_py27_compat.py` | **118 PASS / 0 FAIL** | +2 | kr20 `draw_text` + `minibig_left` blit, Py2 str 인덱싱 에뮬레이션 |
| `test_r0_bridge_v12.py` | **72 PASS / 0 FAIL** | ±0 | — |
| `test_r0_bridge_v13.py` | **124 PASS / 0 FAIL** | +2 | 413·minibig 65·348 앵커·v1.3.6 |
| `test_afternoon_kit_v4_7` | **65 OK** | ±0 | — |
| `test_v4_8` | **13 OK** | ±0 | — |
| `test_v4_9` | **10 OK** | ±0 | — |
| `test_v4_9_2` (신규) | **17 OK** | +17 | v4.9.2: 상수·conf·파서 / PARKED 0x2C만 전송 / DRIVE 0x18만 전송 / no-ack·error-ack 재시도(0x18만 재전송, C05 대기 1.0 s·C04 2.0 s) / RPM ±10 데드밴드·+10 전송·1.5 s 하한·0→양수·양수→0 즉시 / `--test-overwrite` 순서·무해제 구간·원복·`--keep` |
| `test_f303_watchdog_host.sh` | **36 PASS / 0 FAIL** | +10 | dirname/basename 미존재 PATH 모사 + 하드 폴백 + 소스 검사 |
| **합계** | **6,290 PASS / 0 FAIL** | **+174** | — |

---

## 5. `0xC05` overwrite 1회 테스트 — 검증 판정 기준

**목적**: `0x220`(clear) 없이 **같은 bmpId `0xC05`만**으로 새 비트맵을 보내 화면이 깜빡임 없이 교체되는지 판정. **기본 전송 경로는 기존 그대로(`0x220` 포함)**이며, 이 시험은 opt-in(`--test-overwrite`)입니다.

### 실행 (차량 셸 · 키트 상대 경로만 표기, 접속 호스트/계정은 비공개)

```sh
# ① 기존 데몬 정지 → ② 10초 overwrite 시퀀스 → ③ 데몬·navi_live 재시작
slay hud_mode_auto.py 2>/dev/null; slay f10_hud_navi_udp_daemon.py 2>/dev/null; sleep 1
sh <KIT>/afternoon_kit_v4_7/run_auto_v5.sh --test-overwrite --seconds 10; sleep 1
sh <KIT>/afternoon_kit_v4_7/run_auto_v5.sh --daemon >/fs/ram3/f10_hud_auto.log 2>&1 &
sleep 2
sh <KIT>/f10_hud_navi_live_v1_1/navi_live.sh start >/fs/ram3/navi_live.log 2>&1 &
```

### 10초 시퀀스

| 단계 | 화면 | 전송 |
|---|---|---|
| ① | A — RPM 1,400 / 4단 (파랑) | 보통 전송: `0x220` + `0x204` + `0xC05` |
| ② | B — RPM 5,200 / P (빨강) | **`0x220` 없이 `0xC05`만**으로 덮어쓰기 |
| ③ | A 복귀 | **`0x220` 없이** 원래 화면(A)로 덮어쓰기 |
| ④ | 순정 원복 | `0x220` 비우기 + `0x204` 숨기기 (테스트가 스스로 정리) |

이후 데몬 2종(`hud_mode_auto.py` · `navi_live`) 재시작.

### 판정 기준

| 관찰 | 판정 | 다음 조치 |
|---|---|---|
| ②③에서 **(a)** 화면이 잠깐이라도 비거나 깜빡이지 않고 새 화면으로 **바로 바뀜**, **(b)** 이전 화면의 **잔상·겹침 없음** | **성공** — `0x220` 생략 가능 | 기본 경로 승격 검토 |
| **잔상·겹침** 있음, 또는 **화면이 바뀌지 않음** | **실패** — `0x220` 유지 | 현 기본값(`0x220` 포함) 유지 |
| ④ 원복이 안 됨(순정 계기판이 안 돌아옴) | 시험 중단·재기동 | 재기동 1줄로 복구 후 원인 확인 |

### `--keep` 옵션

- `--keep` 을 주면 ④ 원복 단계를 건너뛰어 화면을 남겨 둔 채 관찰할 수 있음(테스트용).

---

## 6. verified / unknown

### verified (호스트 · ZIP 재추출 기준)
- 위 **6,290 PASS** 전부.
- `atlas/sprites.bin` · `glyphs.bin` · `atlas_manifest.json` 파일 해시 = 매니페스트 / `staging_checksums.txt` 23줄 일치.
- 기존 **348 스프라이트 · 8 스타일 · 65 패밀리 바이트 동일**.
- `testzip()` OK · `__pycache__` 0 · 비밀값 0.
- 실제 아틀라스 + 실제 `aux_gauge_21d.py` 48/48.
- 모의 차량 루트 로컬 설치 · state `VERSION='1.0.19'` · `boot.sh` 훅 · 재기동 안내 문자열.
- `sh -n` 전 스크립트 PASS · QNX 워치독 경로(dirname/basename 없이) 호스트 모사 PASS.

### unknown / 미검증 (실차 필요)
- **실차 미실행** (차량 자동 설치·전송 안 함). QNX Python 2.7.2 `-S` 실기 동작은 호스트 py2 문법(lib2to3) + Py2Str 인덱싱 에뮬레이션 + py3-only AST 0 으로 대체 — **실차 확인 필요**.
- **`0x220` 생략 `0xC05` 덮어쓰기 성공 여부 미검증** — 기본값은 기존(`0x220` 포함) 유지, §5 판정 후 결정.
- **`0xC05` ack 타임아웃 1.0 s · 실패 재시도**: 실차에서 ResultAck이 관측돼 왔으나, HUD가 어떤 이유로 ack을 놓치면 그 레이어를 최소간격마다 반복 재전송하게 됨(화면이 그대로인데 트래픽만 반복) — **실차 로그 확인 필요**.
- `0x18` kr20 줄바꿈/폭은 기준 패킷 조건(`3시간 19분 · 264km`, `199분 · 264km`)과 긴 목적지에서 **호스트 렌더로만** 확인 — 실차 폰트/크기 체감은 미리보기 기준.
- NaviHUD 앱이 R0/UDP로 `remain_min`을 실제 보내는지(값 정확도)와 회전교차로 각도는 이전 노트와 동일하게 실차 확인 필요.
