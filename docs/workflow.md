# 팀 작업 매뉴얼

## 저장소 접근

저장소 소유자가 확인된 GitHub 아이디를 협업자로 초대한다. 조원은 본인 계정으로 수락하고, 에이전트에 같은 계정의 저장소 접근을 연결한다. 에이전트가 읽기 전용인 경우 로컬 Git 및 GitHub CLI 등 권한 있는 작업 환경에서 이어 간다.

```sh
git clone https://github.com/lol1gkif1-ux/gachon-oss-term-project.git
cd gachon-oss-term-project
git remote -v
git status --short --branch
git fetch origin
git config --get user.name
git config --get user.email
```

작성자 이메일은 GitHub에 등록한 본인 이메일 또는 계정 설정에 표시된 본인 `noreply` 주소를 사용한다. 비어 있거나 다른 계정이면 본인 값으로 로컬 저장소에 설정한 뒤 커밋한다. 팀원별 GitHub 아이디는 확인 후 [team.json](../team.json)에 기록한다.

## 브랜치에서 PR까지

1. [team.json](../team.json)에서 이슈·카드·브랜치·산출물 경로를 찾는다. 이슈가 열려 있는지, 동일 브랜치로 열린 PR 또는 병합된 PR이 있는지 확인한다. 아래 예시는 김병규 카드다. GitHub CLI가 없으면 웹의 이슈와 PR 탭을 쓸 수 있다.

   ```sh
   gh issue view 3
   gh pr list --state all --head task/byeonggyu-rigid-physics
   git branch --list task/byeonggyu-rigid-physics
   git branch -r --list origin/task/byeonggyu-rigid-physics
   ```

2. 작업 트리가 깨끗하고 새 작업일 때 아래처럼 시작한다. 이미 로컬 브랜치가 있으면 `git switch task/byeonggyu-rigid-physics`, 원격에만 있으면 `git switch --track origin/task/byeonggyu-rigid-physics`으로 이어 간다. 다른 작업의 미커밋 변경이 있으면 그 체크아웃을 보존하고 별도 체크아웃을 사용한다.

   ```sh
   git switch --no-track -c task/byeonggyu-rigid-physics origin/main
   ```

3. 카드에 적힌 작업을 하고 카드별 검증을 실행한다. 담당 파일만 스테이징하고 검토한 뒤 본인 계정으로 커밋·푸시한다.

   ```sh
   python tools/demo.py physics --out runs/physics-check
   git add -- src/physics
   git diff --cached --check
   git diff --cached
   git commit -m "feat: simulate contact between the tracked box and virtual ball"
   git log -1 --format="%h %an <%ae>"
   git push -u origin HEAD
   ```

4. GitHub에서 `main` 대상 PR을 열고 검증 결과를 적는다. 완료된 작업에는 `Closes #3`처럼 이슈를 연결한다. 이미 열린 PR이 있으면 추가 커밋이 같은 PR에 반영된다. 팀원의 기여는 GitHub 커밋 화면에서 해당 GitHub 아이디에 연결되는지 확인한다.

## 통합과 버전

- 리뷰어는 카드의 완료 기준, 변경 범위, 실제 검증 결과, 커밋 작성자 귀속을 확인한다. 조장 본인의 PR은 다른 조원의 리뷰를 받는다.
- 조장이 검증된 PR을 GitHub의 **Create a merge commit**으로 병합한다. 팀원 작업 브랜치를 보존하고, 병합 직후 `main`의 실행·문서·커밋 내역을 확인한다. 조장 미정이면 저장소 소유자가 이 역할을 맡는다. 네 모듈이 모두 있는 커밋은 CI가 통합 데모를 실행하고 영상과 미리보기를 보관한다.
- 현재 비공개 저장소에서는 GitHub 계정 플랜상 브랜치 보호를 적용할 수 없어 팀이 PR 절차를 지킨다.
- 조장이 정해지면 [team.json](../team.json)에 기록한다. 담당 작업이 끝난 팀원에게는 다음 이슈·카드·브랜치·경로를 등록한다. 그 등록을 최신 `main`에 병합하면 동일한 이름 입력으로 다음 작업을 찾을 수 있다.
- 검증한 버전은 [CHANGELOG](../CHANGELOG.md)에 변경 내용과 확인 사항을 기록하고 머지 커밋을 기준으로 표시한다. 마감 후에는 팀의 온라인 변경을 중지한다. 현재 제출 기준은 [제출 안내](submission.md)를 따른다.
