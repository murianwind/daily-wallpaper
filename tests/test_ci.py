import re

import yaml
from pytest_bdd import given, scenarios, then

from conftest import ROOT

scenarios("features/ci.feature")

CI_PATH = ROOT / ".github" / "workflows" / "ci.yml"
DEV_REQUIREMENTS_PATH = ROOT / "requirements-dev.txt"


@given("CI 워크플로 파일", target_fixture="concurrency")
def _ci_concurrency():
    return yaml.safe_load(CI_PATH.read_text(encoding="utf-8"))["concurrency"]


@then("실행 묶음은 PR 이면 PR 번호, 아니면 커밋으로 나뉜다")
def _grouped_by_pr_or_commit(concurrency):
    assert concurrency["group"] == "ci-${{ github.event.pull_request.number || github.sha }}"


@then("이전 실행 취소는 PR 에서만 한다")
def _cancel_only_pull_requests(concurrency):
    assert concurrency["cancel-in-progress"] == "${{ github.event_name == 'pull_request' }}"


@given("개발 의존성 파일", target_fixture="dev_requirements")
def _dev_requirements():
    return DEV_REQUIREMENTS_PATH.read_text(encoding="utf-8").splitlines()


@then("ruff 는 한 버전으로 고정되어 있다")
def _ruff_pinned(dev_requirements):
    ruff_lines = [line for line in dev_requirements if line.startswith("ruff")]
    assert len(ruff_lines) == 1
    assert re.fullmatch(r"ruff==\d+(\.\d+)*", ruff_lines[0])
