"""Record hashes only when intentionally rebuilding this local fixture set."""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent
if __name__=='__main__':
    out={f.relative_to(P).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((P/'cases').glob('*/input/*')) if f.is_file() and not f.name.startswith('.')}
    if len(out)!=31:raise RuntimeError('Expected exactly 31 challenge artifacts and prompt files')
    (P/'inputs.sha256.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
