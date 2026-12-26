"""Optional independent office-engine checks on shipped controls only, never submitted files."""
from core import *
import openpyxl,subprocess,tempfile
def probe(folder):
    src=folder/'inputs';out=folder/'results';src.mkdir();out.mkdir()
    ids=(36,41,44,48,52)
    for k in ids:
        s=openpyxl.load_workbook(ROOT/f'cases/OF{k:03}/reference/result.xlsx');w=s.active
        if k==36:w['A3']='丙';s['会员价']['B2']=9
        if k==41:w['B3']=8
        if k==44:s['日汇率']['B3']=7.32
        if k==48:s['假日']['A2']=s['交付']['A2'].value
        if k==52:w['B3']=15;w['B5']=500
        s.save(src/f'OF{k:03}.xlsx')
    subprocess.run(['soffice','-env:UserInstallation='+(folder/'profile').as_uri(),'--headless','--convert-to','xlsx','--outdir',str(out),*map(str,src.glob('*.xlsx'))],timeout=145,capture_output=True,check=True)
    result={}
    cases={36:('C2 C3 C4',[27,'待核价',27]),41:('D2 D3 D4',[2,10,14]),44:('D2',[732]),48:('D2',[5]),52:('B2 B3 B4 C2 C3 C4',[8,15,10,11,11,11])}
    for k in ids:
        w=openpyxl.load_workbook(out/f'OF{k:03}.xlsx',data_only=True)
        sheet=w.worksheets[-1 if k==52 else 0];fields,wanted=cases[k];observed=[sheet[f].value for f in fields.split()]
        verdict=all(math.isclose(float(v),float(t),abs_tol=.0001)if type(t)in(float,int)else v==t for v,t in zip(observed,wanted))
        result[f'OF{k:03}']={'cells':fields,'expected':wanted,'actual':observed,'ok':verdict}
    return result
if __name__=='__main__':
    with tempfile.TemporaryDirectory()as folder:result=probe(Path(folder))
    print(json.dumps(result,ensure_ascii=False))
    if not all(v['ok'] for v in result.values()):raise ValueError('recalculation mismatch')
    (ROOT/'book-recalculation.json').write_bytes(js(result))
