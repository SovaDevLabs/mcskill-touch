"""Keep ownership of the official updater, launcher and game across fork/exec."""
import ctypes
import os
import subprocess
import sys

libc = ctypes.CDLL(None, use_errno=True)
if libc.prctl(36, 1, 0, 0, 0) != 0:  # Linux PR_SET_CHILD_SUBREAPER
    raise OSError(ctypes.get_errno(), "prctl")
starter = subprocess.Popen(sys.argv[1:])
status = 0
while True:
    try:
        pid, result = os.wait()
    except ChildProcessError:
        break
    if pid == starter.pid:
        starter.returncode = os.waitstatus_to_exitcode(result)
        status = starter.returncode
sys.exit(status if status >= 0 else 128 - status)
