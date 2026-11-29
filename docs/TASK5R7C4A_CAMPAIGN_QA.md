# R7-C4-A 전체 캠페인 최종 QA

2026-11-29 기준 `bd65856d4ff1db0bfa865b9d6c8e1fbe811cc273`의 정식 R7-B4 기본값에서 검증했다. 이 작업의 런타임 수정은 손상 저장에서 타이틀 진입이 중단되는 오류에 한정했다. 정식 캠페인 산출물은 수정 전후 바이트 단위로 일치했다. 사용자 전체 캠페인 실기는 대기 중이다. [R7-B4 승인 기록](TASK5R7B4_BALANCE.md)

## 자동 검증

실행 환경은 Windows 11 빌드 26200, Python 3.13.7, Pico2D 1.5.1, SDL 2.32.10이다. 저장 관련 자동 시험은 임시 프로필을 사용했다.

| 구분 | 확인한 범위 | 결과 |
| --- | --- | --- |
| 기준 전체 unittest | 변경 전 테스트 1,694개를 모듈별 네 그룹으로 실행 | 1,694 통과, 실패 0, 오류 0, skip 0 |
| 최종 전체 unittest | `python -m unittest discover -s tests -v`로 기존 1,694개와 손상 저장 회귀 2개 실행 | 1,696 통과, 실패 0, 오류 0, skip 0. 510.064초 |
| 순수 로직 캠페인 | 공격·체력·기동·균형형 × 추격·회피 우선 | 연속 8/8 완주, 매회 25스테이지와 보스 5전. 독립전 200/200 생존 |
| 순수 로직 진행·저장 | 남은 HP 이월, MAX HP의 현재·최대 +1, 챕터 전환 최대 HP 회복, 전체 능력치 계승, GAME OVER 재시작, 동일 빌드 보스 재도전 | 정상. 기동·추격은 Stage14에서 HP 1, Stage15에 HP 1로 진입해 클리어 후 다음 챕터에서 회복 |
| 저장 호환성 및 실패 | v1 공격 레벨을 v2로 이관하고 HP·MOVE 레벨은 초기값 적용. 챕터 체크포인트 복원, 정상 백업 복구, 지원하지 않는 버전·읽기 실패, 원자적 교체 실패, 동시 실행 | 임시 프로필에서 통과. v1 정상 원본은 첫 마이그레이션 때 백업 |
| Windows SDL / Direct3D11 정식 타이틀 | 잠금 미리보기, SETTINGS, NEW GAME, 전투에서 타이틀 복귀, CONTINUE, 25스테이지, 엔딩·최종 보스 재도전·크레딧·타이틀·EXIT | 통과. 챕터 5개 해금·저장, 재로드 시 Stage21과 저장된 진입 빌드 복구. 캡처 9장, 텍스처 189/189 로드·해제 |
| Windows SDL / Direct3D11 렌더링 | 모든 챕터 배경·Stage1~25 기물, Stage24 복수 Queen과 Stage20·25 Pulse, HP·전조·전면 패널, 애니메이션 11상태, 전투 VFX 16종 | 아트 254프레임, 555/555 로드·해제. 애니메이션 288/288, VFX 261/261. Stage25 King 텍스처 누락 주입 시 부분 로드 자원 해제와 폴백 확인 |
| 전투 스프라이트 | Pawn·Rook·Knight 19장면, Bishop·Queen·King 18장면, 플레이어 네 방향 공격 및 패링 | 실제 공격 전조·발동·이동·착지와 아틀라스 교체 비교 통과. 각 묶음의 아틀라스 로드·해제는 102/102, 139/139, 18/18 |
| 성장 표시 | 공격력별 검기 5등급, 최대 HP 3/4/5/6 갑옷과 9가지 자세, 이동 18/15/12틱 × 갑옷 4등급, MOVE 카드 100/120/150% | 통과. 갑옷 36상태와 이동 12조합의 렌더링 확인. 이동 검사의 텍스처 279/279 로드·해제 |
| 오디오 API 및 믹스 | 정식 장면 전환의 음악 호출 19개, 믹서 더미 장치에서 공유 SFX 35개·챕터 SFX 40개·BGM 경로 13개, Vorbis 루프 10개, 독립 BGM/SFX 설정 저장 | 통과. 실제 스피커의 전환, 체감 음량, 음소거와 루프 이음새는 실기 대기 |
| Windows SDL 이벤트 | F11 창 → 전체화면 → 창, 손상 저장 안내와 SDL_QUIT 종료. SDL 입력 회귀에서 모달·포커스·동시 키·눌린 키 복귀 | 통과. F11은 SDL 큐 주입과 입력 포커스 플래그 보완을 사용하고 실제 SDL 화면 상태를 판독했다. 네이티브 데스크톱 입력 시험은 `GetCursorPos` 실패로 중단됐다 |
| 에셋과 자원 | 25개 스테이지 데이터, 아트 카탈로그의 추적 300개·로컬 보관 263개, 숨김 Direct3D11 반복 실행 | 스테이지·카탈로그 통과. 37.512초 동안 6,420프레임과 스테이지 전환 12회. 텍스처 449/449, 폰트 12/12, SFX 청크 52/52, 음악 6/6. 종료 직전 추적 핸들 0 |

정식 타이틀 자동 시험은 실제 메뉴와 렌더러에 합성 입력을 전달한다. 25스테이지 전투는 실제 전투 엔진을 구동하는 자동 전투 드라이버가 진행한다. GAME OVER 화면 캡처, R 재시작과 보스 재도전 처리는 별도 SDL 회귀와 진행 테스트에서 확인했다. 화면 캡처 확인과 SDL 자동 입력은 사용자 실기 결과와 구분한다.

### 정식 캠페인 보스 결과

| Stage | 종료 | 종료 틱 | 남은 HP / 최대 HP |
| ---: | --- | ---: | ---: |
| 5 | BOSS_CLEAR | 494 | 2/3 |
| 10 | BOSS_CLEAR | 421 | 2/3 |
| 15 | BOSS_CLEAR | 530 | 3/3 |
| 20 | BOSS_CLEAR | 645 | 2/4 |
| 25 | BOSS_CLEAR | 606 | 4/6 |

보스 5전을 포함한 25개 종료 행이 정식 기준, 타이틀 자동 QA의 수정 전후, 아트·VFX·검기 캠페인에서 일치했다. 빌드별 자동 캠페인은 다음과 같다.

| 빌드 | 추격 누적 피해 / 최종 HP | 회피 우선 누적 피해 / 최종 HP | 독립전 |
| --- | --- | --- | ---: |
| 공격 | 6 · HP 4/6 | 0 · HP 6/6 | 50/50 |
| 체력 | 5 · HP 4/6 | 0 · HP 6/6 | 50/50 |
| 기동 | 4 · HP 6/6 | 0 · HP 6/6 | 50/50 |
| 균형 | 9 · HP 4/6 | 0 · HP 6/6 | 50/50 |

최종 HP는 현재 HP·최대 HP 순서다. 추격 재현은 보스 25를 606틱, 회피 우선 재현은 638틱에 종료했다.

## 발견 결함 및 남은 항목

| 심각도 | 상태 | 재현과 결과 |
| --- | --- | --- |
| P1 진행 차단 | 수정 | 임시 프로필의 `save.json`에 깊이 5,000의 JSON 배열을 쓰고 `python main.py`를 실행하면 Python 3.13.7의 JSON 디코더에서 `RecursionError`가 발생했다. 기본 저장과 정상 백업을 조합한 경우, 손상 기본 저장과 과도하게 중첩된 백업을 조합한 경우의 신규 회귀가 수정 전 오류 2건을 재현했다. 디코더의 재귀 한계 오류를 기존 손상 처리 경로로 보내고 두 회귀 및 Windows SDL 타이틀 진입을 재검증했다. 백업을 사용할 수 있으면 데이터를 복원하고 저장 교체 전에 손상 원본을 남긴다. 백업을 사용할 수 없으면 안내를 표시하고 타이틀로 진입한다. |
| P3 QA 도구 | 수정 | 적 스프라이트 `--group martial`에서 기존 Stage13 입력 LLLL은 Pawn 발동 642틱에 GAME OVER를 냈다. R7-B4에서 같은 Pawn을 관찰하는 LLLLUU 경로의 발동은 378틱이다. Stage3 Knight의 좌·상 방향은 각 기존 입력 경로에서 192→181틱, 408→375틱으로 확인했다. 입력·관측 틱 3건을 갱신하고 19장면의 기존 프레임·방향·공격 전조·착지·자원 검증을 통과했다. |
| P3 문서 불일치 | 수정 | README의 조작표와 진행 안내가 실제 ESC·영구 저장·챕터 시작·보스 재도전 동작과 달랐다. 현재 동작과 실기 검수 링크를 반영했다. |
| 기존 P2 보드 전면 접합 | 실기 대기 | Stage16·21의 중앙 문장 분리와 상판 경계 위 픽셀 일치를 다시 확인했다. 용암·고딕의 패널 좌우 경계와 어두운 타일의 가독성은 창·전체화면에서 확인한다. |
| 기존 Stage24·25 성능 항목 | 실기 대기 | `PERF-R7A2B-STAGE24-QUEENS`와 `PERF-R4-STAGE25-PULSE`는 기존 상태를 따른다. 이번 숨김 창 자원 검사는 실제 포커스가 있는 Windows 전체 프레임 측정과 구분한다. |

자동 범위에서 추가 P0/P1 진행 차단 결함은 재현되지 않았다. Windows 네이티브 커서·포커스 전환과 실제 오디오 출력은 이번 환경에서 관찰할 수 없었다. 이번 단계의 사용자 실기 결과는 아직 없으며, 앞선 R7-B4 6/6과 개별 화면·성장 승인은 각각의 기존 검수 결과로 기록한다. [기존 열린 항목](BUGS.md)

## Windows 사용자 실기 검수

저장소 루트의 PowerShell에서 임시 프로필로 정식 타이틀을 시작한다. 저장·CONTINUE 검수로 재실행할 때는 첫 두 줄을 생략하고 같은 세션의 `$qaProfile`을 사용한다. 화면·음향 비교용 `CHECKMATE_*` 덮어쓰기 변수가 없는 세션에서 실행한다.

```powershell
$qaProfile = Join-Path $env:TEMP ('checkmate-r7c4a-play-' + [Guid]::NewGuid())
New-Item -ItemType Directory -Path $qaProfile | Out-Null
$priorLocalAppData = $env:LOCALAPPDATA
try {
    $env:LOCALAPPDATA = $qaProfile
    .\.venv\Scripts\python.exe main.py
} finally {
    $env:LOCALAPPDATA = $priorLocalAppData
}
```

- [ ] 초기 타이틀에서 CONTINUE 비활성, Chapter 1 입장, Chapter 2~5 잠금 미리보기를 확인한다. NEW GAME으로 25스테이지와 보스 5전을 순서대로 진행한다.
- [ ] 공격·체력·기동·균형 빌드로 카드 키 1/2/3과 클릭, MAX 표시, 검기 5등급, 최대 HP별 갑옷과 100/120/150% 이동을 확인한다. 저체력에서 ATTACK/MOVE 이월, MAX HP의 현재·최대 +1, N 전환 후 전체 능력치 계승 및 최대 HP 회복을 확인한다.
- [ ] GAME OVER 후 R을 눌러 챕터 시작 빌드·최대 HP가 복원되는지 본다. Chapter 1~4 보스에서 R로 동일 빌드·최대 HP 재도전과 N 진입을 확인한다. Stage25 엔딩의 결과·크레딧·REPLAY FINAL BOSS·MAIN MENU를 확인한다.
- [ ] Stage5·10·15·20을 클리어할 때마다 해금과 타이틀 복귀 후 CHAPTER SELECT를 확인한다. 중간에 종료·재실행해 CONTINUE가 해당 챕터 시작 및 진입 빌드를 여는지 확인한다. 기존 v1 저장 및 손상 복구 검수에는 사본을 사용한다. 정상 백업이 있는 손상 저장, 백업 없이 손상된 저장, 새 버전의 읽기 전용 경고를 각각 확인한다.
- [ ] 챕터별 배경과 모든 기물의 이동·공격·피격·사망, 플레이어 공격·패링, HP·위험 셀 가독성을 확인한다. Stage13 Queen, Stage14 혼합 경고, Stage16·21 전면 패널, Stage19 혼전, Stage24 복수 광선 및 Stage20·25 Pulse에서 회피·패링 연출을 확인한다.
- [ ] 실제 출력 장치에서 타이틀, 5개 일반전·보스 음악, 엔딩·크레딧, 전투·메뉴 효과음, 전환과 루프를 확인한다. SETTINGS의 BGM/SFX 각각 ± 및 MUTE와 재실행 후 복원을 확인한다.
- [ ] 창 리사이즈와 F11 왕복 중 카드·SETTINGS 클릭 좌표를 확인한다. 전투에서 방향키·왼쪽 Ctrl·왼쪽 Alt, Alt+Tab 복귀와 눌린 키 해제를 확인한다. ESC의 설정 닫기와 타이틀 복귀, 타이틀 EXIT, 창 X 및 Alt+F4를 각각 확인한다.
- [ ] Stage24·25 반복에서 체감 끊김, 첫 전투 프레임, 오류 또는 에셋 폴백을 기록한다. 환경(Windows 버전·화면 모드·GPU·오디오 장치), 도달 Stage, 보스 결과, 재현 순서와 캡처를 남긴다.

실기 검수용 개발 진입점은 `tools/chapter_art_play.py 13`, `14`, `19`, `24`, `25`다. 선택한 스테이지의 가독성·입력 재현에 사용하며 정식 타이틀부터 완주한 기록은 별도로 남긴다.

## 자동 검증 재실행

```powershell
$qaOut = Join-Path $env:TEMP ('checkmate-r7c4a-auto-' + [Guid]::NewGuid())
New-Item -ItemType Directory -Path $qaOut | Out-Null
$py = '.\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -v
& $py validate_stage_data.py
& $py tools/audit_art_baseline.py
& $py tools/r7c3_growth_qa.py "$qaOut\builds.json"
& $py tools/release_game_qa.py --renderer direct3d11 --output "$qaOut\release"
& $py tools/release_art_qa.py --renderer direct3d11 --output "$qaOut\art"
& $py tools/animation_qa.py --renderer direct3d11 --output "$qaOut\animation"
& $py tools/sprite_animation_qa.py --renderer direct3d11 --output "$qaOut\sprites"
& $py tools/enemy_combat_sprite_qa.py "$qaOut\sprites-martial" --group martial
& $py tools/enemy_combat_sprite_qa.py "$qaOut\sprites-caster" --group caster
& $py tools/player_combat_sprite_qa.py "$qaOut\sprites-player"
& $py tools/combat_vfx_qa.py --renderer direct3d11 --vfx-layered --telegraph --attack-motion --player-combat --articulation --output "$qaOut\vfx"
& $py tools/blade_growth_qa.py "$qaOut\blade-tiers"
& $py tools/blade_growth_qa.py "$qaOut\blade-campaign" --campaign
& $py tools/player_armor_qa.py --capture "$qaOut\armor"
& $py tools/movement_growth_qa.py --capture "$qaOut\movement"
& $py tools/audio_review.py --verify
& $py tools/r7c2_soak.py "$qaOut\soak.json" --seconds 20
# 활성 Windows 데스크톱에서 별도 실행
& $py tools/r7c2_window_qa.py "$qaOut\window"
```
