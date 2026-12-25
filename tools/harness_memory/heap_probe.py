"""Heap split of the running process: bytes in use vs freed but kept by glibc (mallinfo2, glibc >= 2.33).
start(path): a daemon thread appends one line every `every` s; it only reads, it never trims.
finish(path): at exit, one line before and one after malloc_trim(0): what trimming returns to the system."""
import atexit
import ctypes
import threading
import time


class _M(ctypes.Structure):
    _fields_ = [(n, ctypes.c_size_t) for n in
                "arena ordblks smblks hblks hblkhd usmblks fsmblks uordblks fordblks keepcost".split()]


_libc = ctypes.CDLL("libc.so.6")
_libc.mallinfo2.restype = _M


def _rss_mb():
    with open("/proc/self/status", encoding="ascii") as fh:
        return next(int(x.split()[1]) // 1024 for x in fh if x.startswith("VmRSS"))


def _line(path, tag, t0):
    m = _libc.mallinfo2()
    v = [round(time.time() - t0), _rss_mb()] + [x >> 20 for x in (m.arena, m.uordblks, m.fordblks, m.hblkhd)]
    with open(path, "a", encoding="ascii") as fh:
        fh.write("\t".join(map(str, [tag] + v)) + "\n")


def finish(path, t0):
    _line(path, "end", t0)
    _libc.malloc_trim(0)
    _line(path, "end_trimmed", t0)


def start(path, every=10):
    t0 = time.time()
    with open(path, "w", encoding="ascii") as fh:
        fh.write("tag\ts\trss\tarena\tin_use\tfree_kept\tmmapped\n")

    def loop():
        while True:
            _line(path, "run", t0)
            time.sleep(every)
    threading.Thread(target=loop, daemon=True).start()
    atexit.register(finish, path, t0)
