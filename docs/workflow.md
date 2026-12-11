# 팀 작업 매뉴얼

## 저장소 접근

저장소 소유자가 이름별로 확인한 GitHub 아이디를 쓰기 권한이 있는 협업자로 초대하고 [team.json](../team.json)의 `github_login`에 기록한다. 조원은 본인 계정으로 초대를 수락하고 에이전트가 실행될 환경에서 같은 계정으로 GitHub CLI에 한 번 로그인한다. [GitHub 협업자 초대](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository)

```sh
gh auth login
gh auth status
```

협업자(Collaborator)가 되면 담당 브랜치에 쓸 수 있다. 기여자(Contributor) 목록에는 본인 계정에 연결된 작성자 이메일로 만든 실제 변경 커밋이 기본 브랜치 `main`에 병합된 뒤 반영된다. 게시 명령은 로그인된 GitHub 계정의 `noreply` 주소를 작성자 이메일로 사용한다. [저장소 기여자](https://github.com/lol1gkif1-ux/gachon-oss-term-project/graphs/contributors) · [GitHub 기여자 집계 기준](https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-a-projects-contributors)

```sh
git clone https://github.com/lol1gkif1-ux/gachon-oss-term-project.git
cd gachon-oss-term-project
git remote -v
git status --short --branch
git fetch origin
```

## 브랜치에서 PR까지

1. [team.json](../team.json)에서 이슈·카드·브랜치·산출물 경로를 찾는다. 이슈가 열려 있는지, 동일 브랜치로 열린 PR 또는 병합된 PR이 있는지 확인한다. 아래 예시는 윤재상 카드다. GitHub CLI가 없으면 웹의 이슈와 PR 탭을 쓸 수 있다.

   ```sh
   gh issue view 2
   gh pr list --state all --head task/jaesang-colmap-pose
   git branch --list task/jaesang-colmap-pose
   git branch -r --list origin/task/jaesang-colmap-pose
   ```

2. 작업 트리가 깨끗하고 새 작업일 때 아래처럼 시작한다. 이미 로컬 브랜치가 있으면 `git switch task/jaesang-colmap-pose`, 원격에만 있으면 `git switch --track origin/task/jaesang-colmap-pose`으로 이어 간다. 다른 작업의 미커밋 변경이 있으면 그 체크아웃을 보존하고 별도 체크아웃을 사용한다.

   ```sh
   git switch --no-track -c task/jaesang-colmap-pose origin/main
   ```

   이전 버전에서 만든 브랜치라면 로컬 작업을 보존한 뒤 최신 `origin/main`을 병합해 게시 도구와 팀원 등록표를 가져온다.

3. 카드에 적힌 기능을 구현하고 변경 범위를 확인한다. 에이전트가 같은 세션에서 아래 게시 명령을 실행한다. 이름은 요청에 들어온 조원 이름을 사용한다. 게시 명령이 개인 검증을 통과하면 담당 경로의 변경을 본인 커밋으로 만들고 지정 브랜치에 푸시한다. 이어서 `Closes #2`와 검증 정보를 담은 PR을 생성하거나 같은 브랜치의 열린 PR을 사용한다.

   ```sh
   python tools/publish.py 윤재상
   ```

4. 에이전트는 게시된 PR의 Checks 탭 또는 `gh pr checks --watch`로 CI 결과를 확인한다. 실패하면 담당 코드를 수정하고 같은 명령을 다시 실행한다. 푸시 후 PR 생성만 실패한 경우에도 같은 브랜치에서 재시도한다. 조원에게 PR 링크·커밋 SHA·검증 결과를 전달한다.

에이전트 환경에 GitHub CLI가 없고 본인 GitHub 계정의 쓰기 커넥터가 있는 경우에도 같은 흐름을 따른다. 개인 검증을 실행하고 `task.publish_paths`의 변경을 검토한 뒤 본인 커밋을 담당 브랜치에 올린다. `main` 대상 PR에 실제 검증 결과와 이슈 번호를 연결하고 CI를 확인한다. 초대 수락이나 인증이 필요한 경우에는 작업을 로컬에 보존하고 사용자에게 필요한 조치를 알린다.

## 통합과 버전

- 리뷰어는 카드의 완료 기준, 변경 범위, 실제 검증 결과, 커밋 작성자 귀속을 확인한다. 조장 본인의 PR은 다른 조원의 리뷰를 받는다.
- 조장이 검증된 PR을 GitHub의 **Create a merge commit**으로 병합한다. 팀원 작업 브랜치를 보존하고, 병합 직후 `main`의 실행·문서·커밋 내역을 확인한다. 조장 미정이면 저장소 소유자가 이 역할을 맡는다. 세 모듈이 모두 있는 커밋은 CI가 통합 데모를 실행하고 영상과 미리보기를 보관한다.
- 조장이 정해지면 [team.json](../team.json)에 기록한다. 담당 작업이 끝난 팀원에게는 다음 이슈·카드·브랜치·경로를 등록한다. 그 등록을 최신 `main`에 병합하면 동일한 이름 입력으로 다음 작업을 찾을 수 있다.
- 검증한 버전은 [CHANGELOG](../CHANGELOG.md)에 변경 내용과 확인 사항을 기록하고 머지 커밋을 기준으로 표시한다. 마감 후에는 팀의 온라인 변경을 중지한다. 현재 제출 기준은 [제출 안내](submission.md)를 따른다.
