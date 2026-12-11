# 윤재상 · 상자 위치 추정과 공의 접촉

[이슈 #2](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/2) · 브랜치 `task/jaesang-colmap-pose` · 담당 파일 `src/pose/estimate.py`

**한 번에 끝낼 작업**은 제공된 카메라와 마스크로 상자의 x를 추정하고, 같은 프레임 루프에서 상자가 미는 공의 x를 갱신하는 것이다. 카메라 입력은 합성 장면의 알려진 자세를 COLMAP 텍스트 형식으로 기록한 파일이다. [공통 실행 명세](../pipeline.md) · [예제 입력](../../examples/contract/README.md)

1. `python -m src.pose.estimate --run RUN --scene SCENE`을 구현한다. 저장소 루트 기준 `scene.colmap_dir`의 `cameras.txt`에서 PINHOLE 내부 파라미터를 읽고 픽셀 중심 규약에 맞게 cx, cy에서 0.5씩 뺀다. `images.txt`의 이미지 이름을 프레임 파일명과 연결한다. 쿼터니언 순서는 W, X, Y, Z이고 회전·이동은 월드→카메라다. [COLMAP 출력 형식](https://colmap.github.io/format.html#images-txt)
2. 상자의 월드 좌표는 y=0, z=상자 높이/2, 회전은 항등으로 둔다. 마스크의 좌우 끝 픽셀의 중간 u로 x를 추정한다. 제공된 카메라에서는 월드 X축을 따라 카메라 깊이가 일정하다. 따라서 (0, 0, z), (1, 0, z)를 투영한 u₀, u₁에서 `x = (u - u₀) / (u₁ - u₀)`로 구할 수 있다.
3. `motion.json`을 [공통 형식](../../examples/contract/motion.json)에 맞춰 쓴다. `camera_source`는 `colmap_text_synthetic`, 유효한 `object_source`는 `mask_plane_x`로 남긴다. 빈 마스크에서는 객체 유효성을 false, 객체 변환을 null로 둔다. 모듈의 입력은 설정·카메라·마스크·프레임 목록이다.

4. 공의 초기 중심과 반지름은 SCENE에서 읽는다. 첫 프레임은 초기 위치로 둔다. 이후 상자의 +X 앞면이 전진하며 공의 왼쪽 가장자리에 닿거나 통과하고 옆 방향 범위도 겹치면, 공 중심 x를 앞면 x + 반지름으로 옮기고 `contact=true`를 기록한다. 그 밖에는 공의 위치를 유지하고 `contact=false`를 기록한다. 같은 호출에서 프레임별 공 중심·유효성·접촉을 `simulation.json`에 쓴다. [공 궤적 파일 형식](../../examples/contract/simulation.json)

**완료 검사** — 새 경로 또는 빈 폴더를 지정해 아래 명령을 한 번 실행한다. 검증기는 제공된 마스크에서 추정한 x가 네 프레임에서 증가하고 참조값과의 오차가 각각 0.05 m 이내인지 검사한다. 기본 공은 접촉 후 +X로 밀려야 하고, 초기 y만 0.7 m로 옮긴 공은 접촉 없이 제자리에 있어야 한다.

```sh
python tools/demo.py pose --out runs/pose
```

구현 후 에이전트가 `python tools/publish.py 윤재상`을 실행해 개인 검증, 본인 커밋, 담당 브랜치 푸시, #2에 연결된 PR 게시를 마친다. CI 통과를 확인하고 위치 추정·접촉·비접촉 검사 결과와 PR 링크를 조원에게 전달한다.
