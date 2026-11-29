# R7-D1 Windows 독립 실행형 베타

2026-11-30, 게임 기준 `1a8aa6a`. Windows 11 x64용 CHECKMATE v0.9.0 Beta를 PyInstaller onedir로 패키징했다. 게임 기능, R7-B4 밸런스, 아트, 전투 규칙, 저장 정책과 성능 코드는 기준 커밋을 사용한다.

## 산출물과 실행

| 항목 | 값 |
| --- | --- |
| 실행 파일 | `dist/r7-d1-final/CHECKMATE/CHECKMATE.exe` |
| 압축 파일 | `dist/r7-d1-final/CHECKMATE_v0.9.0_BETA_Windows_x64.zip` |
| 압축 크기 | 101,589,774바이트 (96.88 MiB) |
| SHA-256 | `9462a1e4bb5618f3a6d26a652d5a868f67e6e564f53adc39152092d3f05f1b17` |
| 체크섬 파일 | ZIP과 같은 위치의 `.zip.sha256` |

ZIP 전체를 풀고 `CHECKMATE\CHECKMATE.exe`를 실행한다. `_internal`은 EXE와 같은 위치에 둔다. 저장 데이터는 기존 `%LOCALAPPDATA%\CHECKMATE`의 `save.json`, `save.bak` 및 손상 복구 사본을 사용한다. 조작 및 문제 해결은 번들의 `README.txt`를 참조한다.

EXE의 PE 헤더는 Windows GUI x64이며 파일 버전은 `0.9.0.0`, 제품 버전은 `0.9.0 Beta`다. 기존 타이틀 로고에서 만든 아이콘 리소스를 확인했다. 번들은 Python 3.13.7, Pico2D 1.5.1, PySDL2, SDL2 2.32.10 계열 DLL과 실제 게임 데이터 223개를 포함한다. 여기에 스테이지 JSON, 정식 및 폴백 화면에 사용되는 이미지와 아틀라스, 106개 오디오 파일이 포함된다. Windows UCRT와 시스템 폰트는 Windows 측 경로를 사용한다. 크레딧 이름은 `%WINDIR%\Fonts\malgun.ttf`를 읽는다.

`README.txt`, `LICENSES.txt`, `CHANGELOG.txt`와 라이선스 원문, 아트·AI·음원 출처를 동봉했다. 런타임 파일 SHA와 ZIP 전체 CRC를 검사했다. ZIP 목록과 EXE 내장 모듈을 읽어 개발용 소스·테스트·QA 프로그램·기획 자료·개인 저장 데이터의 제외를 확인했다. EXE는 코드 서명이 없는 로컬 검수 후보다.

## 재빌드

Windows x64 CPython 3.13.7을 설치하고 저장소 루트에서 다음을 실행한다.

```powershell
py -3.13 -m venv build/r7-d1-venv
& build/r7-d1-venv/Scripts/python.exe -m pip install -r release/windows/requirements-build.txt
& build/r7-d1-venv/Scripts/python.exe release/windows/build_beta.py --output dist/r7-d1
Get-FileHash dist/r7-d1/CHECKMATE_v0.9.0_BETA_Windows_x64.zip -Algorithm SHA256
```

`--output`에는 같은 산출물이 아직 없는 폴더를 사용한다. PyInstaller 6.22.3 설정과 빌드 의존성을 [release/windows](../release/windows)에 기록했다. 동일 PC의 두 빌드에서 ZIP 크기와 SHA-256이 일치했다. `build/`와 `dist/`는 Git 제외 대상이다.

## 검증

| 환경 | 결과 |
| --- | --- |
| 소스 unittest | 모듈을 네 그룹으로 나눠 416 + 467 + 383 + 433 = **1,699개 통과**. 실패·오류·skip 0 |
| 데이터 및 에셋 | 25스테이지 스폰·기물·보스 데이터 검사, 등록된 아트 카탈로그 해시 검사, 223개 패키지 데이터 원본 SHA 일치 |
| 개발 PC, ZIP에서 꺼낸 `CHECKMATE.exe` | 한글 경로에서 압축을 풀고 별도 작업 폴더와 임시 사용자 프로필로 실행했다. 정식 타이틀 렌더링, Windows 오디오 재생 신호, NEW GAME의 Chapter 1 체크포인트, 창 시작과 백업 설정에 따른 전체 화면 시작, 손상된 1차 저장의 복구와 정상 종료를 확인했다. |
| 개발 PC, 별도 `CHECKMATE-QA.exe` | Direct3D11에서 25스테이지·보스 5전, 엔딩, 정식 크레딧, 재도전 및 저장을 자동 검증했다. 캠페인 기록과 화면 9장 해시를 담은 manifest가 R7-C4-B 기준 파일과 바이트 단위로 일치했다. 박·건 모두 서로 다른 한글 글리프로 렌더링됐다. |
| 개발 PC, 별도 `CHECKMATE-QA.exe` 오디오 | 포함된 SDL_mixer 후처리 신호로 공용 SFX 35개, 챕터 SFX 40개, BGM 경로 13개를 검사했다. Vorbis 루프 10개를 확인했다. |
| 깨끗한 Windows 11 x64 독립 PC | R7-D2에 남겼다. |

보존한 unittest 그룹별 실행 기록은 416개(104.686초), 467개(104.408초), 383개(124.624초), 433개(263.571초)이며 네 그룹 모두 `OK`였다. [기존 캠페인 기준 manifest](../artifacts/r7_c4b/release-manifest.json)와 동일한 QA manifest의 SHA-256은 `fbcc47f49ebdb14932008853dd8a26d8d7116e56b9c3b513c411d8dd55f72e7b`다.

전체 unittest와 스테이지 데이터 검증은 다음 명령으로 다시 실행할 수 있다.

```powershell
& build/r7-d1-venv/Scripts/python.exe -m unittest discover -s tests -v
& build/r7-d1-venv/Scripts/python.exe validate_stage_data.py
& build/r7-d1-venv/Scripts/python.exe tools/audit_art_baseline.py
```

패키징된 캠페인 자동 검증은 배포용과 동일한 런타임 데이터 및 DLL 구성에서 별도 QA 진입점으로 실행한다.

```powershell
& build/r7-d1-venv/Scripts/python.exe release/windows/build_beta.py --qa --output build/r7-d1-qa
& build/r7-d1-qa/CHECKMATE-QA/CHECKMATE-QA.exe build/r7-d1-campaign --baseline artifacts/r7_c4b/release-manifest.json
```

로컬 검증 기록은 `build/r7-d1-evidence/`에 있다. `production-title.png`는 배포 EXE 타이틀이고 `frozen-final/credits.png`는 별도 QA EXE 크레딧이다. 배포 EXE에서 Windows 입력 포커스가 끊겨 전투 화면 캡처와 F11 왕복을 자동 검증하지 못했다. F11 왕복, 실제 조작과 청취, 독립 PC의 런타임 의존성·기본 폰트·SmartScreen은 R7-D2에 남긴다.

사용자가 R7-D1 배포 후보의 제작 결과를 기술 승인했다. 미검증 실기 항목은 검수 대기이며, 공개 배포는 R7-D2 완료까지 보류한다.
