"""Publish complete generated files using a same-directory atomic replacement."""
import os
from pathlib import Path
import re
import tempfile
import time


def filename_token(value):
    return re.sub(r'[^A-Za-z0-9_.-]', '_', str(value))[:100].strip('.') or 'claim'


def write_bytes(path, content):
    target = Path(path).resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix=f'.{target.name}.',suffix='.tmp',delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        for attempt in range(11):
            try:
                os.replace(temporary,target)
                return target
            except PermissionError:
                if attempt == 10: raise
                time.sleep(.05)
    finally:
        if temporary is not None and temporary.exists():
            if temporary.resolve().parent != target.parent:
                raise RuntimeError('Temporary output escaped its destination')
            temporary.unlink()


def write_immutable_bytes(path, content):
    """Publish once, across processes, without replacing a reader's open file.

    The same-directory hard link publishes fully flushed bytes atomically on
    NTFS. Concurrent generators keep the first complete file. Callers include
    the source/rate/render version in the filename when the content changes.
    """
    target = Path(path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=f'.{target.name}.', suffix='.tmp', delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        try:
            os.link(temporary, target)
        except FileExistsError:
            pass
        return target
    finally:
        if temporary.resolve().parent != target.parent:
            raise RuntimeError('Temporary output escaped its destination')
        temporary.unlink()
