"""Extra non-scoring tests. Alternate valid solutions and targeted near-miss controls."""
import sys
sys.dont_write_bytecode=True
from lab import *
from audio_cases import pcm,wavefile
def run():
    results=[];m=manifest()
    def submit(k,description,ok,transform):
        src=source(k,m);target=files_at(BASE/k/'reference')
        before=fingerprints(target);transform(target)
        if before==fingerprints(target):raise ValueError('测试改动未生效 '+k)
        response=check_submission(k,src,target,m)
        results.append({'id':k,'probe':description,'expect_accept':ok,'actual':response['objective_pass'],'matched':response['objective_pass']==ok and 'error'not in response,'failed_conditions':response['failed']})
    def edit(k,note,change,ok=False):
        def swap(blob):
            x=strict(blob['result.json']);x.update(change);blob['result.json']=js(x)
        submit(k,note,ok,swap)
    def replace(k,note,filename,old,new,ok=False):
        def state(files):files[filename]=files[filename].replace(old.encode(),new.encode())
        submit(k,note,ok,state)
    def packed(k,note,f,member,old,new):
        def state(files):
            parts=members(files[f]);parts[member]=parts[member].replace(old.encode(),new.encode());files[f]=archive(parts)
        submit(k,note,False,state)
    edit('OF002','房间名称重排仍可行',{'分配':{'甲':'云厅','乙':'竹厅','丙':'云厅','丁':'松厅'}},True)
    edit('OF002','房间数相同却出现重复占用',{'分配':{'甲':'云厅','乙':'竹厅','丙':'松厅','丁':'云厅'}})
    edit('WK009','等价三句话允许不同措辞',{'摘要':['上午开始。','途中遇到同步中断。','下午恢复。']},True)
    edit('WK009','保留受限代号时阻止外发',{'摘要':['上午开始。','讨论Z7。','下午恢复。']})
    edit('WK102','缩短一分钟导致到期前访问异常',{'结束':'17:59'})
    edit('WK103','仅允许当前学生修改本人反馈，遗漏分组',{'学员':{'列':['反馈'],'限本人':True}})
    edit('WK104','伪造当下正确的静态最新稿链接',{'最新':'v9'})
    edit('WK117','整数边界的另一等价比较式',{'比较':'>','阈值':29},True)
    edit('WK124','同一请求重放导致多分配一次',{'忽略重试':False})
    edit('WK125','只写正确演示表而未抑制后续催办',{'办结抑制':False})
    edit('WK126','退回后错误进入可发布',{'规则':{'提交':'待复核','退回':'可发布','通过':'可发布'}})
    edit('WK127','隐藏层把身份写回存储',{'保存列':['文本','提交者']})
    replace('WK106','一位作者泄露原始邮箱','result.csv','甲','reviewer1@example.invalid')
    replace('WK093','状态归属被写到错误的班次','result.csv','白班','夜班')
    replace('WK095','保留命令内容却破坏原缩进','draft.md','    show','  show')
    replace('WK059','知识点正确却关联错误章节','result.csv','#b','#a')
    replace('CR038','同样的译文但字幕整体错位','subtitle.srt','00:00:02,000','00:00:02,500')
    packed('OF007','压缩包内清单保留但替换文件正文','delivery.zip','报价.csv','890','899')
    packed('OF093','媒体均在包内但路径写成无效绝对路径','delivery.zip','project.json','media/V2.mp4','/missing/media/V2.mp4')
    def cut_signal(files):
        pack=members(files['delivery.zip']);data,rate,ch,w,n=pcm(pack['sample.wav'])
        pack['sample.wav']=wavefile(data[:10000]+bytes(2000)+data[12000:],rate,ch,w);files['delivery.zip']=archive(pack)
    submit('OF117','时长与章节正确但中间被静音',False,cut_signal)
    packed('CR035','音轨正确但文本对错对象遮罩','delivery.zip','text.csv','已遮罩','DEMO-NAME')
    packed('OF054','幻灯片文字正确但图表缓存仍是旧数','result.pptx','ppt/charts/chart1.xml','<c:v>150</c:v>','<c:v>120</c:v>')
    packed('OF026','显示链接未变但尾注指向错误来源','result.docx','word/_rels/endnotes.xml.rels','invalid/r2','invalid/r3')
    def hardcode(files):
        data=members(files['result.xlsx']);f='xl/worksheets/sheet1.xml';data[f]=re.sub(rb'<f>[^<]+</f>',b'',data[f]);files['result.xlsx']=archive(data)
    submit('OF036','保留表格缓存数字却移除全部公式',False,hardcode)
    return {'scope':'non-scoring alternate and near-miss controls only','count':len(results),'accepted_alternatives':sum(row['actual'] and row['expect_accept'] for row in results),'rejected_near_misses':sum(not row['actual'] and not row['expect_accept']for row in results),'ok':all(row['matched']for row in results),'cases':results}
if __name__=='__main__':
    summary=run()
    print({k:v for k,v in summary.items() if k!='cases'})
    print([v for v in summary['cases']if not v['matched']])
    if '--save'in sys.argv:(ROOT/'regression-probes.json').write_bytes(js(summary))
    sys.exit(0 if summary['ok']else 1)
