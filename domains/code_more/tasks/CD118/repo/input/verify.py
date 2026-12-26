from pathlib import Path
print("CHECKED" if Path("fixture.csv").exists() else "缺少 fixture.csv")
