"""File commit requires a writable descriptor for Windows durability."""
import os
from background_studio.project import atomic


def test_atomic_commit_flushes_with_write_access(tmp_path, monkeypatch):
    real_fsync = os.fsync
    calls = []

    def require_writable_fd(fd):
        # Windows FlushFileBuffers requires a writable handle. Exercise the
        # same contract on Unix without replacing the actual file sync.
        os.write(fd, b'')
        real_fsync(fd)
        calls.append(fd)

    monkeypatch.setattr(atomic.os, 'fsync', require_writable_fd)
    target = tmp_path / '한글 파일.png'
    assert atomic.atomic_write(target, lambda temp: temp.write_bytes(b'image')) == target
    assert target.read_bytes() == b'image'
    assert len(calls) == 1
    assert list(tmp_path.iterdir()) == [target]
