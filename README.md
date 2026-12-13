# 영상 속 상자가 가상 공을 미는 데모

한 영상에서 선택한 상자를 분할하고, 프레임별 위치를 추정해 가상 공에 충돌 반응을 준 뒤 영상 위에 합성하는 오픈소스 SW 텀프로젝트입니다. **이번 제출 목표는 저장소에 포함된 160×120, 10fps, 4프레임 영상 하나에서 이 흐름이 재현되는 것**입니다. 상자는 오른쪽으로만 움직이고 카메라와 상자 방향은 고정합니다. 김지현·윤재상·박찬우 세 명이 각각 이슈 #1, #2, #4를 맡습니다.

## 조원 한 명당 프롬프트 한 번

처음 한 번, 조원은 본인 GitHub 계정으로 저장소 협업자 초대를 수락하고 에이전트의 작업 환경에서 GitHub CLI(`gh`)에 같은 계정으로 로그인하세요. 이미 로그인했다면 `gh auth status`로 확인할 수 있습니다. 이후 아래 두 줄에서 이름만 바꿔 에이전트에 보내세요.

```text
https://github.com/lol1gkif1-ux/gachon-oss-term-project
김지현
```

에이전트는 담당 모듈을 구현한 뒤 `python tools/publish.py 김지현`처럼 본인 이름으로 게시 명령을 실행합니다. 이 명령이 개인 검증을 실행하고 통과한 변경을 **본인 계정으로 커밋 → 담당 브랜치에 푸시 → PR 생성 또는 기존 PR에 반영**합니다. 에이전트가 CI 결과와 PR 링크까지 확인해 알려줍니다. [시작 지침](AGENTS.md) · [팀원 등록표](team.json)

| 담당자 | 한 번에 끝낼 작업 | 개인 검증 명령 |
| --- | --- | --- |
| [김지현 · #1](docs/tasks/jihyun.md) | 첫 사각형에서 선택한 주황 상자를 색으로 분할해 마스크 4장 저장 | `python tools/demo.py segment --out runs/segment` |
| [윤재상 · #2](docs/tasks/jaesang.md) | COLMAP 카메라와 마스크로 상자의 가로 위치를 구하고 그 궤적으로 공과의 접촉·이동 계산 | `python tools/demo.py pose --out runs/pose` |
| [박찬우 · #4](docs/tasks/chanu.md) | 공을 원으로 그리고 상자 앞뒤 가림을 적용해 AVI와 미리보기 저장 | `python tools/demo.py composite --out runs/composite` |

## 설치와 실행

저장소 루트의 Python 3.11 환경에서 `python -m pip install -r requirements-demo.txt`로 NumPy와 OpenCV를 설치합니다. 각자 작성한 모듈은 위 표의 명령으로 실행합니다. 재실행할 때는 새 출력 폴더를 지정합니다. [버전 목록](requirements-demo.txt) · [입력 영상 및 예제 데이터](examples/contract/README.md)

세 모듈이 모이면 아래 명령이 입력 AVI에서 시작해 실제 단계별 출력을 이어 줍니다. 결과는 `runs/team/composite.avi`와 네 장면을 모은 `runs/team/preview.png`입니다. GitHub Actions도 병합된 모듈을 검사하고, 세 개가 모두 있는 실행에서 통합 결과를 아티팩트로 제공합니다. [데모 워크플로](.github/workflows/demo.yml)

```sh
python tools/demo.py all --out runs/team
```

## 예제 궤적의 앞뒤 가림

![예제 궤적의 앞뒤 가림](docs/demo-preview.png)

위쪽 두 장부터 왼쪽에서 오른쪽으로 읽습니다. 미리 정한 궤적을 따라 청록색 공이 상자 앞에 있는 1·3번째 장면에서는 공이 보이고, 뒤로 이동한 2·4번째 장면에서는 상자에 가려집니다. 세 모듈을 연결하면 위치 모듈이 계산한 충돌 궤적을 같은 방식으로 그립니다. [예제의 가림 기준](examples/contract/README.md) · [통합 데모 실행 기록](https://github.com/lol1gkif1-ux/gachon-oss-term-project/actions/workflows/demo.yml)

**카메라 데이터의 출처**는 예제 장면의 알려진 고정 자세입니다. 이를 COLMAP 파일 형식으로 저장해 읽으며, 실영상에서 COLMAP을 돌려 복원하는 것은 확장 목표입니다. 팀은 실제 촬영·모델 학습·마커 교정 없이 공통 입력으로 제출용 데모를 완성합니다. [입출력과 알고리즘](docs/pipeline.md) · [COLMAP 파일 형식](https://colmap.github.io/format.html)

GitHub 리뷰와 병합은 [팀 작업 매뉴얼](docs/workflow.md), 마감과 개인별 ZIP 제출은 [제출 안내](docs/submission.md)를 따릅니다.
