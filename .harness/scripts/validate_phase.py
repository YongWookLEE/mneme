#!/usr/bin/env python3
"""선택 Phase의 기존 상태 파일과 Step 문서를 읽기 전용으로 검증한다."""

import argparse
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from materialize_plan import (
    absolute_without_resolution,
    open_directory_no_symlinks,
    read_regular_file,
)


STEP_STATUSES = {"pending", "completed", "error", "blocked"}
PHASE_STATUSES = STEP_STATUSES | {"in_progress"}


def valid_phase_directory(value: object) -> bool:
    """Phase 디렉터리가 경로 이동 없는 단일 이름인지 판정한다.

    Args:
        value: 검사할 dir 값.

    Returns:
        phases 바로 아래의 디렉터리 이름이면 True.
    """
    return (
        isinstance(value, str) and bool(value.strip())
        and value not in {".", ".."}
        and not any(character in value for character in ("/", "\\", "\x00"))
    )


def read_index(root_descriptor: int, relative: Path, root: Path) -> dict:
    """인덱스 JSON을 symlink 없이 읽고 객체 타입을 확인한다.

    Args:
        root_descriptor: 열린 프로젝트 루트 descriptor.
        relative: 프로젝트 기준 인덱스 경로.
        root: 오류에 표시할 프로젝트 루트.

    Returns:
        읽은 JSON 객체.

    Raises:
        ValueError: JSON이 손상되었거나 객체가 아닌 경우.
    """
    content = read_regular_file(root_descriptor, relative, root)
    try:
        value = json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"유효한 JSON 객체가 필요함: {root / relative}") from error
    if not isinstance(value, dict):
        raise ValueError(f"JSON 객체가 필요함: {root / relative}")
    return value


def validate_phase(project: Path, phase: str, complete: bool = False) -> None:
    """등록된 선택 Phase의 상태와 Step 문서 존재를 검증한다.

    Args:
        project: 프로젝트 루트.
        phase: phases 아래 선택할 디렉터리 이름.
        complete: Phase와 모든 Step의 완료 상태까지 요구할지 여부.

    Raises:
        ValueError: 상태 규격이 잘못됐거나 필수 파일 또는 완료 근거가 없는 경우.
        OSError: 프로젝트 루트를 읽을 수 없는 경우.
    """
    root = absolute_without_resolution(project)
    top_path = Path("phases/index.json")
    if not valid_phase_directory(phase):
        raise ValueError(f"잘못된 Phase dir 선택: {root / top_path}: {phase!r}")
    descriptor = open_directory_no_symlinks(root)
    try:
        phases = read_index(descriptor, top_path, root).get("phases")
        if not isinstance(phases, list):
            raise ValueError(f"phases 배열이 필요함: {root / top_path}")
        seen = set()
        selected = None
        for entry in phases:
            if not isinstance(entry, dict) or not valid_phase_directory(entry.get("dir")):
                raise ValueError(f"단일 디렉터리 이름인 dir가 필요함: {root / top_path}")
            directory = entry["dir"]
            if directory in seen:
                raise ValueError(f"중복 Phase dir {directory!r}: {root / top_path}")
            seen.add(directory)
            status = entry.get("status")
            if not isinstance(status, str) or status not in PHASE_STATUSES:
                raise ValueError(f"잘못된 Phase status {directory!r}: {root / top_path}")
            if directory == phase:
                selected = entry
        if selected is None:
            raise ValueError(f"등록되지 않은 Phase dir {phase!r}: {root / top_path}")

        phase_path = Path("phases") / phase / "index.json"
        steps = read_index(descriptor, phase_path, root).get("steps")
        if not isinstance(steps, list) or not steps:
            raise ValueError(f"비어 있지 않은 steps 배열이 필요함: {root / phase_path}")
        seen_steps = set()
        for step in steps:
            if not isinstance(step, dict) or type(step.get("step")) is not int or step["step"] < 0:
                raise ValueError(f"음이 아닌 정수 step이 필요함: {root / phase_path}")
            number = step["step"]
            if number in seen_steps:
                raise ValueError(f"중복 Step {number}: {root / phase_path}")
            seen_steps.add(number)
            if not isinstance(step.get("name"), str) or not step["name"].strip():
                raise ValueError(f"Step {number}의 name이 필요함: {root / phase_path}")
            status = step.get("status")
            if not isinstance(status, str) or status not in STEP_STATUSES:
                raise ValueError(f"잘못된 Step {number} status: {root / phase_path}")
            read_regular_file(descriptor, phase_path.parent / f"step{number}.md", root)
            if complete and status != "completed":
                raise ValueError(f"Step {number}가 completed가 아님: {root / phase_path}")
        if complete and selected["status"] != "completed":
            raise ValueError(f"Phase {phase!r}가 completed가 아님: {root / top_path}")
    finally:
        os.close(descriptor)


def main() -> int:
    """CLI 인자를 처리하고 검증 결과에 맞는 종료 코드를 반환한다.

    Returns:
        검증 성공이면 0, 실패하면 1.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path("."))
    parser.add_argument("--phase", required=True)
    parser.add_argument("--complete", action="store_true")
    args = parser.parse_args()
    try:
        validate_phase(args.project, args.phase, args.complete)
    except (ValueError, OSError) as error:
        print(f"Phase 검증 실패: {error}", file=sys.stderr)
        return 1
    print(f"Phase 검증 통과: {args.phase}" + (" (completed)" if args.complete else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
