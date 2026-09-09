#!/usr/bin/env python3
"""승인된 docs에서 Phase를 작성하기 위한 실행 골격을 안전하게 배치한다."""

import argparse
import errno
import json
import os
import secrets
import stat
import sys
from pathlib import Path
from typing import Any, Optional


SCHEMA_VERSION = 1
REQUIRED_TEMPLATES = ("index.json", "_template/index.json", "_template/step0.md")
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def absolute_without_resolution(path: Path) -> Path:
    """symlink를 해석하지 않고 입력 경로를 절대화한다.

    Args:
        path: 절대화할 입력 경로.

    Returns:
        ``..``가 정리된 절대 경로.
    """
    return Path(os.path.abspath(os.fspath(path)))


def open_directory_no_symlinks(directory: Path) -> int:
    """모든 경로 요소를 no-follow로 열어 디렉터리 descriptor를 반환한다.

    Args:
        directory: 열 절대 디렉터리 경로.

    Returns:
        호출자가 닫아야 하는 디렉터리 descriptor.

    Raises:
        ValueError: 경로에 symlink 또는 파일 요소가 있을 때.
    """
    absolute = absolute_without_resolution(directory)
    descriptor = os.open(absolute.anchor, DIRECTORY_FLAGS)
    try:
        for part in absolute.parts[1:]:
            try:
                child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
            except OSError as error:
                if error.errno in {errno.ELOOP, errno.ENOTDIR}:
                    raise ValueError(f"디렉터리 경로에 symlink 또는 파일이 있음: {absolute}") from error
                raise
            os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def open_relative_directory(
    root_descriptor: int,
    relative: Path,
    display_root: Path,
) -> int:
    """루트 descriptor 아래 기존 디렉터리를 no-follow로 연다.

    Args:
        root_descriptor: 신뢰하는 프로젝트 루트 descriptor.
        relative: 열 프로젝트 상대 디렉터리 경로.
        display_root: 오류에 표시할 프로젝트 루트.

    Returns:
        호출자가 닫아야 하는 디렉터리 descriptor.

    Raises:
        ValueError: 상대 경로가 symlink이거나 디렉터리가 아닐 때.
    """
    descriptor = os.dup(root_descriptor)
    try:
        for index, part in enumerate(relative.parts):
            display = display_root.joinpath(*relative.parts[: index + 1])
            try:
                child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
            except OSError as error:
                raise ValueError(f"디렉터리 경로에 symlink 또는 파일이 있음: {display}") from error
            os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def read_descriptor(descriptor: int) -> bytes:
    """열린 파일 descriptor의 전체 bytes를 처음부터 읽는다.

    Args:
        descriptor: 읽을 regular file descriptor.

    Returns:
        파일 전체 bytes.
    """
    os.lseek(descriptor, 0, os.SEEK_SET)
    chunks = []
    while True:
        chunk = os.read(descriptor, 1024 * 1024)
        if not chunk:
            return b"".join(chunks)
        chunks.append(chunk)


def read_regular_file(
    root_descriptor: int,
    relative: Path,
    display_root: Path,
) -> bytes:
    """프로젝트 상대 regular file을 상위 descriptor 기준으로 읽는다.

    Args:
        root_descriptor: 신뢰하는 프로젝트 루트 descriptor.
        relative: 읽을 프로젝트 상대 파일 경로.
        display_root: 오류에 표시할 프로젝트 루트.

    Returns:
        파일 전체 bytes.

    Raises:
        ValueError: 상위나 파일이 symlink 또는 잘못된 타입일 때.
    """
    parent = open_relative_directory(root_descriptor, relative.parent, display_root)
    display = display_root / relative
    try:
        try:
            descriptor = os.open(
                relative.name,
                os.O_RDONLY | os.O_NOFOLLOW,
                dir_fd=parent,
            )
        except OSError as error:
            raise ValueError(f"regular non-symlink 파일이 필요함: {display}") from error
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise ValueError(f"regular non-symlink 파일이 필요함: {display}")
            return read_descriptor(descriptor)
        finally:
            os.close(descriptor)
    finally:
        os.close(parent)


def read_approved_state(project_root: Path, root_descriptor: Optional[int] = None) -> dict[str, Any]:
    """프로젝트 상태가 지원 스키마의 승인 상태인지 검증한다.

    Args:
        project_root: Basic Harness 프로젝트 루트.
        root_descriptor: 이미 연 프로젝트 루트 descriptor.

    Returns:
        검증된 상태 객체.

    Raises:
        ValueError: 상태 파일이 없거나 손상됐거나 승인 상태가 아닐 때.
    """
    root = absolute_without_resolution(project_root)
    owns_descriptor = root_descriptor is None
    if root_descriptor is None:
        root_descriptor = open_directory_no_symlinks(root)
    state_path = Path(".harness/state.json")
    try:
        content = read_regular_file(root_descriptor, state_path, root)
        try:
            state = json.loads(content.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError(f"유효한 상태 파일이 필요함: {root / state_path}") from error
        if not isinstance(state, dict) or state.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"지원하지 않는 상태 스키마: {root / state_path}")
        if state.get("approval_status") != "approved":
            raise ValueError(f"docs와 로드맵의 명시적 승인이 필요함: {root / state_path}")
        return state
    finally:
        if owns_descriptor:
            os.close(root_descriptor)


def read_templates(
    project_root: Path,
    root_descriptor: Optional[int] = None,
) -> list[tuple[Path, bytes]]:
    """필수 Phase 템플릿을 symlink 없이 모두 읽는다.

    Args:
        project_root: Basic Harness 프로젝트 루트.
        root_descriptor: 이미 연 프로젝트 루트 descriptor.

    Returns:
        정렬된 템플릿 상대 경로와 bytes 목록.

    Raises:
        ValueError: 숨겨진 템플릿 골격이 불완전하거나 안전하지 않을 때.
    """
    root = absolute_without_resolution(project_root)
    owns_descriptor = root_descriptor is None
    if root_descriptor is None:
        root_descriptor = open_directory_no_symlinks(root)
    template_relative = Path(".harness/templates/phases")
    template_root = root / template_relative
    try:
        template_descriptor = open_relative_directory(
            root_descriptor,
            template_relative,
            root,
        )
        templates: list[tuple[Path, bytes]] = []

        def visit(directory_descriptor: int, relative: Path) -> None:
            """열린 템플릿 디렉터리를 symlink 없이 재귀 순회한다.

            Args:
                directory_descriptor: 현재 템플릿 디렉터리 descriptor.
                relative: Phase 템플릿 루트 기준 현재 상대 경로.
            """
            with os.scandir(directory_descriptor) as entries:
                ordered = sorted(entries, key=lambda item: item.name)
            for entry in ordered:
                child_relative = relative / entry.name
                display = template_root / child_relative
                metadata = entry.stat(follow_symlinks=False)
                if stat.S_ISLNK(metadata.st_mode):
                    raise ValueError(f"Phase 템플릿에 symlink를 사용할 수 없음: {display}")
                if stat.S_ISDIR(metadata.st_mode):
                    child = os.open(entry.name, DIRECTORY_FLAGS, dir_fd=directory_descriptor)
                    try:
                        visit(child, child_relative)
                    finally:
                        os.close(child)
                    continue
                if not stat.S_ISREG(metadata.st_mode):
                    raise ValueError(f"Phase 템플릿이 regular file이 아님: {display}")
                descriptor = os.open(
                    entry.name,
                    os.O_RDONLY | os.O_NOFOLLOW,
                    dir_fd=directory_descriptor,
                )
                try:
                    templates.append((child_relative, read_descriptor(descriptor)))
                finally:
                    os.close(descriptor)

        try:
            visit(template_descriptor, Path())
        finally:
            os.close(template_descriptor)
        available = {relative.as_posix() for relative, _ in templates}
        missing = [relative for relative in REQUIRED_TEMPLATES if relative not in available]
        if missing:
            raise ValueError(f"필수 Phase 템플릿 누락: {', '.join(missing)}")
        return sorted(templates, key=lambda item: item[0].as_posix())
    finally:
        if owns_descriptor:
            os.close(root_descriptor)


def inspect_destination(
    phase_descriptor: int,
    relative: Path,
    phase_root: Path,
) -> bool:
    """Phase 대상 하나의 기존 타입과 상위 경로를 no-follow로 검사한다.

    Args:
        phase_descriptor: 열린 Phase 루트 descriptor.
        relative: Phase 루트 기준 대상 파일 경로.
        phase_root: 오류에 표시할 Phase 루트.

    Returns:
        대상 regular file이 이미 존재하면 True.

    Raises:
        ValueError: 상위나 대상에 symlink 또는 타입 충돌이 있을 때.
    """
    descriptor = os.dup(phase_descriptor)
    try:
        for index, part in enumerate(relative.parts[:-1]):
            display = phase_root.joinpath(*relative.parts[: index + 1])
            try:
                metadata = os.stat(part, dir_fd=descriptor, follow_symlinks=False)
            except FileNotFoundError:
                return False
            if stat.S_ISLNK(metadata.st_mode):
                raise ValueError(f"Phase 상위 경로에 symlink를 사용할 수 없음: {display}")
            if not stat.S_ISDIR(metadata.st_mode):
                raise ValueError(f"Phase 상위 경로가 디렉터리가 아님: {display}")
            child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        try:
            metadata = os.stat(relative.name, dir_fd=descriptor, follow_symlinks=False)
        except FileNotFoundError:
            return False
        display = phase_root / relative
        if stat.S_ISLNK(metadata.st_mode):
            raise ValueError(f"Phase 대상에 symlink를 사용할 수 없음: {display}")
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError(f"Phase 대상이 파일이 아님: {display}")
        return True
    finally:
        os.close(descriptor)


def validate_destinations(
    project_root: Path,
    templates: list[tuple[Path, bytes]],
) -> None:
    """모든 Phase 대상 경로가 기존 파일을 보존하며 쓸 수 있는지 검증한다.

    Args:
        project_root: Basic Harness 프로젝트 루트.
        templates: 배치할 템플릿 상대 경로와 bytes 목록.

    Raises:
        ValueError: Phase 루트나 대상 경로가 파일·디렉터리와 충돌할 때.
    """
    root = absolute_without_resolution(project_root)
    root_descriptor = open_directory_no_symlinks(root)
    try:
        try:
            metadata = os.stat("phases", dir_fd=root_descriptor, follow_symlinks=False)
        except FileNotFoundError:
            return
        if stat.S_ISLNK(metadata.st_mode):
            raise ValueError(f"Phase 경로에 symlink를 사용할 수 없음: {root / 'phases'}")
        if not stat.S_ISDIR(metadata.st_mode):
            raise ValueError(f"Phase 경로가 디렉터리가 아님: {root / 'phases'}")
        phase_descriptor = os.open("phases", DIRECTORY_FLAGS, dir_fd=root_descriptor)
        try:
            for relative, _ in templates:
                inspect_destination(phase_descriptor, relative, root / "phases")
        finally:
            os.close(phase_descriptor)
    finally:
        os.close(root_descriptor)


def write_all(descriptor: int, content: bytes) -> None:
    """열린 descriptor에 모든 bytes를 기록한다.

    Args:
        descriptor: 기록할 파일 descriptor.
        content: 기록할 전체 bytes.
    """
    view = memoryview(content)
    while view:
        written = os.write(descriptor, view)
        view = view[written:]


def write_atomic(
    destination: Path,
    content: bytes,
    parent_descriptor: Optional[int] = None,
) -> None:
    """새 Phase 파일 하나를 같은 디렉터리에서 원자적으로 기록한다.

    Args:
        destination: 새로 만들 대상 파일.
        content: 기록할 템플릿 bytes.
        parent_descriptor: 사전 검증해 연 대상 상위 디렉터리 descriptor.
    """
    owns_descriptor = parent_descriptor is None
    if parent_descriptor is None:
        parent_descriptor = open_directory_no_symlinks(destination.parent)
    temporary_name = f".{destination.name}.{secrets.token_hex(8)}"
    try:
        descriptor = os.open(
            temporary_name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=parent_descriptor,
        )
        try:
            write_all(descriptor, content)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        try:
            os.link(
                temporary_name,
                destination.name,
                src_dir_fd=parent_descriptor,
                dst_dir_fd=parent_descriptor,
                follow_symlinks=False,
            )
        finally:
            os.unlink(temporary_name, dir_fd=parent_descriptor)
    finally:
        if owns_descriptor:
            os.close(parent_descriptor)


def open_or_create_parent(
    phase_descriptor: int,
    relative: Path,
    phase_root: Path,
    created_subdirs: Optional[list[Path]] = None,
) -> int:
    """Phase 상대 대상의 상위 디렉터리를 no-follow로 열거나 생성한다.

    Args:
        phase_descriptor: 열린 Phase 루트 descriptor.
        relative: 생성할 파일의 Phase 상대 경로.
        phase_root: 오류에 표시할 Phase 루트.
        created_subdirs: 이번 호출에서 새로 만든 상위 하위 디렉터리를 누적할 목록.

    Returns:
        호출자가 닫아야 하는 대상 상위 디렉터리 descriptor.

    Raises:
        ValueError: 동시 교체나 symlink·타입 충돌이 있을 때.
    """
    descriptor = os.dup(phase_descriptor)
    try:
        for index, part in enumerate(relative.parts[:-1]):
            display = phase_root.joinpath(*relative.parts[: index + 1])
            try:
                child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
            except FileNotFoundError:
                try:
                    os.mkdir(part, dir_fd=descriptor)
                    child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
                except OSError as error:
                    raise ValueError(f"Phase 상위 경로를 안전하게 만들 수 없음: {display}") from error
                if created_subdirs is not None:
                    created_subdirs.append(Path(*relative.parts[: index + 1]))
            except OSError as error:
                raise ValueError(f"Phase 상위 경로에 symlink 또는 파일이 있음: {display}") from error
            os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def unlink_relative_no_follow(root_descriptor: int, relative: Path) -> None:
    """루트 descriptor 기준 상대 경로 파일을 no-follow로 unlink한다.

    Args:
        root_descriptor: 신뢰하는 루트 디렉터리 descriptor.
        relative: 지울 파일의 루트 상대 경로.
    """
    descriptor = os.dup(root_descriptor)
    opened: list[int] = []
    try:
        for part in relative.parts[:-1]:
            child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
            opened.append(descriptor)
        os.unlink(relative.name, dir_fd=descriptor)
    finally:
        if opened:
            for extra in opened[:-1]:
                try:
                    os.close(extra)
                except OSError:
                    pass
        os.close(descriptor)


def rmdir_relative_no_follow(root_descriptor: int, relative: Path) -> None:
    """루트 descriptor 기준 상대 경로 디렉터리를 no-follow로 rmdir한다.

    Args:
        root_descriptor: 신뢰하는 루트 디렉터리 descriptor.
        relative: 지울 디렉터리의 루트 상대 경로.
    """
    descriptor = os.dup(root_descriptor)
    opened: list[int] = []
    try:
        for part in relative.parts[:-1]:
            child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
            opened.append(descriptor)
        os.rmdir(relative.name, dir_fd=descriptor)
    finally:
        if opened:
            for extra in opened[:-1]:
                try:
                    os.close(extra)
                except OSError:
                    pass
        os.close(descriptor)


def rollback_partial_materialization(
    root_descriptor: int,
    phase_descriptor: int,
    created_files: list[Path],
    created_subdirs: list[Path],
    phase_existed: bool,
) -> None:
    """중간 실패 시 이번 실행에서 만든 phases 산출물을 되돌린다.

    Args:
        root_descriptor: 신뢰하는 프로젝트 루트 descriptor.
        phase_descriptor: 열린 Phase 루트 descriptor.
        created_files: 이번 실행에서 성공적으로 만든 Phase 상대 파일 목록.
        created_subdirs: 이번 실행에서 새로 만든 Phase 상대 하위 디렉터리 목록.
        phase_existed: 실행 시작 전 phases/ 디렉터리가 이미 있었는지 여부.
    """
    for relative in reversed(created_files):
        try:
            unlink_relative_no_follow(phase_descriptor, relative)
        except OSError:
            pass
    for subdir in reversed(created_subdirs):
        try:
            rmdir_relative_no_follow(phase_descriptor, subdir)
        except OSError:
            pass
    if not phase_existed:
        try:
            os.rmdir("phases", dir_fd=root_descriptor)
        except OSError:
            pass


def destination_parent_matches(
    phase_descriptor: int,
    relative: Path,
    expected_descriptor: int,
) -> bool:
    """현재 Phase 경로가 사전에 연 대상 상위 디렉터리와 같은지 확인한다.

    Args:
        phase_descriptor: 열린 Phase 루트 descriptor.
        relative: 생성한 파일의 Phase 상대 경로.
        expected_descriptor: 파일 생성에 사용한 상위 디렉터리 descriptor.

    Returns:
        현재 경로와 열린 descriptor의 device/inode가 같으면 True.
    """
    descriptor = os.dup(phase_descriptor)
    try:
        for part in relative.parts[:-1]:
            try:
                child = os.open(part, DIRECTORY_FLAGS, dir_fd=descriptor)
            except OSError:
                return False
            os.close(descriptor)
            descriptor = child
        current = os.fstat(descriptor)
        expected = os.fstat(expected_descriptor)
        return (current.st_dev, current.st_ino) == (expected.st_dev, expected.st_ino)
    finally:
        os.close(descriptor)


def materialize_plan(project_root: Path) -> dict[str, list[str]]:
    """승인된 프로젝트에 누락된 Phase 실행 골격만 배치한다.

    Args:
        project_root: Basic Harness 프로젝트 루트.

    Returns:
        created와 skipped 프로젝트 상대 경로 목록.

    Raises:
        ValueError: 상태, 템플릿, 대상 경로 검증이 실패할 때.
    """
    root = absolute_without_resolution(project_root)
    try:
        root_descriptor = open_directory_no_symlinks(root)
    except OSError as error:
        raise ValueError(f"프로젝트 경로가 디렉터리가 아님: {root}") from error
    try:
        read_approved_state(root, root_descriptor)
        templates = read_templates(root, root_descriptor)
        try:
            metadata = os.stat("phases", dir_fd=root_descriptor, follow_symlinks=False)
        except FileNotFoundError:
            phase_exists = False
        else:
            if stat.S_ISLNK(metadata.st_mode):
                raise ValueError(f"Phase 경로에 symlink를 사용할 수 없음: {root / 'phases'}")
            if not stat.S_ISDIR(metadata.st_mode):
                raise ValueError(f"Phase 경로가 디렉터리가 아님: {root / 'phases'}")
            phase_exists = True
        if phase_exists:
            phase_descriptor = os.open("phases", DIRECTORY_FLAGS, dir_fd=root_descriptor)
        else:
            try:
                os.mkdir("phases", dir_fd=root_descriptor)
                phase_descriptor = os.open("phases", DIRECTORY_FLAGS, dir_fd=root_descriptor)
            except OSError as error:
                raise ValueError(f"Phase 경로를 독점 생성할 수 없음: {root / 'phases'}") from error
        created_subdirs: list[Path] = []
        created_files: list[Path] = []
        try:
            existing = {
                relative.as_posix(): inspect_destination(
                    phase_descriptor,
                    relative,
                    root / "phases",
                )
                for relative, _ in templates
            }
            result: dict[str, list[str]] = {"created": [], "skipped": []}
            try:
                for relative, content in templates:
                    rendered = f"phases/{relative.as_posix()}"
                    if existing[relative.as_posix()]:
                        result["skipped"].append(rendered)
                        continue
                    parent_descriptor = open_or_create_parent(
                        phase_descriptor,
                        relative,
                        root / "phases",
                        created_subdirs,
                    )
                    try:
                        try:
                            write_atomic(root / rendered, content, parent_descriptor)
                        except FileExistsError as error:
                            raise ValueError(
                                f"Phase 대상이 동시에 생성됨: {root / rendered}"
                            ) from error
                        if not destination_parent_matches(
                            phase_descriptor,
                            relative,
                            parent_descriptor,
                        ):
                            try:
                                os.unlink(relative.name, dir_fd=parent_descriptor)
                            except FileNotFoundError:
                                pass
                            raise ValueError(
                                f"Phase 대상 상위 경로가 변경됨: {root / rendered}"
                            )
                    finally:
                        os.close(parent_descriptor)
                    created_files.append(relative)
                    result["created"].append(rendered)
                return result
            except BaseException:
                rollback_partial_materialization(
                    root_descriptor,
                    phase_descriptor,
                    created_files,
                    created_subdirs,
                    phase_exists,
                )
                raise
        finally:
            os.close(phase_descriptor)
    finally:
        os.close(root_descriptor)


def main() -> int:
    """CLI 인자를 읽어 승인된 Phase 골격을 배치한다.

    Returns:
        성공 시 0, 검증 또는 파일 작업 실패 시 1.
    """
    parser = argparse.ArgumentParser(description="Materialize an approved Basic Harness plan")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    arguments = parser.parse_args()
    try:
        result = materialize_plan(arguments.project)
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    for category in ("created", "skipped"):
        for relative in result[category]:
            print(f"{category}: {relative}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
