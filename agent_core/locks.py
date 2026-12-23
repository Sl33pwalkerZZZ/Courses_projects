"""Exclusive non-blocking process lock on an open descriptor (POSIX flock / Windows msvcrt)."""
import os

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

_REGION = 1 << 30  # Outside real content: Windows byte locks also block reads/writes.


def try_lock(fd):
    if fcntl:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False
    position = os.lseek(fd, 0, os.SEEK_CUR)
    try:
        os.lseek(fd, _REGION, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        return True
    except OSError:
        return False
    finally:
        os.lseek(fd, position, os.SEEK_SET)


def unlock(fd):
    if fcntl:
        fcntl.flock(fd, fcntl.LOCK_UN)
        return
    os.lseek(fd, _REGION, os.SEEK_SET)
    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
