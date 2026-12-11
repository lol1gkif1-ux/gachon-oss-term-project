# 영상 속 상자가 가상 공을 미는 데모

한 영상에서 선택한 상자를 분할하고, 프레임별 위치를 추정해 가상 공에 충돌 반응을 준 뒤 영상 위에 합성하는 오픈소스 SW 텀프로젝트입니다. **이번 제출 목표는 저장소에 포함된 160×120, 10fps, 4프레임 영상 하나에서 이 흐름이 재현되는 것**입니다. 상자는 오른쪽으로만 움직이고 카메라와 상자 방향은 고정합니다. 모듈별 구현은 이슈 #1~#4에서 진행합니다.

## 조원 한 명당 프롬프트 한 번

비공개 저장소에 쓰기 권한이 있는 본인 GitHub 계정을 코딩 에이전트에 연결하고, 아래의 이름을 본인 이름으로 바꿔 보내세요.

```text
https://github.com/lol1gkif1-ux/gachon-oss-term-project
김병규
```

에이전트는 [시작 지침](AGENTS.md)과 [등록표](team.json)로 담당 카드를 찾습니다. **담당 모듈 1개 구현 → 제공된 예제로 검증 → 본인 계정으로 커밋·푸시 → 리뷰 가능한 PR 1개**까지 같은 요청에서 진행합니다. 조원들은 어떤 순서로 시작해도 됩니다.

| 담당자 | 한 번에 끝낼 작업 | 개인 검증 명령 |
| --- | --- | --- |
| [김지현 · #1](docs/tasks/jihyun.md) | 첫 사각형에서 선택한 주황 상자를 색으로 분할해 마스크 4장 저장 | `python tools/demo.py segment --out runs/segment` |
| [윤재상 · #2](docs/tasks/jaesang.md) | 제공한 COLMAP 텍스트 형식의 카메라와 마스크 중심으로 상자의 가로 위치 4개 계산 | `python tools/demo.py pose --out runs/pose` |
| [김병규 · #3](docs/tasks/byeonggyu.md) | 상자와 공이 닿으면 공을 밀고, 비껴가면 제자리에 두는 충돌 계산 | `python tools/demo.py physics --out runs/physics` |
| [박찬우 · #4](docs/tasks/chanu.md) | 공을 원으로 그리고 상자 앞뒤 가림을 적용해 AVI와 미리보기 저장 | `python tools/demo.py composite --out runs/composite` |

## 설치와 실행

저장소 루트의 Python 3.11 환경에서 `python -m pip install -r requirements-demo.txt`로 NumPy와 OpenCV를 설치합니다. 각자 작성한 모듈은 위 표의 명령으로 실행합니다. 재실행할 때는 새 출력 폴더를 지정합니다. [버전 목록](requirements-demo.txt) · [입력 영상 및 예제 데이터](examples/contract/README.md)

네 모듈이 모이면 아래 명령이 입력 AVI에서 시작해 실제 단계별 출력을 이어 줍니다. 결과는 `runs/team/composite.avi`와 네 장면을 모은 `runs/team/preview.png`입니다. GitHub Actions도 병합된 모듈을 검사하고, 네 개가 모두 있는 실행에서 통합 결과를 아티팩트로 제공합니다. [데모 워크플로](.github/workflows/demo.yml)

```sh
python tools/demo.py all --out runs/team
```

개별 합성에서 앞뒤 가림을 검사한 이미지와, 네 모듈을 연결해 만든 충돌 데모의 실행 기록을 확인할 수 있습니다. [예제의 가림 기준](examples/contract/README.md) · [통합 데모 실행 기록](https://github.com/lol1gkif1-ux/gachon-oss-term-project/actions/workflows/demo.yml)

<!-- #4: 이 위치에 개인 합성 검증에서 만든 docs/demo-preview.png를 '예제 궤적의 앞뒤 가림'으로 표시 -->

**카메라 데이터의 출처**는 예제 장면의 알려진 고정 자세입니다. 이를 COLMAP 파일 형식으로 저장해 읽으며, 실영상에서 COLMAP을 돌려 복원하는 것은 확장 목표입니다. 팀은 실제 촬영·모델 학습·마커 교정 없이 공통 입력으로 제출용 데모를 완성합니다. [입출력과 알고리즘](docs/pipeline.md) · [COLMAP 파일 형식](https://colmap.github.io/format.html)

GitHub 리뷰와 병합은 [팀 작업 매뉴얼](docs/workflow.md), 마감과 개인별 ZIP 제출은 [제출 안내](docs/submission.md)를 따릅니다.
