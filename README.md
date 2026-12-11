# 단일 영상의 강체 추적과 3D 물리 합성

한 편의 영상에서 사용자가 선택한 물체의 윤곽과 움직임을 추적합니다. 그 움직임을 3D 충돌체에 옮겨 가상 물체가 반응하게 하고, 카메라 시점과 가림을 맞춰 영상에 합성하는 가천대학교 오픈소스 SW 텀프로젝트입니다.

**첫 데모 목표**는 책상 위의 실제 상자가 가상 공을 미는 3~5초 장면입니다. 상자가 비껴가면 공이 그대로 있고, 부딪히면 경로가 바뀌며, 공이 상자 뒤로 갈 때는 가려져야 합니다. `v0.2.0`에는 구현할 모듈의 입출력 명세와 팀원들이 병렬로 사용할 합성 예제 데이터가 있습니다. 아래의 실행 명령은 각 모듈이 제공할 인터페이스입니다.

## 이름으로 작업 시작

저장소 접근 권한이 연결된 에이전트에 아래 두 줄을 전달하세요.

```text
https://github.com/lol1gkif1-ux/gachon-oss-term-project
김병규
```

에이전트는 [시작 지침](AGENTS.md)과 [팀원 등록표](team.json)에서 이름을 찾고, 담당 이슈와 브랜치를 확인한 뒤 작업 카드에 따라 구현·검증하고 PR을 올립니다.

| 담당자 | 담당 단계 | 다음 단계에 넘길 결과 | 작업 카드 | 이슈 |
| --- | --- | --- | --- | --- |
| 김지현 | 영상 입력, 객체 선택·분할 | 프레임, 객체 마스크, 프레임 목록 | [분할](docs/tasks/jihyun.md) | [#1](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/1) |
| 윤재상 | COLMAP 카메라 복원, 강체 포즈 추정 | 미터 단위 카메라·상자 자세 시계열 | [포즈](docs/tasks/jaesang.md) | [#2](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/2) |
| 김병규 | 충돌체 애니메이션, 가상 공 물리 | 공의 3D 궤적과 프레임별 접촉 기록 | [물리](docs/tasks/byeonggyu.md) | [#3](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/3) |
| 박찬우 | 3D 렌더, 가림 합성, 통합 | 합성 MP4, 비교 데모와 재현 명령 | [합성](docs/tasks/chanu.md) | [#4](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/4) |

촬영 조건, 공통 좌표계, 파일 필드와 단계별 명령은 [파이프라인 명세](docs/pipeline.md)에 있습니다. [합성 예제](examples/contract/README.md)로 좌표와 가림을 확인할 수 있습니다. 실제 촬영 검증 후 여기에 실행 화면, 설치·실행 명령, 검증한 버전과 출처를 기록합니다.

팀 운영과 개인별 제출은 [Git 작업 매뉴얼](docs/workflow.md)과 [제출 안내](docs/submission.md)를 따릅니다.
