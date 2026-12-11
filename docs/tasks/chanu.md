# 박찬우 · 가상 공을 합성한 영상과 미리보기

[이슈 #4](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/4) · 브랜치 `task/chanu-composite-demo` · 담당 파일 `src/composite/render.py`

**한 번에 끝낼 작업**은 공의 3D 위치를 원본 영상에 원으로 그려 공이 상자 앞뒤를 오가는 네 프레임을 출력하는 것이다. 공통 검증기가 제공된 마스크와 포즈·공 궤적을 RUN에 준비한다. [공통 실행 명세](../pipeline.md) · [앞뒤 가림의 기준 픽셀](../../examples/contract/README.md)

1. `python -m src.composite.render --run RUN --scene SCENE`을 구현한다. RUN의 `sequence.json`, `motion.json`, `simulation.json`과 컬러 프레임·마스크를 읽는다. 월드의 공 중심을 카메라로 변환해 픽셀 중심에 투영하고, 픽셀 반지름은 대략 `fx × 공 반지름 / 카메라 깊이`로 계산한다.
2. 원을 원본과 구별되는 선명한 색으로 그린다. **상자 마스크 안의 픽셀**에서는 공 중심의 카메라 Z가 상자 중심의 카메라 Z보다 작을 때만 공을 그린다. 나머지 마스크 픽셀은 원본 색을 유지한다. 상자 밖의 원은 그대로 그린다.
3. 무손실 PNG를 `rendered/000000.png` 형식으로 저장하고 같은 프레임들로 `composite.avi`(MJPG, 160×120, 10 fps, 4프레임)와 `preview.png`(시간순 2×2 모음)를 RUN에 만든다.

**완료 검사** — 새 경로 또는 빈 폴더를 지정해 실행한다. 지정 픽셀에서 공이 차례로 앞·뒤·앞·뒤로 보이고 AVI와 미리보기가 열리면 완료다.

```sh
python tools/demo.py composite --out runs/composite
```

개인 검사에서 생성한 미리보기를 `docs/demo-preview.png`로 복사하고, 루트 README의 #4 표시 자리에 '예제 궤적의 앞뒤 가림' 이미지로 삽입한다. 에이전트가 `python tools/publish.py 박찬우`를 실행해 개인 검증, 모듈·미리보기·README의 본인 커밋, 담당 브랜치 푸시, #4에 연결된 PR 게시를 마친다. CI 통과와 PR 링크를 조원에게 알린다. 세 모듈이 모이면 CI가 윤재상의 모듈에서 생성한 공 궤적으로 통합 데모를 만든다.
