# 영상 속 상자가 가상 공을 미는 데모

영상에서 지정한 주황색 상자를 추적하고, 상자가 가상의 공을 밀면 그 움직임을 원본 영상 위에 합성합니다. 첫 프레임에서 상자를 사각형으로 지정하면 이후 프레임의 위치와 공의 이동을 자동으로 계산합니다.

## 통합 결과

<img src="docs/team-preview.png" width="480" alt="왼쪽 위부터 시간순으로 주황 상자가 청록색 공에 닿아 오른쪽으로 미는 네 장면">

[입력 영상](examples/contract/clip.avi) · [합성 영상](docs/team-composite.avi) · [통합 검증 기록](https://github.com/lol1gkif1-ux/gachon-oss-term-project/actions/runs/49075471159)

왼쪽 위부터 오른쪽으로 읽습니다. 두 번째 장면부터 상자가 청록색 공에 닿아 오른쪽으로 밉니다. 공은 상자 옆면을 따라 이동하면서 일부가 가려집니다. 같은 상자 경로에서 공의 시작 위치만 옆으로 0.7 m 옮기면 공은 그대로 있습니다.

| 공의 x 좌표 (m) | 1장면 | 2장면 | 3장면 | 4장면 |
| --- | ---: | ---: | ---: | ---: |
| 상자가 지나는 경로 | 0.270 | 0.274 | 0.423 | 0.579 |
| 경로 밖 | 0.270 | 0.270 | 0.270 | 0.270 |

## 설치와 실행

Python 3.11 환경에서 아래 명령을 실행합니다. [의존성 파일](requirements-demo.txt)은 NumPy 1.26.4와 opencv-python-headless 4.11.0.86을 설치합니다. 영상과 카메라 데이터는 저장소에 포함되어 있습니다.

```sh
git clone https://github.com/lol1gkif1-ux/gachon-oss-term-project.git
cd gachon-oss-term-project
python -m pip install -r requirements-demo.txt
python tools/demo.py all --out runs/team
```

`runs/team/composite.avi`에서 합성 영상(160×120, 10 fps, 4프레임)을, `runs/team/preview.png`에서 네 장면을 확인할 수 있습니다. `motion.json`에는 카메라와 상자 자세가, `simulation.json`에는 공의 중심 좌표와 접촉 여부가 들어 있습니다. 다시 실행할 때는 `--out`에 새 폴더를 지정합니다.

## 구현과 검증

| 담당자 | 구현 | 개별 검증 명령 |
| --- | --- | --- |
| [김지현 · PR #13](https://github.com/lol1gkif1-ux/gachon-oss-term-project/pull/13) | [객체 분할](src/segment/extract.py) · 선택 영역의 색을 추출하고 연결된 영역을 추적해 마스크 생성 | `python tools/demo.py segment --out runs/segment` |
| [윤재상(조장) · PR #14](https://github.com/lol1gkif1-ux/gachon-oss-term-project/pull/14) | [위치 추정과 접촉 계산](src/pose/estimate.py) · 마스크와 투영한 상자 모서리를 맞춰 위치를 구하고 공의 이동 계산 | `python tools/demo.py pose --out runs/pose` |
| [박찬우 · PR #11](https://github.com/lol1gkif1-ux/gachon-oss-term-project/pull/11) | [합성](src/composite/render.py) · 3D 공을 영상에 투영하고 마스크 안에서 두 중심의 깊이를 비교해 가림 처리 | `python tools/demo.py composite --out runs/composite` |

### 예제 궤적의 앞뒤 가림

![예제 궤적의 앞뒤 가림](docs/demo-preview.png)

가림만 따로 검사할 때는 미리 지정한 공 궤적을 씁니다. 공이 상자 앞에 있는 1·3번째 장면에서는 보이고, 뒤에 있는 2·4번째 장면에서는 상자에 가려집니다. 위의 통합 결과에서는 실제 마스크에서 추정한 상자 위치를 바탕으로 공의 궤적을 계산합니다.

## 조원별 작업 방식

협업 초대를 수락하고 본인 계정으로 GitHub CLI에 로그인한 뒤, 에이전트에 아래처럼 저장소 주소와 본인 이름을 보냅니다.

```text
https://github.com/lol1gkif1-ux/gachon-oss-term-project
김지현
```

에이전트는 [작업 지침](AGENTS.md)에 따라 담당 카드와 브랜치를 찾습니다. 진행 중인 작업은 개인 검증 후 `python tools/publish.py 김지현`처럼 본인 이름으로 커밋·푸시하고 PR을 엽니다. 이미 병합된 작업은 해당 PR 링크를 반환합니다.

## 범위와 참고 자료

고정 카메라로 만든 합성 영상에서 상자의 가로 이동과 접촉에 의한 밀기를 구현했습니다. 알려진 카메라 자세를 COLMAP 텍스트 형식으로 저장해 읽습니다. 실사 영상에서 카메라를 새로 복원하거나 물체의 회전과 공의 반동을 추정하는 기능은 포함하지 않습니다.

- [입력 영상과 기준 데이터](examples/contract/README.md) · [좌표계와 알고리즘](docs/pipeline.md) · [장면 설정](docs/scene.example.json)
- [COLMAP 카메라 파일 형식](https://colmap.github.io/format.html) · [COLMAP 픽셀 좌표 규약](https://colmap.github.io/database.html) · [OpenCV 색 공간 변환](https://docs.opencv.org/4.x/df/d9d/tutorial_py_colorspaces.html)
- [팀원 등록표](team.json) · [에이전트 작업 지침](AGENTS.md) · [팀 작업 매뉴얼](docs/workflow.md) · [변경 이력](CHANGELOG.md) · [개인별 제출 안내](docs/submission.md)
