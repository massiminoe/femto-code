"""Tools"""

import os
from pathlib import Path
import stat


def _path_is_within_cwd(path: str) -> bool:
    resolved = Path(path).resolve(strict=False)
    cwd_resolved = Path.cwd().resolve(strict=True)
    return resolved.relative_to(cwd_resolved)


def read_file(path: str) -> str:
    """..."""
    if not _path_is_within_cwd(path):
        raise ValueError(
            f"Fail: Requested path ({path}) is not within the current working directory."
        )

    with open(path, "r") as f:
        return f.read()


def list_files() -> str:
    entries = sorted(os.listdir())
    response = []
    for name in entries:
        st = os.stat(name)

        # File type and permissions
        mode = stat.filemode(st.st_mode)
        nlink = st.st_nlink
        size = st.st_size
        mtime = st.st_mtime

        response.append(f"{mode} {nlink:3d} {size:8d} {mtime:<12.0f} {name}")
    return "\n".join(response)


TOOL_CALLABLES = {
    "read_file": read_file,
    "list_files": list_files,
}


def try_execute_tool(name: str, args: dict) -> tuple[bool, str]:
    """...

    :returns: failed, tool_response
    """
    callable = TOOL_CALLABLES.get(name)
    if callable is None:
        return True, f"Fail: Unrecognised tool name {name}"

    try:
        tool_response = callable(**args)
    except Exception as e:
        return True, str(e)

    return False, tool_response
