"""Optional quality check: regenerate PDF views from trusted synthetic fixtures only."""
from core import *
import os,tempfile,shutil,subprocess,sys
def build(root,save_bundled=False):
    import fitz
    files=[]
    for folder,extension in [('ppt','pptx'),('word','docx'),('xlsx','xlsx')]:
        area=root/folder
        for f in sorted(area.glob('*.pdf')):
            key,kind=f.stem.split('-')
            d=fitz.open(f);actual=ROOT/'cases'/key/kind/('input.'+extension if kind=='input'else'result.'+extension)
            if actual.read_bytes()!=f.with_suffix('.'+extension).read_bytes():raise ValueError('office copy mismatch '+key)
            if not len(d):raise ValueError('empty rendering '+key)
            files.append({'file':actual.relative_to(ROOT).as_posix(),'sha256':sha(actual.read_bytes()),'pages':len(d),'pages_with_text':sum(bool(p.get_text().strip())for p in d)})
            if save_bundled and kind!='input':
                if key in ['WK038','WK039','WK040','WK044','OF022','OF027']:shutil.copyfile(f,actual.with_name('preview.pdf'))
                if key=='OF046':shutil.copyfile(f,actual.with_name('print.pdf'))
    if len(files)!=103:raise ValueError('incomplete office exports')
    report={'scope':'one local pass of supplied office controls, not submissions','files':len(files),'pages':sum(f['pages']for f in files),'formats':dict(Counter(Path(x['file']).suffix for x in files)),'details':files}
    (ROOT/'render-audit.json').write_bytes(js(report))
    return report
def export(root,save=False):
    version=subprocess.check_output(['soffice','--version'],text=True).strip()
    env=os.environ.copy()
    if Path('/System/Library/Fonts').exists():
        cache=root/'fontcache';cache.mkdir()
        cfg=root/'fonts.conf';cfg.write_text(f'<?xml version="1.0"?><fontconfig><dir>/System/Library/Fonts</dir><cachedir>{escape(str(cache))}</cachedir></fontconfig>')
        env.update(FONTCONFIG_FILE=str(cfg),SAL_FONTPATH='/System/Library/Fonts')
    for ext,folder in [('pptx','ppt'),('docx','word'),('xlsx','xlsx')]:
        d=root/folder;d.mkdir()
        for f in (ROOT/'cases').glob('*/*/*.'+ext):
            dest=d/(f.parent.parent.name+'-'+f.parent.name+'.'+ext)
            shutil.copyfile(f,dest)
        subprocess.run(['soffice','-env:UserInstallation='+(root/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',str(d),*map(str,d.glob('*.'+ext))],env=env,check=True,timeout=440,capture_output=True)
    if save:
        subprocess.run([sys.executable,'-B',str(ROOT/'create_handout.py'),str(root/'ppt/OF074-input.pdf')],check=True)
    result=build(root,save);print(version,result['files'],result['pages'])
if __name__=='__main__':
    with tempfile.TemporaryDirectory()as d:export(Path(d),'--attach' in sys.argv)
