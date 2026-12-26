"""Read-only preflight for a frozen directory. No candidate imports or subprocesses."""
from pathlib import Path
import json
import os
import stat
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from trusted_demo import IDS, public_files

def inspect_public(sid,folder):
    expected=public_files(sid)
    writable={"solution.py"}
    if sid=="CD001":writable.add("verify_cases.json")
    fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if set(os.listdir(fd))!=set(expected):
            return False
        for filename, original in expected.items():
            data=os.stat(filename,dir_fd=fd,follow_symlinks=False)
            if not stat.S_ISREG(data.st_mode) or data.st_nlink!=1 or data.st_size>32768 or data.st_mode&0o7111:
                return False
            if filename in writable: continue
            item=os.open(filename,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=fd)
            with os.fdopen(item,"rb") as f:
                current=os.fstat(f.fileno())
                if (current.st_ino,current.st_dev)!=(data.st_ino,data.st_dev) or f.read(32769)!=original.encode("utf-8"):
                    return False
        return True
    except OSError:
        return False
    finally:
        os.close(fd)

if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1] not in IDS:raise SystemExit("用法为 preflight.py 种子编号 冻结的工程目录")
    try:ok=inspect_public(sys.argv[1],Path(sys.argv[2]))
    except OSError:ok=False
    print(json.dumps({"seed":sys.argv[1],"file_boundary_pass":ok,"functional_pass":None,"candidate_executed":False}))
    sys.exit(0 if ok else 1)
