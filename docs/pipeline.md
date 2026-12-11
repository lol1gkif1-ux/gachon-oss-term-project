# 4프레임 데모의 구현 범위

고정 카메라로 본 주황 상자가 탁자 위에서 +X 방향으로 움직인다. 가상 공은 상자가 닿으면 앞으로 밀리고, 상자 경로에서 옆으로 옮기면 움직이지 않는다. 프레임별 상자 이동량을 3D 좌표로 기록하고 공과 상자의 앞뒤 관계를 색이 있는 원으로 표현하면 이번 데모가 완성된다.

## 바로 사용할 입력

[예제 폴더](../examples/contract/README.md)에는 MJPEG 영상, 같은 시점의 무손실 RGB·마스크, COLMAP 텍스트 카메라, 참조 자세와 가림 확인용 공 위치가 들어 있다. [장면 설정](scene.example.json)의 고정 카메라와 상자 크기·공 시작 위치를 사용한다. COLMAP 파일은 알려진 합성 카메라를 기록한 예시다. 새 촬영·캘리브레이션·SfM·6자유도 추정·범용 물리 엔진은 후속 확장으로 둔다.

## 세 명의 담당 모듈

실행기가 아래 인터페이스로 각 모듈을 호출한다. 실행 기준은 저장소 루트이고 RUN은 이번 실행 전용 디렉터리다. 생성하는 JSON은 참조 파일과 필드·단위·배열 순서를 맞춘다.

| 단계 | 모듈과 입력 | RUN에 쓰는 결과 | 개인 완료 기준 |
| --- | --- | --- | --- |
| 김지현 · 분할 | `src.segment.extract --video VIDEO --bbox X Y W H --scene SCENE --run RUN` | `frames/`, `masks/`, `sequence.json` | 지정한 물체를 따르는 이진 마스크 4장, 각 프레임의 참조 마스크 대비 IoU ≥ 0.75 |
| 윤재상 · 위치와 접촉 | `src.pose.estimate --run RUN --scene SCENE` | `motion.json`, `simulation.json` | 마스크로 추정한 x가 순서대로 증가하고 프레임별 오차 ≤ 0.05 m. 기본 공은 상자에 닿아 +X로 이동하며, y=0.7 m인 대조군은 무접촉·수평 위치 유지 |
| 박찬우 · 합성 | `src.composite.render --run RUN --scene SCENE` | `rendered/000000.png` 등 4장, `composite.avi`, `preview.png` | 참조 궤적에서 지정 픽셀이 앞·뒤·앞·뒤 순서로 보임. 영상은 입력과 같은 160×120, 10fps, 4프레임 |

모듈 직접 호출은 `python -m 모듈명` 형식이다. 일반 작업에서는 [README의 개인 검증 명령](../README.md)을 사용한다. 실행기는 앞 단계의 참조 입력을 새 작업 폴더에 마련한다. 개인 `pose` 검사에서는 공의 초기 y를 바꿔 같은 모듈로 밀기와 비껴가기 두 사례를 확인한다. 통합 모드에서는 입력 영상부터 세 모듈을 순서대로 호출한다. 개인 합성 검사는 가림용 참조 궤적을 사용하고, 통합 합성은 위치 모듈이 계산한 공 궤적을 사용한다.

## 데이터 약속

- 세 JSON의 `frames`는 같은 순서의 정수 `frame_id` 0~3을 쓴다. `sequence.json`에는 크기·FPS·프레임 수를 두고, 각 행에 `t_s, image, mask, mask_valid`를 쓴다. 파일 경로는 RUN 기준 상대 경로다. 마스크 PNG는 단일 채널 8비트이고 객체=255, 배경=0이다.
- `motion.json` 최상위에 `K, box_size_m`, 각 행에 `T_camera_from_world, T_world_from_object, camera_valid, object_valid, camera_source, object_source`를 둔다. 4×4 행렬은 행 단위 중첩 배열이며 열벡터에 곱한다. 우수 월드의 z=0이 탁자, 길이는 m다. 객체 원점은 상자 중심이다. y=0, z=상자 높이/2, 회전은 항등으로 고정하고 마스크에서 x만 추정한다. 데이터의 출처는 각각 `colmap_text_synthetic`, `mask_plane_x`로 기록한다.
- `scene.colmap_dir`는 저장소 루트 기준의 텍스트 모델 경로다. 이미지 이름으로 프레임을 연결한다. COLMAP 카메라는 월드→카메라 변환이며 카메라에서 +Z가 전방이다. 내부 파라미터의 주점에서 각각 0.5픽셀을 빼면 예제의 OpenCV 픽셀 중심 기준이 된다. [COLMAP 파일 규격](https://colmap.github.io/format.html) · [픽셀 좌표 규약](https://colmap.github.io/database.html)
- `simulation.json`은 `ball_radius_m`와 각 행의 `ball_center_world_m, valid, contact`를 기록한다. contact는 해당 구간의 상자–공 접촉이다. 공의 초기 위치와 반지름은 장면 설정을 사용한다. 충돌은 탁자 평면에서 상자의 앞면과 공의 간격으로 계산한다.
- 합성은 공을 투영한 원을 그리고 마스크 내부에서 공과 상자 중심의 카메라 깊이를 비교한다. 무효 프레임은 원본을 내보내 영상 길이를 맞춘다. 미리보기는 네 장을 2×2로 배치한 320×240 PNG다.

개인 PR의 합격 기준은 자기 카드의 기본 예제를 끝까지 실행한 결과다. 세 모듈이 병합되면 같은 명령 집합으로 통합 AVI와 미리보기를 만든다. [팀 Git 절차](workflow.md) · [제출 형식·마감](submission.md)
