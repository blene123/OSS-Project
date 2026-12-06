# 신호를 보내라 · SIGNAL ISLAND

폭풍 뒤의 섬에서 기록을 찾아 탐험하고, 퍼즐을 풀어 구조 신호를 보내는 Python 2D 게임입니다.

**5개 지역 · 필수 퍼즐 5종 + 선택 퍼즐 1종 · 기록 6개 · 기억 4개 · 엔딩 2종**

![시작 화면](previews/title.png)

## 실행

### 이미 pygame-ce를 설치한 VS Code 환경

1. 압축을 전부 풉니다. main.py와 signal_island 폴더를 같은 위치에 두세요.
2. VS Code에서 이 폴더를 엽니다.
3. 이전에 게임을 실행했던 .venv의 Python 인터프리터를 선택합니다.
4. **이 폴더의 main.py**를 실행합니다.

Windows에서는 run_windows.bat로도 실행할 수 있습니다. 현재 폴더, 한 단계 위, 두 단계 위의 .venv를 순서대로 확인합니다. 가상환경을 찾지 못하면 PATH의 python을 사용합니다.

기존 main_maps.py는 이전 단계의 프로토타입입니다. 이번 버전의 시작 파일은 main.py입니다.

### 새 환경

Python 3.10 이상과 pygame-ce 2.5.8을 사용합니다. 검증 환경은 Python 3.12.14입니다.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
~~~

macOS / Linux:

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
~~~

pygame-ce를 설치하지만 코드에서는 import pygame을 사용합니다. 그림·음원 파일 다운로드나 네트워크 연결 없이 실행합니다. 한글은 Windows의 맑은 고딕, macOS의 Apple SD Gothic Neo, Linux의 Noto Sans CJK 계열 시스템 글꼴을 사용합니다.

## 게임

| 지역 | 탐험과 목표 |
|---|---|
| 조난자의 해변 | 나무와 돌을 모아 작업대와 곡괭이를 제작하고 첫 기록을 발견 |
| 나침반의 숲 | 방향 단서를 해독하고 네 나침반 정렬, 다리 복구 |
| 두 개의 무게 | 두 상자를 각각의 발판에 올려 광석 방 개방 |
| 잠든 중계소 | 전선 회전으로 전원 복구, 증폭기 회수, 선택 등불 퍼즐 |
| 마지막 불빛 | 스위치 순서를 맞추고 송신기 수리, 세 자리 주파수 해독 |

필수 목표를 달성하면 구조 엔딩을 볼 수 있습니다. 연구원들이 남긴 **기억 4개**를 모두 찾으면 엔딩 문장이 달라집니다. 엔딩 뒤에도 섬을 탐험하고 신호기에서 엔딩을 다시 볼 수 있습니다.

플레이 분량은 **첫 탐험 약 20분을 목표로 설계**했습니다. 실제 사람의 초회 플레이 시간은 아직 측정하지 않았으며, 퍼즐 경험과 힌트 사용에 따라 달라집니다. 기다리는 시간으로 분량을 늘리는 장치는 없습니다.

![폐광](previews/mine.png)

## 조작

| 입력 | 기능 |
|---|---|
| 방향키 / WASD | 이동, 상자 밀기 |
| E | 가까운 물체 조사·채집·스위치·제작·지역 이동 |
| C | 해변 작업대 수리 |
| F | 작업대 가까이에서 곡괭이 제작 |
| R | 폐광 상자·문 초기화 / 신호기 가까이에서 수리 |
| J | 발견한 기록과 기억 다시 읽기 |
| M | 섬 지도 |
| H | 현재 퍼즐의 단계별 힌트 |
| Esc | 일시정지 / 열린 창 닫기 |
| F5 | 수동 저장 |
| F10 | 효과음 켜기·끄기 |

배전반과 등불 퍼즐은 **방향키 + Space** 또는 **마우스 클릭**으로 조작합니다. 주파수는 좌우로 자리를 고르고 위아래로 숫자를 바꾼 뒤 Enter로 전송합니다.

퍼즐을 틀려도 재료를 잃지 않습니다. 폐광에서 R을 누르면 상자·문과 플레이어 위치만 초기화되고, 채집한 물건은 유지됩니다.

## 저장과 이어하기

- 지역 이동과 주요 행동, 15초 간격, 일시정지와 창 종료 시 자동 저장합니다.
- 시작 화면의 **계속하기**로 이어갑니다.
- 상자 위치, 나침반 방향, 미완성 전선·등불, 스위치 진행도, 수첩, 가방을 함께 저장합니다.
- 정상인 이전 저장본을 백업하고 임시 파일을 완성한 뒤 교체합니다.
- 저장 파일이 손상되면 이전 정상 저장본을 시도합니다. 두 파일을 모두 읽을 수 없으면 새 여정을 시작할 수 있습니다.

| 운영체제 | 기본 저장 위치 |
|---|---|
| Windows | %LOCALAPPDATA%\SignalIsland\save.json |
| Linux / macOS | $XDG_DATA_HOME/signal-island/save.json 또는 ~/.local/share/signal-island/save.json |

SIGNAL_ISLAND_SAVE_DIR 환경 변수로 저장 폴더를 바꿀 수 있습니다. 자동 테스트는 임시 폴더를 사용하므로 플레이 저장본을 건드리지 않습니다.

## 프로젝트 구조

| 파일 | 역할 |
|---|---|
| main.py | 게임 실행, 기본 실행 검사 |
| signal_island/config.py | 해상도·속도·색상·제작 비용 |
| signal_island/content.py | 맵 배치·이야기·단서·퍼즐 초기값 |
| signal_island/logic.py | 이동·충돌·채집·제작·퍼즐·진행 상태 |
| signal_island/persistence.py | JSON 저장·검증·복구 |
| signal_island/app.py | 화면 상태 전환·입력·메뉴 |
| signal_island/art.py | 도형으로 그리는 배경과 캐릭터 |
| signal_island/ui.py | 한글 글꼴·줄바꿈·버튼 |
| signal_island/audio.py | 효과음 합성 |
| tests/test_game.py | 자동 검증과 전체 클리어 경로 |

## 검증

~~~bash
python -m unittest discover -v
python main.py --smoke-test
~~~

37개 테스트로 다음을 확인했습니다.

- 실제 이동 경로를 통한 전체 탐험, 필수·선택 퍼즐, 모든 기록·기억 수집과 엔딩
- 닫힌 방의 우회 차단, 벽·화면 끝·상자 사이의 충돌
- 제작·채집 중복 방지, 재료 부족, 잘못된 순서와 주파수
- 맵 이동 시 진행 유지, 폐광 초기화, 저장 복원과 손상된 저장본 처리
- 대각선 속도 보정, 일시정지, 창 크기 변경, 메뉴 입력과 화면 생성

검증 환경은 **Linux / Python 3.12.14 / pygame-ce 2.5.8 / SDL dummy**입니다. 실제 Windows 노트북의 음향·배율·글꼴과 사람의 초회 플레이 시간은 [플레이테스트](docs/PLAYTEST.md)에 따라 마지막으로 확인하세요.

## 설명과 발표 자료

- [코드 읽는 순서와 수정 안내](docs/CODE_GUIDE.md)
- [전체 공략 — 스포일러 포함](docs/WALKTHROUGH.md)
- [발표·시연 구성](docs/PRESENTATION.md)
- [검증 기록과 플레이테스트](docs/PLAYTEST.md)
- [개발 과정과 AI 협업 기록](docs/DEVELOPMENT.md)
- [오픈소스 및 자료 출처](THIRD_PARTY.md)

## 라이선스

프로젝트 소스는 [MIT License](LICENSE)입니다. pygame-ce는 별도의 LGPL v2.1 라이선스를 사용하며, 이 저장소에는 pygame-ce 바이너리나 시스템 글꼴을 포함하지 않습니다.
