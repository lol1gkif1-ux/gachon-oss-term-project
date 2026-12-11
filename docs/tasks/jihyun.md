# 김지현 · 영상에서 지정한 상자 분할

[이슈 #1](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/1) · 브랜치 `task/jihyun-video-masks` · 담당 파일 `src/segment/extract.py`

**한 번에 끝낼 작업**은 저장소의 짧은 AVI에서 주황 상자 하나를 골라 매 프레임 이진 마스크를 만드는 것이다. [공통 실행 명세](../pipeline.md)와 [예제 입력](../../examples/contract/README.md)을 사용한다.

1. `python -m src.segment.extract --video VIDEO --bbox X Y W H --scene SCENE --run RUN`을 구현한다. OpenCV로 영상을 읽고 첫 프레임의 지정 사각형에서 채도 높은 픽셀의 대표색을 구한다. 기본 선택 범위는 `43 18 55 64`다.
2. 각 프레임에서 해당 색과 가까운 픽셀을 고른다. 첫 프레임은 사각형과 겹치는 연결 성분을, 이후는 같은 색의 상자를 선택한다. `frames/000000.png` 형식의 컬러 PNG, `masks/000000.png` 형식의 단일 채널 PNG(상자 255, 배경 0), `sequence.json`을 RUN에 쓴다. 검출 실패 시 검정 마스크와 `mask_valid=false`를 기록한다. 분할 결과는 디코딩한 영상으로부터 계산한다.

**완료 검사** — 저장소 루트에서 아래 명령을 실행한다. 검증기가 [예제 마스크](../../examples/contract/masks)와 비교한다. 네 프레임 각각의 IoU가 0.75 이상이고 프레임 수·크기·마스크 값이 맞으면 완료다.

```sh
python tools/demo.py segment --out runs/segment
```

출력 폴더는 새 경로 또는 빈 폴더를 사용한다. 구현 후 에이전트가 `python tools/publish.py 김지현`을 실행해 개인 검증, 본인 커밋, 담당 브랜치 푸시, #1에 연결된 PR 게시를 마친다. CI 통과를 확인하고 PR 링크를 조원에게 전달한다.
