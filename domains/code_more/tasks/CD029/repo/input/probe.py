import os

def replay(data):
    expected = sum(bool(row) for row in data.splitlines())
    if os.environ.get("READER_VERSION", "candidate") == "stable":
        return 0
    if not data:
        return 1  # 模拟候选版遇到空文件的错误退出
    return int(len(data.splitlines()) != expected)
