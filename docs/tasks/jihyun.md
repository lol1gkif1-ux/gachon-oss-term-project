# 김지현 · 영상 입력과 객체 세그멘테이션

[이슈 #1](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/1) · `task/jihyun-video-masks` · 주 파일 `src/segment/extract.py`

**첫 커밋**은 테스트용 RGB 프레임들을 짧은 영상으로 인코딩한 뒤, 첫 프레임에서 지정한 상자를 이진 마스크로 저장하는 수직 슬라이스다. [예제](../../examples/contract/README.md)의 마스크를 정답으로 사용한다. 담당 경로는 `src/segment/`, `tests/segment/`다.

1. [공통 명세](../pipeline.md)의 segment 명령을 구현한다. 영상의 FPS·크기를 읽고 보정 파일의 K와 왜곡계수로 프레임을 같은 크기의 핀홀 영상으로 변환한다. 첫 프레임에서 사용자가 그린 사각형 또는 같은 좌표의 CLI bbox로 한 대상을 선택한다. 보정 후 화면 좌표를 사용한다.
2. CPU 기준으로 첫 사각형에 OpenCV GrabCut을 적용한다. 다음 프레임에서는 이전 윤곽을 광류나 추적기로 옮겨 전경·배경 후보를 갱신한 뒤 마스크를 다시 계산한다. 대상의 마커를 마스크 내부에 유지한다. 빈 결과, 잘못된 bbox, 추적 실패는 명시하고 실패 프레임의 자리를 유지한다. [OpenCV GrabCut](https://docs.opencv.org/4.x/d8/d83/tutorial_py_grabcut.html)
3. `frames/`, `masks/`, `sequence.json`과 육안 검사용 윤곽 오버레이를 만든다. PNG 규격, 파일명·시간·플래그 의미는 공통 명세를 따른다. 설치·재현 명령과 확인한 버전을 `src/segment/`에 남긴다.

**완료 기준**은 영상 선택부터 PNG 생성까지 한 명령으로 재현하는 것이다. 예제 프레임을 입력한 결과와 정답의 IoU를 기록한다(통제된 예제 목표 평균 0.85 이상). 영상 밖 bbox와 빈 마스크의 처리, 프레임 수·해상도·0/255 극성을 검사한다. 박찬우와 공유한 실촬영 클립에서는 시작·중간·끝의 윤곽을 확인한다. 윤재상에게 배경 특징 추출에 사용할 마스크 경로를, 박찬우에게 합성 기준 RGB 프레임을 넘긴다.
