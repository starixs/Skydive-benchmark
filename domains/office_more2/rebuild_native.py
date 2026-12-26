"""Rebuild the optional native controls in a clean, isolated copy. No in-place overwrite."""
import sys,os,shutil,subprocess,argparse
from pathlib import Path
root=Path(__file__).resolve().parent
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Create an independent copy of the experiment with rebuilt controls.')
    p.add_argument('out',type=Path);p.add_argument('--office-python',default=sys.executable);a=p.parse_args()
    dest=a.out.resolve();dest.mkdir(parents=True,exist_ok=False)
    for f in root.iterdir():
        if f.name=='selected.jsonl' or f.suffix in ['.py','.cjs','.txt','.md']:shutil.copyfile(f,dest/f.name)
    def run(name,*args,office=False):
        print('Running',name,flush=True)
        subprocess.run([a.office_python if office else sys.executable,'-B',name+'.py',*args],cwd=dest,check=True)
    for name in ['generate_documents','generate_slides','generate_books']:run(name,office=True)
    run('render_audit','--attach')
    run('verify_book_changes')
    for name in ['generate_video','generate_masters','generate_motion']:run(name)
    run('lab','build');run('lab','selftest','--report','validation.json');run('regression_probes','--save');run('index')
