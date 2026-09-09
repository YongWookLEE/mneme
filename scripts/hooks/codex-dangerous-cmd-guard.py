#!/usr/bin/env python3
"""Codex와 Claude hook payload의 위험 셸 명령을 차단한다."""

import json
import re
import shlex
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Optional


CONTROL_OPERATORS = {"&&", "||", ";", "|", "&", "(", ")"}
REDIRECTION_OPERATORS = {
    "<",
    ">",
    ">>",
    "<<",
    "<<<",
    "<>",
    "<&",
    ">&",
    ">|",
    "&>",
    "&>>",
}
SHELL_COMMAND_PREFIXES = {
    "!",
    "do",
    "elif",
    "else",
    "if",
    "then",
    "until",
    "while",
    "{",
}
SHELL_COMMANDLESS_SEGMENTS = {
    "[[",
    "]]",
    "case",
    "done",
    "esac",
    "fi",
    "for",
    "in",
    "select",
    "}",
}
FILE_DESTRUCTIVE_COMMANDS = {"rm", "rmdir", "unlink", "shred"}
SAFE_HARNESS_TEMP_ROOTS = {PurePosixPath("/tmp"), PurePosixPath("/private/tmp")}
SAFE_HARNESS_TEMP_PREFIX = "basic-harness-"
SAFE_RM_LONG_OPTIONS = {"--recursive", "--force"}
SAFE_RM_SHORT_OPTION_CHARS = {"r", "R", "f"}
UNSAFE_TEMP_PATH_MARKERS = {"*", "?", "[", "]", "$", "`", "{", "}"}
GIT_DESTRUCTIVE_SUBCOMMANDS = {"reset", "clean", "restore"}
DB_CLIENTS = {"sqlite3", "psql", "mysql", "mariadb", "duckdb"}
SHELL_INTERPRETERS = {"sh", "bash", "zsh", "dash"}
SUDO_VALUE_OPTIONS = {
    "-u",
    "--user",
    "-g",
    "--group",
    "-h",
    "--host",
    "-p",
    "--prompt",
    "-C",
    "--close-from",
    "-T",
    "--command-timeout",
    "-R",
    "--chroot",
    "-D",
    "--chdir",
}
SUDO_SHORT_VALUE_OPTIONS = {"u", "U", "g", "h", "p", "C", "T", "R", "D"}
ENV_VALUE_OPTIONS = {
    "-u",
    "--unset",
    "-C",
    "--chdir",
    "-P",
    "-S",
    "--split-string",
}
ENV_SPLIT_OPTIONS = {"-S", "--split-string"}
XARGS_VALUE_OPTIONS = {
    "-a",
    "--arg-file",
    "-d",
    "--delimiter",
    "-E",
    "--eof",
    "-I",
    "--replace",
    "-J",
    "-L",
    "--max-lines",
    "-n",
    "--max-args",
    "-P",
    "--max-procs",
    "-R",
    "-S",
    "-s",
    "--max-chars",
}
GIT_GLOBAL_VALUE_OPTIONS = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--exec-path",
}
GIT_PUSH_VALUE_OPTIONS = {
    "-o",
    "--push-option",
    "--repo",
    "--receive-pack",
    "--exec",
    "--recurse-submodules",
}
DESTRUCTIVE_SQL = re.compile(
    r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE(?:\s+TABLE)?)\b",
    re.IGNORECASE,
)
SQL_QUOTED_LITERAL = re.compile(r"'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"", re.DOTALL)
SHELL_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*", re.DOTALL)


def extract_command(payload: Any) -> Optional[str]:
    """hook payload에서 실제 실행할 command 문자열만 추출한다.

    Args:
        payload: Codex 또는 Claude PreToolUse JSON 값.

    Returns:
        ``tool_input.command`` 문자열 또는 입력 형식이 다르면 None.
    """
    if not isinstance(payload, dict):
        return None
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    command = tool_input.get("command")
    return command if isinstance(command, str) else None


def normalize_unquoted_newlines(command: str) -> str:
    """인용 밖 개행을 shell command 구분자로 정규화한다.

    Args:
        command: 원본 Bash command 문자열.

    Returns:
        인용 밖 개행만 세미콜론으로 바꾼 문자열.
    """
    result: list[str] = []
    quote: Optional[str] = None
    escaped = False
    for character in command:
        if escaped:
            result.append(character)
            escaped = False
            continue
        if character == "\\" and quote != "'":
            result.append(character)
            escaped = True
            continue
        if character in {"'", '"'}:
            if quote is None:
                quote = character
            elif quote == character:
                quote = None
            result.append(character)
            continue
        result.append(";" if character == "\n" and quote is None else character)
    return "".join(result)


def tokenize_shell(command: str) -> list[str]:
    """Bash 문자열을 인용 규칙을 보존하는 정책 token으로 분리한다.

    Args:
        command: 원본 Bash command 문자열.

    Returns:
        파싱 성공 시 token 목록, 문법이 손상됐으면 빈 목록.
    """
    lexer = shlex.shlex(
        normalize_unquoted_newlines(command),
        posix=True,
        punctuation_chars=True,
    )
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        return []


def find_closing_backtick(command: str, start: int) -> Optional[int]:
    """실행 가능한 backtick command의 닫는 위치를 찾는다.

    Args:
        command: 원본 Bash command 문자열.
        start: 여는 backtick 다음 문자 위치.

    Returns:
        닫는 backtick 위치 또는 찾지 못하면 None.
    """
    escaped = False
    for index in range(start, len(command)):
        character = command[index]
        if escaped:
            escaped = False
            continue
        if character == "\\":
            escaped = True
            continue
        if character == "`":
            return index
    return None


def find_command_substitution_end(command: str, start: int) -> Optional[int]:
    """``$(``로 시작한 command substitution의 닫는 괄호를 찾는다.

    Args:
        command: 원본 Bash command 문자열.
        start: ``$(`` 다음 문자 위치.

    Returns:
        대응하는 닫는 괄호 위치 또는 찾지 못하면 None.
    """
    depth = 1
    quote: Optional[str] = None
    index = start
    while index < len(command):
        character = command[index]
        if character == "\\" and quote != "'":
            index += 2
            continue
        if character == "'" and quote != '"':
            quote = None if quote == "'" else "'"
            index += 1
            continue
        if character == '"' and quote != "'":
            quote = None if quote == '"' else '"'
            index += 1
            continue
        if quote == "'":
            index += 1
            continue
        if character == "`":
            closing = find_closing_backtick(command, index + 1)
            index = len(command) if closing is None else closing + 1
            continue
        if character == "$" and index + 1 < len(command) and command[index + 1] == "(":
            depth += 1
            index += 2
            continue
        if quote is None and character == "(":
            depth += 1
        elif quote is None and character == ")":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def extract_shell_subcommands(command: str) -> list[str]:
    """single quote 밖에서 실제 실행되는 command substitution을 추출한다.

    Args:
        command: 원본 Bash command 문자열.

    Returns:
        backtick과 ``$()`` 내부의 command 문자열 목록.
    """
    subcommands: list[str] = []
    quote: Optional[str] = None
    index = 0
    while index < len(command):
        character = command[index]
        if character == "\\" and quote != "'":
            index += 2
            continue
        if character == "'" and quote != '"':
            quote = None if quote == "'" else "'"
            index += 1
            continue
        if character == '"' and quote != "'":
            quote = None if quote == '"' else '"'
            index += 1
            continue
        if quote == "'":
            index += 1
            continue
        if character == "`":
            closing = find_closing_backtick(command, index + 1)
            if closing is None:
                break
            subcommands.append(command[index + 1 : closing])
            index = closing + 1
            continue
        if character == "$" and index + 1 < len(command) and command[index + 1] == "(":
            closing = find_command_substitution_end(command, index + 2)
            if closing is None:
                break
            subcommands.append(command[index + 2 : closing])
            index = closing + 1
            continue
        index += 1
    return subcommands


def iter_shell_commands(tokens: list[str]) -> list[list[str]]:
    """control operator로 분리된 shell command token 묶음을 반환한다.

    Args:
        tokens: ``tokenize_shell()`` 결과.

    Returns:
        비어 있지 않은 command token 묶음 목록.
    """
    commands: list[list[str]] = []
    current: list[str] = []
    for token in tokens:
        if token in CONTROL_OPERATORS:
            if current:
                commands.append(current)
                current = []
            continue
        current.append(token)
    if current:
        commands.append(current)
    return commands


def executable_name(token: str) -> str:
    """실행 token에서 경로를 제거한 명령 이름을 반환한다.

    Args:
        token: shell command의 executable 후보.

    Returns:
        ``/bin/rm``을 ``rm``으로 줄인 이름.
    """
    return Path(token).name


def strip_leading_redirections(tokens: list[str]) -> list[str]:
    """명령 위치 앞의 파일 설명자와 redirection을 제거한다.

    Args:
        tokens: 아직 실행 파일을 찾지 않은 shell token.

    Returns:
        선행 redirection과 대상을 제거한 token 목록.
    """
    current = list(tokens)
    while current:
        operator_index = 0
        if (
            len(current) >= 2
            and current[0].isdigit()
            and current[1] in REDIRECTION_OPERATORS
        ):
            operator_index = 1
        elif current[0] not in REDIRECTION_OPERATORS:
            break
        target_index = operator_index + 1
        if target_index >= len(current):
            return []
        current = current[target_index + 1 :]
    return current


def normalize_shell_command(tokens: list[str]) -> Optional[list[str]]:
    """예약어와 함수 정의에서 실제 단순 명령 부분을 찾는다.

    Args:
        tokens: control operator 사이의 command token.

    Returns:
        검사할 단순 명령, 실행 없는 구문이면 빈 목록, 손상된 함수 정의면 None.
    """
    candidate = list(tokens)
    while candidate:
        candidate = strip_leading_redirections(candidate)
        while candidate and SHELL_ASSIGNMENT.fullmatch(candidate[0]):
            candidate = strip_leading_redirections(candidate[1:])
        if not candidate:
            return []
        if candidate[0] == "coproc":
            return None
        if candidate[0] in SHELL_COMMANDLESS_SEGMENTS:
            return []
        if candidate[0] == "time":
            candidate = candidate[1:]
            while candidate and candidate[0] in {"-p", "--"}:
                candidate = candidate[1:]
            continue
        if candidate[0] in SHELL_COMMAND_PREFIXES:
            candidate = candidate[1:]
            continue
        if candidate[0] == "function":
            if len(candidate) < 3:
                return None
            body_index = 2 + (candidate[2] == "()")
            if body_index >= len(candidate) or candidate[body_index] != "{":
                return None
            candidate = candidate[body_index + 1 :]
            continue
        if len(candidate) >= 2 and candidate[1] == "()":
            if len(candidate) < 3 or candidate[2] != "{":
                return None
            candidate = candidate[3:]
            continue
        return candidate
    return []


def is_sudo_list_command(tokens: list[str]) -> bool:
    """sudo option 구간이 실행 없는 권한 조회 모드인지 판정한다.

    Args:
        tokens: ``sudo``부터 시작하는 command token.

    Returns:
        ``-l`` 또는 ``--list``가 command 전에 있으면 True.
    """
    index = 1
    while index < len(tokens):
        argument = tokens[index]
        if argument == "--":
            return False
        if argument.startswith("--"):
            if argument == "--list":
                return True
            if argument in SUDO_VALUE_OPTIONS:
                index += 2
                continue
            index += 1
            continue
        if argument.startswith("-"):
            option_characters = argument[1:]
            consumed_value = False
            for position, character in enumerate(option_characters):
                if character in SUDO_SHORT_VALUE_OPTIONS:
                    index += 1 if position + 1 < len(option_characters) else 2
                    consumed_value = True
                    break
                if character == "l":
                    return True
            if consumed_value:
                continue
            index += 1
            continue
        return False
    return False


def is_command_inspection(tokens: list[str]) -> bool:
    """command builtin이 실행 대신 이름 조회 모드인지 판정한다.

    Args:
        tokens: ``command``부터 시작하는 command token.

    Returns:
        option 구간에 ``-v`` 또는 ``-V``가 있으면 True.
    """
    for argument in tokens[1:]:
        if argument == "--" or not argument.startswith("-"):
            return False
        if not argument.startswith("--") and {"v", "V"} & set(argument[1:]):
            return True
    return False


def unwrap_command(tokens: list[str]) -> list[str]:
    """정책 판정 전에 sudo·env·command wrapper를 제거한다.

    Args:
        tokens: control operator 사이의 command token.

    Returns:
        wrapper와 해당 option을 제거한 command token.
    """
    current = list(tokens)
    while current:
        previous = None
        while previous != current:
            previous = current
            current = strip_leading_redirections(current)
            while current and SHELL_ASSIGNMENT.fullmatch(current[0]):
                current = current[1:]
        if not current:
            break
        name = executable_name(current[0])
        index = 1
        if name == "sudo":
            if is_sudo_list_command(current):
                return []
            while index < len(current):
                argument = current[index]
                if argument == "--":
                    index += 1
                    break
                if argument in SUDO_VALUE_OPTIONS:
                    index += 2
                    continue
                if argument.startswith("-"):
                    index += 1
                    continue
                break
        elif name == "env":
            split_tokens = env_split_tokens(current)
            if split_tokens is not None:
                current = ["env", *split_tokens]
                continue
            while index < len(current):
                argument = current[index]
                if argument == "--":
                    index += 1
                    break
                if SHELL_ASSIGNMENT.fullmatch(argument):
                    while index < len(current) and SHELL_ASSIGNMENT.fullmatch(
                        current[index]
                    ):
                        index += 1
                    break
                if argument in ENV_VALUE_OPTIONS:
                    index += 2
                    continue
                if argument.startswith("-"):
                    index += 1
                    continue
                break
        elif name == "command":
            if is_command_inspection(current):
                return []
            while index < len(current) and (
                current[index] == "--" or current[index].startswith("-")
            ):
                index += 1
        elif name == "exec":
            while index < len(current):
                argument = current[index]
                if argument == "--":
                    index += 1
                    break
                if argument.startswith("-"):
                    option_characters = argument[1:]
                    if "a" in option_characters:
                        position = option_characters.index("a")
                        index += 1 if position + 1 < len(option_characters) else 2
                    else:
                        index += 1
                    continue
                break
        elif name in {"builtin", "nohup"}:
            while index < len(current) and (
                current[index] == "--" or current[index].startswith("-")
            ):
                index += 1
        else:
            break
        current = current[index:]
    return current


def env_split_tokens(tokens: list[str]) -> Optional[list[str]]:
    """env split-string option이 구성하는 실제 argv token을 찾는다.

    Args:
        tokens: ``env``부터 시작하는 command token.

    Returns:
        ``-S`` 또는 ``--split-string``으로 분리한 argv, 없으면 None.
    """
    index = 1
    while index < len(tokens):
        argument = tokens[index]
        if argument == "--" or SHELL_ASSIGNMENT.fullmatch(argument):
            return None
        if argument in ENV_SPLIT_OPTIONS:
            if index + 1 >= len(tokens):
                return []
            value = tokens[index + 1]
            suffix = tokens[index + 2 :]
            try:
                return [*shlex.split(value), *suffix]
            except ValueError:
                return []
        for option in ENV_SPLIT_OPTIONS:
            prefix = f"{option}=" if option.startswith("--") else option
            if argument.startswith(prefix) and argument != option:
                value = argument[len(prefix) :]
                suffix = tokens[index + 1 :]
                try:
                    return [*shlex.split(value), *suffix]
                except ValueError:
                    return []
        if argument in ENV_VALUE_OPTIONS:
            index += 2
            continue
        if argument.startswith("-"):
            index += 1
            continue
        return None
    return None


def xargs_command(arguments: list[str]) -> list[str]:
    """xargs option 뒤에서 실제 반복 실행할 command token을 찾는다.

    Args:
        arguments: ``xargs`` 뒤의 command 인자.

    Returns:
        실제 실행 command token 또는 기본 echo이면 빈 목록.
    """
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument == "--":
            return arguments[index + 1 :]
        if argument in XARGS_VALUE_OPTIONS:
            index += 2
            continue
        if any(
            argument.startswith(f"{option}=")
            for option in XARGS_VALUE_OPTIONS
            if option.startswith("--")
        ):
            index += 1
            continue
        if any(
            argument.startswith(option) and argument != option
            for option in XARGS_VALUE_OPTIONS
            if option.startswith("-") and not option.startswith("--")
        ):
            index += 1
            continue
        if argument.startswith("-"):
            index += 1
            continue
        return arguments[index:]
    return []


def git_command(tokens: list[str]) -> tuple[Optional[str], list[str]]:
    """Git global option 뒤의 subcommand와 나머지 인자를 찾는다.

    Args:
        tokens: ``git``부터 시작하는 command token.

    Returns:
        subcommand가 있으면 이름과 인자, 없으면 ``(None, [])``.
    """
    index = 1
    while index < len(tokens):
        argument = tokens[index]
        if argument in GIT_GLOBAL_VALUE_OPTIONS:
            index += 2
            continue
        if any(
            argument.startswith(f"{option}=")
            for option in GIT_GLOBAL_VALUE_OPTIONS
            if option.startswith("--")
        ):
            index += 1
            continue
        if argument.startswith("-"):
            index += 1
            continue
        return argument, tokens[index + 1 :]
    return None, []


def is_dangerous_git(tokens: list[str]) -> bool:
    """Git command가 worktree·이력·원격을 파괴적으로 변경하는지 판정한다.

    Args:
        tokens: ``git``부터 시작하는 command token.

    Returns:
        명시한 파괴 subcommand 또는 force push이면 True.
    """
    subcommand, arguments = git_command(tokens)
    if subcommand in GIT_DESTRUCTIVE_SUBCOMMANDS:
        return True
    if subcommand == "checkout" and "--" in arguments:
        return True
    if subcommand != "push":
        return False
    return has_force_push(arguments)


def has_force_push(arguments: list[str]) -> bool:
    """Git push 인자에서 값 option을 제외한 force 지정 여부를 찾는다.

    Args:
        arguments: ``git push`` 뒤의 인자.

    Returns:
        force option 또는 강제 refspec이 있으면 True.
    """
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument in {"--force", "--force-with-lease"} or argument.startswith(
            ("--force=", "--force-with-lease=")
        ):
            return True
        if argument.startswith("+"):
            return True
        if argument in GIT_PUSH_VALUE_OPTIONS:
            index += 2
            continue
        if any(
            argument.startswith(f"{option}=")
            for option in GIT_PUSH_VALUE_OPTIONS
            if option.startswith("--")
        ):
            index += 1
            continue
        if argument.startswith("-") and not argument.startswith("--"):
            option_characters = argument[1:]
            consumed_value = False
            for position, character in enumerate(option_characters):
                if character == "o":
                    index += 1 if position + 1 < len(option_characters) else 2
                    consumed_value = True
                    break
                if character == "f":
                    return True
            if consumed_value:
                continue
        index += 1
    return False


def has_destructive_sql(arguments: list[str]) -> bool:
    """SQL 문자열 리터럴을 제외한 DB client 인자를 검사한다.

    Args:
        arguments: DB client 실행 파일 뒤의 인자.

    Returns:
        문자열 리터럴 밖에 파괴 SQL 키워드가 있으면 True.
    """
    statement = " ".join(arguments)
    statement_without_literals = SQL_QUOTED_LITERAL.sub("", statement)
    return DESTRUCTIVE_SQL.search(statement_without_literals) is not None


def is_safe_harness_temp_path(argument: str) -> bool:
    """Harness가 소유한 최상위 임시 경로인지 lexical하게 판정한다.

    Args:
        argument: ``rm`` operand 문자열.

    Returns:
        정규화가 필요 없는 명시적 Harness temp 절대 경로면 True.
    """
    if any(marker in argument for marker in UNSAFE_TEMP_PATH_MARKERS):
        return False
    path = PurePosixPath(argument)
    if str(path) != argument or ".." in path.parts:
        return False
    suffix = path.name.removeprefix(SAFE_HARNESS_TEMP_PREFIX)
    return (
        path.is_absolute()
        and path.parent in SAFE_HARNESS_TEMP_ROOTS
        and path.name.startswith(SAFE_HARNESS_TEMP_PREFIX)
        and bool(suffix)
    )


def is_safe_harness_temp_rm(arguments: list[str]) -> bool:
    """허용 옵션과 Harness temp operand만 가진 ``rm``인지 판정한다.

    Args:
        arguments: 실행 파일 뒤의 ``rm`` 인자.

    Returns:
        operand가 하나 이상이고 모든 option과 operand가 안전하면 True.
    """
    operands: list[str] = []
    options_enabled = True
    for argument in arguments:
        if options_enabled and argument == "--":
            options_enabled = False
            continue
        if options_enabled and argument.startswith("--"):
            if argument not in SAFE_RM_LONG_OPTIONS:
                return False
            continue
        if options_enabled and argument.startswith("-"):
            option_characters = argument[1:]
            if not option_characters or not set(option_characters) <= SAFE_RM_SHORT_OPTION_CHARS:
                return False
            continue
        operands.append(argument)
    return bool(operands) and all(is_safe_harness_temp_path(item) for item in operands)


def has_fragmented_rm_operand(tokens: list[str]) -> bool:
    """괄호 punctuation으로 분리된 ``rm`` operand가 있는지 판정한다.

    Args:
        tokens: ``tokenize_shell()`` 결과.

    Returns:
        ``rm`` command 묶음 바로 뒤에 여는 괄호가 있으면 True.
    """
    command: list[str] = []
    for token in tokens:
        if token == "(":
            unwrapped = unwrap_command(command)
            if unwrapped and executable_name(unwrapped[0]) == "rm":
                return True
        if token in CONTROL_OPERATORS:
            command = []
            continue
        command.append(token)
    return False


def is_dangerous_tokens(
    tokens: list[str], *, allow_safe_temp_rm: bool = True
) -> bool:
    """하나의 shell command token 묶음을 파괴 명령 정책으로 판정한다.

    Args:
        tokens: control operator 사이의 command token.
        allow_safe_temp_rm: Harness 전용 임시 경로 ``rm`` 예외 허용 여부.

    Returns:
        직접 파일 삭제·Git 파괴·재귀 shell 실행이면 True.
    """
    normalized = normalize_shell_command(tokens)
    if normalized is None:
        return True
    command = unwrap_command(normalized)
    if not command:
        return False
    name = executable_name(command[0])
    arguments = command[1:]
    if name == "rm":
        return not (allow_safe_temp_rm and is_safe_harness_temp_rm(arguments))
    if name in FILE_DESTRUCTIVE_COMMANDS:
        return True
    if name == "find":
        if "-delete" in arguments:
            return True
        for index, argument in enumerate(arguments):
            if argument not in {"-exec", "-execdir", "-ok", "-okdir"}:
                continue
            nested = []
            for token in arguments[index + 1 :]:
                if token in {"+", ";"}:
                    break
                nested.append(token)
            if is_dangerous_tokens(nested, allow_safe_temp_rm=False):
                return True
        return False
    if name == "xargs":
        return is_dangerous_tokens(
            xargs_command(arguments), allow_safe_temp_rm=False
        )
    if name == "git":
        return is_dangerous_git(command)
    if name in DB_CLIENTS:
        return has_destructive_sql(arguments)
    if name in SHELL_INTERPRETERS:
        noexec = False
        index = 0
        while index < len(arguments):
            argument = arguments[index]
            if argument == "--":
                return False
            if argument == "--noexec":
                noexec = True
                index += 1
                continue
            if argument in {"-o", "+o"}:
                if index + 1 < len(arguments) and arguments[index + 1] == "noexec":
                    noexec = argument == "-o"
                index += 2
                continue
            is_short_option = (
                len(argument) > 1
                and argument[0] in {"-", "+"}
                and not argument.startswith("--")
            )
            if is_short_option and "n" in argument[1:]:
                noexec = argument.startswith("-")
            has_command_flag = (
                is_short_option and argument.startswith("-") and "c" in argument[1:]
            )
            if has_command_flag:
                if noexec:
                    return False
                return index + 1 < len(arguments) and is_dangerous_command(
                    arguments[index + 1], allow_safe_temp_rm=allow_safe_temp_rm
                )
            index += 1
    return False


def is_dangerous_command(command: str, *, allow_safe_temp_rm: bool = True) -> bool:
    """대표적인 직접 파괴 명령이 실제 실행 위치에 있는지 판정한다.

    Args:
        command: Bash 또는 exec command 문자열.
        allow_safe_temp_rm: Harness 전용 임시 경로 ``rm`` 예외 허용 여부.

    Returns:
        명시한 파일·Git·DB 파괴 정책과 일치하면 True.
    """
    if any(
        is_dangerous_command(match, allow_safe_temp_rm=allow_safe_temp_rm)
        for match in extract_shell_subcommands(command)
    ):
        return True
    tokens = tokenize_shell(command)
    if not tokens and command.strip():
        return True
    if has_fragmented_rm_operand(tokens):
        return True
    commands = iter_shell_commands(tokens)
    return any(
        is_dangerous_tokens(tokens, allow_safe_temp_rm=allow_safe_temp_rm)
        for tokens in commands
    )


def main() -> int:
    """표준 입력의 명령을 검사하고 위험 명령이면 정책 차단 코드를 반환한다.

    Returns:
        위험 명령이면 2, 그 외에는 0.
    """
    raw = sys.stdin.read()
    if not raw.strip():
        return 0

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0
    command = extract_command(payload)
    if command is None:
        return 0

    if is_dangerous_command(command):
        print("BLOCKED: dangerous command detected.", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
