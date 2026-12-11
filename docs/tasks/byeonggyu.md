# 김병규 · 움직이는 상자가 공을 미는 규칙

[이슈 #3](https://github.com/lol1gkif1-ux/gachon-oss-term-project/issues/3) · 브랜치 `task/byeonggyu-rigid-physics` · 담당 파일 `src/physics/simulate.py`

**한 번에 끝낼 작업**은 상자가 오른쪽으로 움직여 바닥의 공에 닿으면 공을 앞으로 미는 것이다. 입력 포즈가 저장소에 준비되어 있어 바로 구현할 수 있다. [공통 실행 명세](../pipeline.md) · [예제 입력](../../examples/contract/README.md)

1. `python -m src.physics.simulate --run RUN --scene SCENE`을 구현한다. RUN의 `sequence.json`, `motion.json`에서 프레임과 상자 중심을 읽는다. 상자는 축에 정렬된 직육면체다. 공의 초기 중심·반지름은 SCENE에서 읽고 바닥 위의 중심 높이는 반지름으로 고정한다.
2. 각 시각에 상자의 오른쪽 면 x와 공의 왼쪽 가장자리 x를 비교한다. y 범위가 겹치고 전진하는 상자가 공에 닿거나 한 프레임 사이에 그 경계를 통과하면 `contact=true`로 기록하고 공 중심을 상자 오른쪽 면 x + 반지름으로 민다. 접촉이 없으면 직전 공 위치를 유지한다. `simulation.json`에 반지름과 각 프레임의 ID, 공 중심, 접촉 여부, 유효 상태를 쓴다. [출력 형식](../../examples/contract/simulation.json)

**완료 검사** — 새 경로 또는 빈 폴더를 지정해 실행한다. 기본 공(x=0.27 m)이 상자에 밀려 +X로 움직이고, 공의 초기 y만 0.7 m로 바꾼 대조에서는 접촉 없이 같은 x에 머물면 완료다.

```sh
python tools/demo.py physics --out runs/physics
```

담당 모듈을 본인 계정으로 커밋·푸시하고 `main` 대상 PR에 두 결과와 `Closes #3`을 적는다.
