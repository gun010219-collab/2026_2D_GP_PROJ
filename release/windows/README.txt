CHECKMATE v0.9.0 Beta
제작 박건 · Windows 11 x64

실행
1. ZIP 전체를 일반 폴더에 풉니다.
2. CHECKMATE 폴더 안의 CHECKMATE.exe를 실행합니다.
3. CHECKMATE.exe와 같은 위치의 _internal 폴더를 함께 둡니다.
Windows 11 x64에서 별도 Python, Pico2D, SDL 설치 없이 실행하는 빌드입니다.
제목 화면에서 NEW GAME으로 시작합니다. CONTINUE는 저장된 챕터의 시작점에서 재개합니다.

조작
방향키                 이동 및 메뉴 선택
Enter                  메뉴 선택
왼쪽 Ctrl              공격
왼쪽 Alt               패링
1 / 2 / 3 또는 클릭    강화 선택
R                      패배 후 현재 챕터 재시작 / 클리어한 보스 재도전
N                      챕터 1~4 보스 클리어 후 다음 챕터
F11                    창 모드 / 전체화면
Esc                    설정 닫기 / 전투 중 타이틀 복귀 / 타이틀에서 종료
마우스                 메뉴 및 SETTINGS 조작

저장
%LOCALAPPDATA%\CHECKMATE\save.json에 챕터 체크포인트와 설정을 보관합니다.
유효한 이전 저장은 같은 폴더의 save.bak에 보관됩니다. 손상 저장을 교체할
때는 같은 폴더에 save-recovery-*.json이 남을 수 있습니다. 새 베타를
풀어도 이 폴더를 계속 사용합니다. 삭제 또는 이동 전에 저장 폴더를 복사해 두세요.

문제 해결
- 실행이 안 되면 ZIP 전체를 다시 풀고 _internal이 있는지 확인하세요.
- 작동 중인 게임은 한 번에 한 창만 실행하세요.
- 소리가 없으면 Windows 출력 장치와 SETTINGS의 BGM/SFX 및 MUTE를 확인하세요.
- 조작을 받지 않으면 게임 창을 클릭하세요. 전체화면 전환은 F11입니다.
- 크레딧의 한글에는 Windows 기본 맑은 고딕(malgun.ttf)이 필요합니다.
- 다운로드가 손상됐는지 확인하려면 ZIP의 SHA-256을 함께 제공한 값과 비교하세요.
- 계속 문제가 생기면 오류 화면, Windows 버전, 실행 위치와 재현 단계를 기록하세요.

에셋 및 라이브러리 고지는 LICENSES.txt와 LICENSES 폴더를 확인하세요.
