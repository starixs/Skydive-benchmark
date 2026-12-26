from pathlib import Path
print("READY" if Path("config.json").exists() else "缺少 config.json")
