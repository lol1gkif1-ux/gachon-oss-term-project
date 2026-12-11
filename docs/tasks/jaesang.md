# 윤재상 · COLMAP 카메라 추적과 강체 포즈

[이슈 #2](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/2) · 브랜치 `task/jaesang-colmap-pose` · 주 산출물 `src/pose/estimate.py`

물리 담당자가 탁자 위 상자의 위치와 회전을 미터 단위로 재생할 수 있도록 카메라와 객체의 포즈를 추정한다. 좌표, 입력 파일, 예시 데이터의 기준은 [파이프라인 계약](../pipeline.md)을 따른다.

## 바로 시작하기

1. `examples/contract/`의 합성 예시로 행렬 방향, 원점, 미터 단위, 투영 계산을 먼저 검증한다. 생성된 포즈의 역변환도 검사한다. 예를 들어 월드 좌표의 상자 중심을 카메라로 변환한 뒤 원래 위치로 돌리면 같은 3D 점이어야 한다. 이 작업은 다른 조원의 구현 없이 시작할 수 있다.
2. 실행 진입점을 `python -m src.pose.estimate --run RUN --scene SCENE`으로 만든다. `RUN`의 `sequence.json`, 프레임, 객체 마스크와 `SCENE`의 장면 설정 JSON을 읽고 `RUN/motion.json`을 쓴다. Python 의존성과 검증한 버전은 `src/pose/requirements.txt`에 넣고, 별도 설치하는 COLMAP의 검증 버전·실행 방법·운영 환경은 PR에 기록한다.

## 추정 순서

1. 프레임은 이미 장면 설정의 내부 파라미터 `K`에 맞게 왜곡을 보정했다. 동일 크기의 프레임·마스크에서 지정 객체가 검정인 COLMAP용 배경 마스크를 생성한다. 파일 이름에는 원본 이미지 확장자 뒤에 `.png`를 붙인다. 등록 영상은 파일명으로 `frame_id`와 연결한다. [COLMAP 마스크 규약](https://colmap.github.io/faq.html#mask-image-regions)
2. 질감 있는 정적 배경을 대상으로 특징 추출, 순차 매칭, 희소 복원을 실행한다. 고정된 `K`의 PINHOLE 카메라를 공유하고 초점거리·주점 재최적화를 끈다. COLMAP의 회전·이동은 월드에서 카메라로 향한다. 카메라의 오른쪽·아래·앞쪽이 각각 +X·+Y·+Z다. [COLMAP 출력 규약](https://colmap.github.io/format.html#images-txt)
3. 등록된 복수 시점에서 `aruco_dictionary`와 `world_marker.id`로 고정 탁자 마커의 모서리를 검출·삼각측량하고, 같은 순서의 `world_marker.corners_world_m`와 대응시킨다. 비공선 대응점 3개 이상으로 양의 균일 축척과 회전(`det(R)=+1`), 평행이동을 추정해 COLMAP 좌표계를 미터 단위의 탁자 월드(+Z 위)로 정렬한다. 카메라 중심에는 축척·회전·이동을, 카메라 축에는 회전만 적용해 프레임별 `T_camera_from_world`를 만든다. 재투영한 고정 마커와 실측 모서리 거리를 확인한다.
4. 움직이는 상자 윗면의 `object_marker.id`에 해당하는 네 모서리와 실측 `object_marker.side_m`으로 PnP를 푼다. 보정된 영상에는 잔여 왜곡 계수 0을 사용한다. 정사각 마커의 모서리 순서를 모델 정의에 맞추고 양의 깊이·재투영 오차로 후보를 판정한다. `T_camera_from_object = T_camera_from_marker @ inverse(T_object_from_marker)`에서 장착 변환은 `object_marker.T_object_from_marker`다. 이후 `T_world_from_object = inverse(T_camera_from_world) @ T_camera_from_object`를 계산한다. [OpenCV PnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html)
5. 탁자 기준 정렬 실패, 미등록 카메라, 가려진 객체 마커, 모호한 포즈를 구분해 기록한다. 카메라 자세가 없으면 월드 객체 포즈도 무효다. `camera_mode=colmap`이 기본이다. 고정 촬영은 `camera_mode=fixed`이고 실측·보정된 `T_camera_from_world_fixed`가 명시된 경우에만 해당 자세를 쓰며 출처를 표시한다. 자동으로 단위행렬을 넣거나 누락된 포즈를 측정값으로 채우지 않는다.

## 인계와 완료 기준

- `motion.json` 최상위에 `K`, `box_size_m`, `frames`를 내보낸다. 모든 입력 프레임에 `frame_id`, `camera_valid`, `object_valid`, `T_camera_from_world`, `T_world_from_object`, `camera_source`, `object_source`를 기록한다. 유효 행렬은 4×4 행 단위 중첩 배열로 저장하고 열벡터에 곱한다. 무효 행렬은 `null`로 기록한다. 필드값과 파일명은 공통 계약에 맞춘다.
- 작은 실촬영 다중시점 클립으로 COLMAP 특징 추출부터 등록, 월드 정렬, PnP까지 확인한다. 질감 있는 배경, 서로 다른 ID의 고정 탁자 마커와 움직이는 상자 마커, 카메라 병진이 담긴 촬영을 사용한다. 공통 합성 예시는 행렬·입출력 검사에 사용한다.
- 실촬영 PR에는 등록 프레임 수/전체 수, 마커 포즈 유효 프레임 수, 탁자·객체 모서리 재투영 오차(px), 복원한 기준변 길이와 실측값(m), 마커가 가려진 프레임의 무효 출력을 남긴다. 초기 검증 목표로 등록 시점 3개 이상과 유효 포즈의 모서리 재투영 RMS 3px 이하를 사용하고, 관찰한 결과와 실패 사례를 함께 제시한다.
