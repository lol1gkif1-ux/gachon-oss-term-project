# 한 영상에서 강체 접촉을 합성하는 방법

첫 구현은 평평한 탁자에서 실측 상자 하나가 가상 공 하나를 미는 장면을 대상으로 한다. 출력은 상자의 위치·회전 시계열, 접촉에 반응하는 공의 궤적, 같은 시점의 합성 영상이다. 움직임 데이터는 프레임별 6자유도 강체 변환으로 저장해 모션캡처 트랙처럼 재생한다. 관절·변형체나 마커 없는 임의 객체까지 확장하려면 객체 포즈 추정기를 교체할 수 있다.

## 촬영과 장면 설정

박찬우가 같은 클립과 장면 설정을 팀에 전달한다. 3~5초의 일정 FPS 영상, 초점과 줌이 고정된 카메라, 질감 있는 정적 배경을 사용한다. 탁자 위에는 기준 마커를 고정하고, 움직이는 상자 윗면에는 다른 ID의 마커를 붙인다. 고정 마커가 여러 시점에 보이도록 카메라도 짧게 병진시킨다. 마커 한 변과 상자의 세 변을 실측한다. 인쇄물은 촬영 영상에서 코너 네 개를 읽을 수 있는 크기로 준비한다.

[장면 설정 예시](scene.example.json)는 예제 카메라·상자와 같은 좌표계를 사용하는 JSON이다. 실촬영 값으로 바꿀 항목은 다음과 같다.

- `width`, `height`, `K`, `distortion`은 같은 해상도에서 보정한 카메라 값이다. 왜곡 계수 순서는 OpenCV의 k1, k2, p1, p2, k3이다. 분할 단계에서 동일 K를 출력 내부 파라미터로 사용하고 자르거나 리사이즈하지 않는다. 이후 모든 좌표는 보정된 핀홀 프레임의 픽셀이다.
- `camera_mode`는 실촬영 데모에서 `colmap`, `T_camera_from_world_fixed`는 `null`이다. 명시적으로 보정한 고정 카메라 대조에서만 예시처럼 `fixed`와 실측 행렬을 쓴다.
- `world_marker.corners_world_m`는 검출기가 반환하는 마커 고유 좌상·우상·우하·좌하 순서의 탁자 좌표다. 객체 마커도 같은 코너 순서와 실측 변 길이를 사용한다. 상자 중심이 객체 원점이고 `T_object_from_marker`는 장착된 마커의 점을 상자 좌표로 옮긴다.
- `box_size_m`는 객체 축의 전체 길이 [x, y, z]다. `ball`과 `gravity_mps2`는 같은 월드에서 가상 공의 반지름·질량·속도·초기 위치와 중력을 정한다. 예시의 마커 필드는 실촬영 설정 형식을 보여준다. 합성 예제 PNG에는 마커가 없으며 공의 수기 궤적은 가림 검증용이다.

## 단계별 실행 인터페이스

저장소 루트에서 실행할 **구현 목표 명령**이다. RUN은 한 영상의 출력 폴더이고 SCENE은 해당 영상의 보정·실측 JSON이다. bbox의 네 값은 첫 보정 프레임에서 측정한 x, y, 폭, 높이다. 실촬영 영상의 해상도와 선택 좌표에 맞게 바꾼다.

```sh
python -m src.segment.extract --video clip.mp4 --scene scene.json --bbox 40 20 60 70 --run runs/demo
python -m src.pose.estimate --run runs/demo --scene scene.json
python -m src.physics.simulate --run runs/demo --scene scene.json
python -m src.composite.render --run runs/demo --scene scene.json
```

| 담당 | 읽는 입력 | RUN에 쓰는 결과 |
| --- | --- | --- |
| 김지현 | 영상·장면 설정·사각형 | 보정된 RGB 프레임, 0/255 마스크, `sequence.json` |
| 윤재상 | 프레임·마스크·실측 마커·내부 파라미터 | `motion.json`, 카메라 등록·객체 포즈 검증 기록 |
| 김병규 | `sequence.json`, `motion.json`, 공 초기 조건 | `simulation.json`과 접촉/비접촉 비교 |
| 박찬우 | 앞 단계 JSON 3개, RGB·마스크 | `composite.mp4`, 실제 데모와 재현 안내 |

## 공통 파일과 좌표

실제로 읽을 수 있는 [4프레임 예제](../examples/contract/README.md)를 사용한다. 누락된 측정 때문에 프레임을 삭제하거나 번호를 다시 붙이면 합성 시점이 밀린다. 세 파일 모두 같은 순서의 정수 `frame_id`를 가진다.

| 파일 | 최상위 필드 | 프레임별 필드와 의미 |
| --- | --- | --- |
| `sequence.json` | `width, height, fps, frame_count, frames` | `frame_id`는 0부터, `t_s = frame_id / fps`. `image, mask`는 RUN 기준 상대 경로. `mask_valid=false`면 같은 크기의 검정 마스크를 남긴다. |
| `motion.json` | `K, box_size_m, frames` | `frame_id, T_camera_from_world, T_world_from_object, camera_valid, object_valid, camera_source, object_source`. 얻지 못한 변환은 null, 유효성은 false, 출처에는 실패 이유를 쓴다. |
| `simulation.json` | `ball_radius_m, frames` | `frame_id, ball_center_world_m, valid, contact`. contact는 직전 영상 시각부터 현재 시각 사이의 상자–공 접촉이다. 첫 프레임은 초기 접촉 상태다. 판단 불가 구간에는 valid=false, contact=null을 쓴다. |

- `frames/000000.png`는 RGB, `masks/000000.png`는 같은 크기의 단일 채널 8비트 PNG다. 객체가 255, 배경이 0이다. 움직이는 객체를 제외하려면 COLMAP에 반전한 마스크를 준다. 미검출 프레임은 배경 전용으로 오인하지 않게 복원에서 제외한다. [COLMAP 마스킹](https://colmap.github.io/faq.html#mask-image-regions)
- 월드는 탁자 면 z=0, +Z 위, 길이 m, 시간 s다. 카메라 축은 오른쪽·아래·전방이 +X·+Y·+Z다. `T_A_from_B`는 행 단위로 저장한 4×4 행렬이며 B 좌표의 열벡터에 왼쪽에서 곱한다. 픽셀 원점은 좌상단 픽셀 중심이다. COLMAP에 내부 파라미터를 넣을 때는 주점에 각각 0.5px를 더하고, 우리 파일에는 OpenCV 픽셀 기준 K를 저장한다. [COLMAP 좌표 규약](https://colmap.github.io/database.html) · [카메라 외부 보정값](https://colmap.github.io/format.html#images-txt)
- COLMAP의 임의 축척은 고정 마커의 실측 3D 코너로 맞춘다. 움직이는 마커의 PnP 결과와 장착 변환을 결합해 상자 포즈를 구한다. 마커가 가려지거나 카메라가 등록되지 않으면 해당 변환의 유효성을 낮춘다. 무효 프레임은 최종 출력에서 원본 RGB를 사용해 영상 길이를 맞춘다. [OpenCV PnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html)

## 인수 검증

각 담당자는 예제로 먼저 단위 검증을 하고 자기 브랜치로 PR을 낸다. 인터페이스를 바꾸면 생산자와 소비자 카드, 예제도 함께 갱신한다. 박찬우가 실촬영에서 네 단계를 연결하고 아래 결과를 README와 데모에 기록한다.

1. 첫·중간·끝 프레임의 선택 마스크와 카메라에 다시 투영한 상자 모서리를 겹쳐 확인한다. COLMAP 등록 프레임 비율, 유효 객체 포즈 비율과 재투영 오차를 기록한다.
2. 같은 촬영·상자 궤적에서 공의 시작 위치만 바꾼 두 번의 결과를 비교한다. 밀기에서는 접촉 직후 공이 움직이고, 비껴가기에서는 접촉이 발생하지 않아야 한다.
3. 구가 상자 앞인 픽셀과 뒤인 픽셀을 골라 각각 구 색과 원본 상자 색이 남는지 확인한다. MP4를 다시 열어 입력의 FPS·크기·프레임 수가 유지되는지 검사한다.
4. 실측·추정·합성 예제 중 어떤 데이터를 썼는지 결과별로 기록한다. 개인별 커밋과 PR은 [팀 매뉴얼](workflow.md), 최종 제출 형식과 마감은 [제출 안내](submission.md)를 따른다.
