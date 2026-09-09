#!/usr/bin/env python3
"""Basic Harness 로드맵 승인 전 구현 도구 사용을 차단한다."""

import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any, Optional


SCHEMA_VERSION = 1
ALLOWED_STATUSES = {"planning", "approved", "complete"}
PLANNING_ROOTS = {"docs", ".claude", ".agents", ".codex"}
PLANNING_FILES = {"AGENTS.md", "CLAUDE.md", ".harness/state.json"}
READ_ONLY_GIT = {"status", "diff", "log", "show"}
TRUSTED_HARNESS_SCRIPTS = {"init_project.py", "validate_harness.py"}
SHELL_META_ALWAYS = re.compile(r"`|\$\(")
SHELL_META_OUTSIDE_QUOTES = re.compile(r"(?:&&|\|\||[;|><\n])")
QUOTED_SEGMENT = re.compile(r"'[^']*'|\"[^\"]*\"")
PATCH_PATH = re.compile(
    r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+)$",
    re.MULTILINE,
)


def load_status(project_root: Path) -> Optional[str]:
    """프로젝트 상태 파일에서 유효한 승인 상태를 읽는다.

    Args:
        project_root: Basic Harness 프로젝트 루트.

    Returns:
        유효한 승인 상태 또는 상태 오류를 나타내는 None.
    """
    state_file = project_root / ".harness/state.json"
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(state, dict) or state.get("schema_version") != SCHEMA_VERSION:
        return None
    status = state.get("approval_status")
    return status if status in ALLOWED_STATUSES else None


def normalize_project_path(
    raw_path: str,
    project_root: Path,
    working_directory: Path,
) -> Optional[Path]:
    """도구 입력 경로를 프로젝트 상대 경로로 정규화한다.

    Args:
        raw_path: 도구 입력에서 얻은 파일 경로.
        project_root: Basic Harness 프로젝트 루트.
        working_directory: 상대 경로를 해석할 도구 실행 디렉터리.

    Returns:
        프로젝트 내부 상대 경로 또는 외부 경로일 때 None.
    """
    candidate = Path(raw_path)
    absolute = candidate if candidate.is_absolute() else working_directory / candidate
    try:
        return absolute.resolve().relative_to(project_root.resolve())
    except ValueError:
        return None


def is_planning_path(relative_path: Optional[Path]) -> bool:
    """승인 전 수정 가능한 관리·기획 경로인지 판별한다.

    Args:
        relative_path: 프로젝트 내부 상대 경로.

    Returns:
        기획 경로이면 True.
    """
    if relative_path is None or not relative_path.parts:
        return False
    rendered = relative_path.as_posix()
    return rendered in PLANNING_FILES or relative_path.parts[0] in PLANNING_ROOTS


def has_safe_options(
    arguments: list[str],
    short_flags: str,
    long_flags: set[str],
    value_options: set[str],
    allow_numeric_short: bool = False,
) -> bool:
    """명령 인자가 선언된 읽기 전용 옵션만 사용하는지 검사한다.

    Args:
        arguments: 실행 파일 뒤의 명령 인자.
        short_flags: 값을 받지 않는 단문자 옵션 모음.
        long_flags: 값을 받지 않는 장문 옵션 이름 모음.
        value_options: 다음 토큰이나 등호 값이 필요한 옵션 이름 모음.
        allow_numeric_short: ``-10`` 같은 숫자 축약 옵션 허용 여부.

    Returns:
        모든 옵션이 허용 문법에 맞으면 True.
    """
    index = 0
    options_ended = False
    while index < len(arguments):
        argument = arguments[index]
        if options_ended or argument == "-" or not argument.startswith("-"):
            index += 1
            continue
        if argument == "--":
            options_ended = True
            index += 1
            continue
        if allow_numeric_short and re.fullmatch(r"-\d+", argument):
            index += 1
            continue
        if argument.startswith("--"):
            option, separator, _ = argument[2:].partition("=")
            if option in long_flags and not separator:
                index += 1
                continue
            if option in value_options:
                if separator:
                    index += 1
                    continue
                if index + 1 >= len(arguments):
                    return False
                index += 2
                continue
            return False
        option = argument[1:2]
        if option in value_options:
            if len(argument) == 2:
                if index + 1 >= len(arguments):
                    return False
                index += 2
            else:
                index += 1
            continue
        if not argument[1:] or any(flag not in short_flags for flag in argument[1:]):
            return False
        index += 1
    return True


def is_read_only_git(arguments: list[str]) -> bool:
    """Git 하위 명령이 외부 실행이나 파일 출력을 포함하지 않는지 검사한다.

    Args:
        arguments: ``git`` 뒤의 명령 인자.

    Returns:
        지원하는 읽기 전용 Git 문법이면 True.
    """
    if not arguments or arguments[0] not in READ_ONLY_GIT:
        return False
    subcommand = arguments[0]
    options = arguments[1:]
    if subcommand == "status":
        return has_safe_options(
            options,
            "sb",
            {
                "short",
                "branch",
                "long",
                "verbose",
                "ahead-behind",
                "show-stash",
            },
            {"porcelain", "untracked-files", "ignored", "column"},
        )
    if subcommand == "diff":
        return has_safe_options(
            options,
            "qsu",
            {
                "cached",
                "staged",
                "numstat",
                "shortstat",
                "summary",
                "name-only",
                "name-status",
                "no-color",
                "no-renames",
                "check",
                "quiet",
                "exit-code",
                "binary",
                "full-index",
                "stat",
                "dirstat",
                "color",
                "word-diff",
            },
            {
                "stat",
                "dirstat",
                "color",
                "context",
                "unified",
                "diff-filter",
                "word-diff",
                "submodule",
                "U",
            },
        )
    return has_safe_options(
        options,
        "ps",
        {
            "oneline",
            "no-decorate",
            "stat",
            "shortstat",
            "name-only",
            "name-status",
            "patch",
            "no-patch",
            "reverse",
        },
        {
            "max-count",
            "format",
            "pretty",
            "date",
            "since",
            "until",
            "author",
            "grep",
            "decorate",
            "n",
        },
        allow_numeric_short=True,
    )


def is_read_only_sed(arguments: list[str]) -> bool:
    """sed를 숫자 행 범위 출력 문법으로만 제한한다.

    Args:
        arguments: ``sed`` 뒤의 명령 인자.

    Returns:
        ``sed -n 'N,Mp' 파일`` 형태이면 True.
    """
    if len(arguments) < 3 or arguments[0] not in {"-n", "--quiet", "--silent"}:
        return False
    return bool(re.fullmatch(r"(?:\d+|\$)(?:,(?:\d+|\$))?p", arguments[1])) and all(
        not argument.startswith("-") for argument in arguments[2:]
    )


def is_trusted_harness_command(tokens: list[str]) -> bool:
    """허용한 전역 Harness 관리 스크립트 호출인지 검사한다.

    Args:
        tokens: 셸 파싱을 마친 전체 명령 토큰.

    Returns:
        절대 스크립트 경로와 선택적 프로젝트 인자만 사용하면 True.
    """
    if len(tokens) < 2 or Path(tokens[0]).name not in {"python", "python3"}:
        return False
    script_path = Path(tokens[1])
    if not (
        script_path.is_absolute()
        and script_path.parts[-3:]
        == ("basic-harness-init", "scripts", script_path.name)
        and script_path.name in TRUSTED_HARNESS_SCRIPTS
    ):
        return False
    arguments = tokens[2:]
    return not arguments or (
        len(arguments) == 2 and arguments[0] == "--project" and bool(arguments[1])
    ) or (len(arguments) == 1 and arguments[0].startswith("--project="))


def normalize_apply_patch_input(tool_input: Any) -> Optional[dict[str, str]]:
    """런타임별 apply_patch 입력을 canonical command 객체로 정규화한다.

    Args:
        tool_input: Codex 또는 기존 호환 형식의 apply_patch 입력.

    Returns:
        유효한 patch 본문을 담은 command 객체 또는 유효하지 않으면 None.
    """
    if isinstance(tool_input, str):
        command = tool_input
    elif isinstance(tool_input, dict):
        command = None
        for field in ("command", "patch", "input"):
            if field in tool_input:
                command = tool_input[field]
                break
    else:
        return None
    if not isinstance(command, str) or not command.strip():
        return None
    return {"command": command}


def validate_tool_input(tool_name: str, tool_input: dict[str, Any]) -> bool:
    """인식된 도구별 필수 입력 필드와 타입을 검증한다.

    Args:
        tool_name: Claude 또는 Codex 도구 이름.
        tool_input: 도구별 입력 객체.

    Returns:
        필수 입력 형식이 유효하면 True.
    """
    if tool_name == "Bash":
        command = tool_input.get("cmd", tool_input.get("command"))
        return isinstance(command, str) and bool(command.strip())
    if tool_name == "exec_command":
        command = tool_input.get("cmd")
        return isinstance(command, str) and bool(command.strip())
    if tool_name == "Write":
        return (
            isinstance(tool_input.get("file_path"), str)
            and bool(tool_input["file_path"])
            and isinstance(tool_input.get("content"), str)
        )
    if tool_name == "Edit":
        replace_all = tool_input.get("replace_all", False)
        return (
            isinstance(tool_input.get("file_path"), str)
            and bool(tool_input["file_path"])
            and isinstance(tool_input.get("old_string"), str)
            and bool(tool_input["old_string"])
            and isinstance(tool_input.get("new_string"), str)
            and isinstance(replace_all, bool)
        )
    patch = tool_input.get("command")
    return isinstance(patch, str) and bool(patch.strip())


def has_shell_meta(command: str) -> bool:
    """실행 흐름을 바꾸는 셸 메타 문자가 인용 밖에 존재하는지 판별한다.

    Args:
        command: 원본 셸 명령 문자열.

    Returns:
        인용 밖에 파이프·리다이렉트·논리 연산자·개행이 있거나 위치와 무관하게 백틱 또는 ``$(``가 있으면 True.
    """
    if SHELL_META_ALWAYS.search(command):
        return True
    outside_quotes = QUOTED_SEGMENT.sub("", command)
    return bool(SHELL_META_OUTSIDE_QUOTES.search(outside_quotes))


def is_read_only_command(command: str) -> bool:
    """변경 가능성이 없는 단일 셸 명령인지 판별한다.

    Args:
        command: Bash 또는 exec_command 입력 문자열.

    Returns:
        허용한 읽기 전용 명령이면 True.
    """
    if has_shell_meta(command):
        return False
    try:
        tokens = shlex.split(command)
    except ValueError:
        return False
    if not tokens:
        return False
    executable = Path(tokens[0]).name
    if executable in {"python", "python3"}:
        return is_trusted_harness_command(tokens)
    if executable == "git":
        return is_read_only_git(tokens[1:])
    if executable == "sed":
        return is_read_only_sed(tokens[1:])
    if executable == "pwd":
        return has_safe_options(tokens[1:], "LP", {"logical", "physical"}, set())
    if executable == "ls":
        return has_safe_options(
            tokens[1:],
            "laAdRrthF1nsi",
            {
                "all",
                "almost-all",
                "directory",
                "recursive",
                "reverse",
                "human-readable",
                "classify",
                "numeric-uid-gid",
                "inode",
                "size",
            },
            {"color", "sort", "time-style", "format"},
        )
    if executable == "rg":
        return has_safe_options(
            tokens[1:],
            "nlicsSwxFPUu",
            {
                "files",
                "hidden",
                "no-ignore",
                "no-ignore-vcs",
                "files-with-matches",
                "files-without-match",
                "count",
                "line-number",
                "ignore-case",
                "case-sensitive",
                "smart-case",
                "word-regexp",
                "line-regexp",
                "fixed-strings",
                "pcre2",
                "multiline",
                "unrestricted",
            },
            {
                "glob",
                "iglob",
                "type",
                "type-not",
                "max-count",
                "context",
                "after-context",
                "before-context",
                "sort",
                "encoding",
                "g",
                "t",
                "T",
                "m",
                "C",
                "A",
                "B",
            },
        )
    if executable in {"head", "tail"}:
        return has_safe_options(
            tokens[1:],
            "qvz",
            {"quiet", "silent", "verbose", "zero-terminated"},
            {"bytes", "lines", "c", "n"},
            allow_numeric_short=True,
        )
    if executable == "wc":
        return has_safe_options(
            tokens[1:],
            "clmwL",
            {"bytes", "chars", "lines", "max-line-length", "words"},
            set(),
        )
    return False


def evaluate(payload: dict[str, Any], project_root: Path) -> tuple[bool, str]:
    """승인 상태와 도구 입력을 기준으로 실행 허용 여부를 결정한다.

    Args:
        payload: Claude 또는 Codex PreToolUse JSON.
        project_root: Basic Harness 프로젝트 루트.

    Returns:
        허용 여부와 사용자에게 보여 줄 판단 이유.
    """
    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_name, str) or tool_name not in {
        "Bash",
        "exec_command",
        "Edit",
        "Write",
        "apply_patch",
    }:
        return False, "도구 이름을 판별할 수 없음"
    if tool_name == "apply_patch":
        tool_input = normalize_apply_patch_input(tool_input)
    if not isinstance(tool_input, dict):
        return False, "도구 입력을 판별할 수 없음"
    if not validate_tool_input(tool_name, tool_input):
        return False, "도구 입력 형식 오류"
    raw_working_directory = payload.get("cwd", str(project_root))
    if not isinstance(raw_working_directory, str):
        return False, "도구 실행 경로를 판별할 수 없음"
    working_directory = Path(raw_working_directory)
    if not working_directory.is_absolute():
        working_directory = project_root / working_directory
    status = load_status(project_root)
    if status == "approved":
        return True, "로드맵 승인 상태"
    if status in {"planning", "complete"} and tool_name in {"Bash", "exec_command"}:
        return True, "기획 및 완료 상태 Bash 실행 허용"
    if tool_name in {"Bash", "exec_command"}:
        command = tool_input.get("cmd", tool_input.get("command", ""))
        assert isinstance(command, str)
        if is_read_only_command(command):
            return True, "승인 전 읽기 전용 명령"
        return False, "승인 전 읽기 전용 명령만 허용"
    if status is None:
        return False, "승인 상태를 판별할 수 없음"
    edit_reason = (
        "완료된 로드맵 밖 구현 변경은 새 승인이 필요"
        if status == "complete"
        else "승인 전 기획 경로만 수정 가능"
    )
    if tool_name in {"Edit", "Write"}:
        file_path = tool_input.get("file_path")
        assert isinstance(file_path, str)
        relative = normalize_project_path(file_path, project_root, working_directory)
        return is_planning_path(relative), edit_reason
    if tool_name == "apply_patch":
        patch = tool_input.get("command", "")
        assert isinstance(patch, str)
        paths = [
            normalize_project_path(item, project_root, working_directory)
            for item in PATCH_PATH.findall(patch)
        ]
        return bool(paths) and all(is_planning_path(item) for item in paths), edit_reason
    return False, "로드맵 승인 전 구현 도구 차단"


def main() -> int:
    """표준 입력의 hook payload를 검사하고 프로세스 종료 코드를 반환한다.

    Returns:
        허용 시 0, 차단 시 2.
    """
    project_root = Path(
        os.environ.get("BASIC_HARNESS_PROJECT_ROOT", Path(__file__).resolve().parents[2])
    )
    try:
        payload = json.loads(sys.stdin.read())
    except json.JSONDecodeError:
        print("BLOCKED: hook 입력 JSON을 읽을 수 없습니다.", file=sys.stderr)
        return 2
    if not isinstance(payload, dict):
        print("BLOCKED: hook 입력을 판별할 수 없습니다.", file=sys.stderr)
        return 2
    allowed, reason = evaluate(payload, project_root)
    if not allowed:
        print(f"BLOCKED: {reason}. 사용자에게 로드맵 승인을 요청하세요.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
