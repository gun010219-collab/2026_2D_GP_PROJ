# R7-D2 Windows 베타 배포 검증

2026-11-30 · R7-D1 커밋 `68a33d4`의 Windows 11 x64 v0.9.0 Beta ZIP을 사용했다. ZIP과 게임 코드는 그대로다.

**판정은 공개 배포 보류다.** ZIP 무결성, 개발 PC 실행과 Defender 검사는 통과했다. 개발 도구가 없는 Windows 11 x64 환경을 확보하지 못해 독립 PC의 오프라인 실행과 실기 판정은 미검증이다. 개발 PC에는 Python, Pico2D, Git, VS Code가 설치되어 있으며, 이 세션에서 사용할 수 있는 Windows Sandbox나 독립 VM은 확인되지 않았다.

사용자가 R7-D2 기술 검증 결과를 승인했다. 기존 ZIP으로 비공개 외부 플레이테스트를 진행할 수 있다. 독립 PC 검증과 공개 배포 승인은 대기 상태다.

## 검증한 배포 ZIP

| 항목 | 기록 |
| --- | --- |
| 위치 | `dist/r7-d1-final/CHECKMATE_v0.9.0_BETA_Windows_x64.zip` |
| 크기 | 101,589,774바이트 (96.88 MiB) |
| SHA-256 | `9462a1e4bb5618f3a6d26a652d5a868f67e6e564f53adc39152092d3f05f1b17` |
| 내용 | 288개 ZIP 항목의 CRC 정상. 런타임 데이터 223개가 소스와 SHA 일치하며 그중 오디오 파일 106개 포함. 실행 파일, DLL, 스테이지 JSON, 실행 안내, 변경 이력 및 라이선스 포함 확인. |
| 네이티브 의존성 | EXE·DLL·PYD 27개가 모두 x64. 직접·지연 import는 동봉 DLL, 이 PC의 System32, Windows API Set 범주로 확인했다. 미분류 import 0개. |

## 실제 배포 EXE와 QA EXE 결과

| 검증 항목 | 실제 ZIP의 `CHECKMATE.exe` | 별도 `CHECKMATE-QA.exe` |
| --- | --- | --- |
| 실행과 리소스 | Windows 11 Pro x64 빌드 26200 개발 PC에서 일반 사용자 권한(중간 무결성 수준), 한글·공백 경로, 별도 작업 폴더와 임시 저장 프로필로 실행했다. 타이틀과 Stage 1 전투 화면에서 배경·보드·캐릭터·HUD 확인. | R7-D1 Direct3D11 기술 검증에서 캠페인과 화면 9장 기준 해시 일치. |
| 진행과 저장 | NEW GAME의 Chapter 1 체크포인트를 확인했다. 별도 시작 검사에서 손상된 주 저장을 백업에서 복구하고 정상 종료했다. 배포 EXE로 강화 선택·CONTINUE·엔딩까지의 실기는 미검증. | R7-D1에서 25스테이지·보스 5전, 재도전, 체크포인트와 엔딩을 자동 검증했다. |
| 창·입력 | 창 모드 시작과 저장 설정으로 전체 화면 시작을 확인했다. 창 테두리 크기 변경은 기존 고정 크기 사양이다. 전투 중 자동화 포커스가 끊겼고, 타이틀에서는 F11 후 전체 화면 설정이 저장된 시도에서도 창 경계 변화를 즉시 확인하지 못했다. 재시도에서는 설정 변경이 관찰되지 않았다. F11 왕복, Alt+Tab, 마우스와 키보드의 전체 조작은 실기 대기. | 배포 EXE의 실제 입력은 이 열의 검증 범위 밖이다. |
| 사운드 | 타이틀과 Stage 1 전투의 Windows 오디오 세션에서 재생 신호를 확인했다. 스피커·헤드폰 청취와 볼륨 조절은 실기 대기. | R7-D1에서 SDL 믹서 출력으로 BGM 13개 경로, SFX 75개, Vorbis 루프 10개를 확인했다. |
| DLL·폰트·표현 | 실제 프로세스가 `_internal`의 Python 3.13, SDL2, SDL2_image, SDL2_mixer, SDL2_ttf와 VCRUNTIME140을 로드했다. 개발 PC의 Malgun Gothic·Georgia·Segoe UI 파일은 모두 존재한다. 전투 애니메이션·VFX의 연속 동작과 배포 EXE 엔딩 한글은 실기 대기. | R7-D1에서 `박건` 두 글리프와 정식 크레딧을 확인했다. |

Microsoft Defender 실시간 보호가 켜진 개발 PC에서 보안 인텔리전스 버전 `1.463.525.0`으로 원본 ZIP과 압축 해제 폴더를 각각 사용자 지정 검사했다. 두 검사 모두 위협 0건, 종료 코드 0이었다. EXE는 미서명(`NotSigned`)이며 로컬 ZIP·EXE에 `Zone.Identifier`가 없었다. 따라서 정상 다운로드 경로의 SmartScreen 경고·차단 여부는 미검증이다. [Microsoft Defender 명령줄 검사](https://learn.microsoft.com/en-us/defender-endpoint/command-line-arguments-microsoft-defender-antivirus) · [SmartScreen 평판 검사](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)

로컬 원자료는 `build/r7-d2-evidence/`에 있다. `package-audit.json`은 ZIP·DLL 검사, `production-startup.json`은 시작·저장 복구·DLL 로드 결과, `interaction/`에는 실제 배포 EXE 타이틀과 Stage 1 전투 캡처, `defender.txt`에는 검사 결과가 있다. R7-D1의 전체 unittest 1,699개 통과 기록은 [R7-D1 보고서](TASK5R7D1_WINDOWS_BETA.md)에 보존했다.

## 다른 PC에서 이어서 검수

1. Python·Pico2D·VS Code·Git을 설치하지 않은 Windows 11 x64 PC나 초기 상태 VM에서 일반 사용자 계정으로 시작한다. Windows 빌드, 표시 언어, GPU와 출력 장치를 기록한다. Windows Sandbox를 사용할 경우 네트워크를 끄고 ZIP 폴더를 읽기 전용으로 매핑해 오프라인 스모크를 수행할 수 있다. 일반 사용자 권한과 물리 키보드·오디오 검수는 실제 PC 또는 일반 사용자 계정으로 구성한 VM에서 진행한다. [Windows Sandbox 구성](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)
2. 전달받은 ZIP을 Windows PowerShell에서 검사한다. 아래 파일명을 실제 ZIP 경로로 바꾼다. Windows 탐색기의 **모두 압축 풀기**로 `%USERPROFILE%\Downloads\체크메이트 베타 검수` 같은 한글·공백 경로에 풀고 `CHECKMATE.exe`, `_internal`, `README.txt`, `LICENSES.txt`, `CHANGELOG.txt`가 함께 있는지 확인한다.

   ```powershell
   Get-FileHash -LiteralPath '.\CHECKMATE_v0.9.0_BETA_Windows_x64.zip' -Algorithm SHA256
   Test-Path -LiteralPath "$env:WINDIR\Fonts\malgun.ttf"
   ```

3. **보안 경고 검사**는 실제 전달 경로에서 다운로드한 사본으로 먼저 별도 실행한다. 파일 속성의 다운로드 표시를 유지하고, Windows 보안에서 Defender 검사 결과, SmartScreen 또는 Smart App Control의 경고·차단 여부와 표시 문구를 기록한다. 경고 또는 차단이 발생하면 사유를 기록한다. 온라인 첫 실행과 오프라인 첫 실행은 새 계정이나 초기 VM 스냅샷으로 분리한다.
4. **오프라인 검수**는 ZIP과 해시를 옮긴 뒤 Wi-Fi와 유선 연결을 끈 상태로 시작한다. 관리자 실행을 사용하지 않고 탐색기에서 `CHECKMATE.exe`를 연다. 추가 설치 요구·DLL 오류·콘솔 창 유무와 타이틀 표시를 기록한다. 창 테두리의 크기 조정 가능 여부를 먼저 확인한다. 현재 Pico2D 창은 고정 크기로 생성되므로 테두리 드래그 시 고정되는 동작과 F11 왕복 후 원래 창 위치·크기 복원을 따로 확인한다.
5. 아래 표 순서로 배포 EXE를 직접 플레이한다. 체크포인트는 챕터 시작점을 저장한다. 중간 스테이지와 다음 챕터 진입 후 각각 종료·재실행해 기대한 챕터에서 CONTINUE가 시작되는지 확인한다. 현재 계정에 개인 저장이 있으면 검수 전용 Windows 계정을 사용한다.

| 실기 항목 | 재현과 통과 기준 |
| --- | --- |
| 타이틀, 입력과 창 | 마우스와 방향키·Enter로 메뉴를 연다. 타이틀과 전투에서 F11을 두 번 눌러 창→전체 화면→창을 확인한다. 각 모드에서 Alt+Tab으로 나갔다가 돌아와 키가 눌린 채 남거나 클릭 위치가 어긋나지 않는지 본다. 그래픽·UI가 깨지거나 뷰포트가 이동하면 영상과 모니터 배율을 기록한다. |
| 전투와 강화 | NEW GAME에서 이동, 왼쪽 Ctrl 공격, 왼쪽 Alt 패링을 확인한다. 강화 선택 화면에서 1/2/3과 클릭을 서로 다른 기회에 시험한다. 플레이어·적 애니메이션, 참격·피격·패링 VFX와 배경 누락 여부를 본다. Stage 24 Queen과 Stage 25 King Pulse도 기록한다. |
| 저장과 이어하기 | `%LOCALAPPDATA%\CHECKMATE\save.json` 생성, 종료 후 CONTINUE 및 챕터 해금을 확인한다. 설정을 바꾸어 저장한 뒤 재실행하고 설정 적용과 이전 `save.bak` 존재 여부를 확인한다. 오류가 있으면 개인 정보가 없는 테스트 저장만 첨부한다. |
| 물리 오디오 | 타이틀·전투·보스·엔딩의 BGM과 공격·패링·UI 효과음을 스피커나 헤드폰으로 듣는다. SETTINGS에서 BGM과 SFX의 볼륨 내리기·올리기·음소거를 각각 시험하고, 다시 켰을 때 소리와 설정이 복원되는지 확인한다. |
| 엔딩·한글 | 25스테이지와 보스 5전을 마친 뒤 엔딩의 CREDITS를 연다. `박건`이 깨짐이나 대체 문자 없이 표시되는지 보고 RETURN을 확인한다. 폰트가 없거나 글자가 깨지면 Windows 표시 언어와 `malgun.ttf` 존재 여부를 기록한다. |

항목별로 통과·실패·미검증을 기록하고 ZIP SHA-256, Windows 빌드, 최초 경고 문구, 재현 단계와 캡처를 첨부한다. 공개 배포 판단은 그 기록을 반영해 갱신한다.
