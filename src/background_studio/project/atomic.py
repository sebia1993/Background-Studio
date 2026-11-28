"""Encode in the target directory, then commit without clobbering a file."""
import os,tempfile
from pathlib import Path
from collections.abc import Callable
from ..engine.renderer import RenderCancelled


def atomic_write(path:Path,writer:Callable[[Path],None],cancel=None)->Path:
    path=Path(path)
    if path.exists() or path.is_symlink(): raise FileExistsError(str(path))
    if cancel and cancel(): raise RenderCancelled('Cancelled before saving')
    fd,name=tempfile.mkstemp(prefix='.bgstudio-',suffix='.tmp',dir=path.parent)
    os.close(fd); temp=Path(name)
    try:
        writer(temp)
        # Windows FlushFileBuffers requires a handle opened with write access.
        with temp.open('r+b') as f: os.fsync(f.fileno())
        if cancel and cancel(): raise RenderCancelled('Cancelled before committing file')
        # Atomic, no-clobber commit on NTFS and local Unix file systems supporting hard links.
        # On Windows os.rename itself fails if destination exists (including FAT/exFAT).
        if os.name=='nt': os.rename(temp,path)
        else: os.link(temp,path)
        return path
    finally:
        temp.unlink(missing_ok=True)
