"""Native spreadsheet object evaluation without opening a candidate in Office."""
from core import *
class Book:
    def __init__(self,raw):
        self.parts=members(raw);self.book=xml(self.parts['xl/workbook.xml']);self.sheets=[v.get('name')for v in self.book.findall('{*}sheets/{*}sheet')]
        if any(('externalLinks'in n or 'vbaproject'in n.lower())for n in self.parts):raise ValueError('应使用离线工作簿')
        self.shared=[]
        if 'xl/sharedStrings.xml'in self.parts:self.shared=[''.join(v.text or''for v in x.findall('.//{*}t'))for x in xml(self.parts['xl/sharedStrings.xml'])]
        self.cells=[];self.fx=[];self.tabs=[]
        for j in range(len(self.sheets)):
            tab=xml(self.parts[f'xl/worksheets/sheet{j+1}.xml']);self.tabs.append(tab);vals={};expr={}
            for cell in tab.findall('.//{*}c'):
                ref=cell.get('r');v=cell.findtext('{*}v');f=cell.findtext('{*}f');kind=cell.get('t','n')
                if kind=='s':v=self.shared[int(v)]
                elif kind=='inlineStr':v=''.join(n.text or ''for n in cell.findall('.//{*}t'))
                elif kind=='n'and v is not None:v=float(v)
                if f:expr[ref]=f.replace("'",'').replace('$','').replace(' ','').upper()
                if v is not None:vals[ref]=v
            self.cells.append(vals);self.fx.append(expr)
    def chart(self):
        root=xml(self.parts['xl/charts/chart1.xml'])
        data=[(s.findtext('{*}tx/{*}v'),s.findtext('{*}val/{*}numRef/{*}f'),[float(v.text)for v in s.findall('{*}val/{*}numRef/{*}numCache/{*}pt/{*}v')])for s in root.findall('.//{*}ser')]
        return root,data

def test(n,inp,out):
    prior=Book(inp['input.xlsx']);after=Book(out['result.xlsx']);f=after.fx[0];first=after.cells[0]
    def keep():
        return all(all(after.cells[j].get(ref)==value for ref,value in sheet.items())for j,sheet in enumerate(prior.cells))
    checks={'原有单元格不变':keep(),'原始页签位置保留':after.sheets[:len(prior.sheets)]==prior.sheets}
    if n==36:
        inventory=prior.cells[2];prices={inventory['A'+str(i)]:inventory['B'+str(i)] for i in (2,3)}
        vals=[first['B'+str(i)]*prices[first['A'+str(i)]] for i in (2,3)]
        checks['会员价匹配及金额']=all(first['C'+str(i)]==vals[i-2]for i in [2,3])and first['C4']==sum(vals)
        checks['精确查找、未知商品与动态合计']=all(f.get('C'+str(i))==f'IFERROR(VLOOKUP(A{i},会员价!A2:B3,2,FALSE)*B{i},"待核价")' for i in (2,3)) and f.get('C4')=='SUM(C2:C3)'
    elif n==39:
        fields=xml(after.parts['xl/pivotTables/pivotTable1.xml']);cache=xml(after.parts['xl/pivotCache/pivotCacheDefinition1.xml'])
        records=xml(after.parts['xl/pivotCache/pivotCacheRecords1.xml'])
        agg=defaultdict(float)
        for i in range(2,5):agg[first['A'+str(i)]]+=first['C'+str(i)]
        expect=sorted(agg.items(),key=lambda e:-e[1]);values=after.cells[1]
        checks['按毛利降序且含全店总计']=[(values[f'A{i}'],values[f'B{i}'])for i in [2,3]]==expect and values['B4']==sum(agg.values())
        summary=fields.find('.//{*}dataField')
        checks['原生透视聚合字段与缓存']=summary.get('fld')=='2' and summary.get('subtotal')=='sum' and cache.find('.//{*}worksheetSource').get('ref')=='A1:C4' and len(records.findall('{*}r'))==3
    elif n==41:
        x,series=after.chart()
        sums=[];acc=0
        for i in (2,3,4):
            acc+=first[f'B{i}'];sums.append(acc)
        checks['原有目标与累计线']=len(series)==2 and series[0]==('目标','计划!$C$2:$C$4',[4,7,10]) and series[1]==('累计完成','计划!$D$2:$D$4',sums)
        checks['源序列通过公式动态累计']=all(f.get('D'+str(i))==f'SUM(B2:B{i})'for i in [2,3,4])
        last=x.findall('.//{*}ser')[-1]
        visible=[node.find('{*}idx').get('val') for node in last.findall('.//{*}dLbl') if node.find('{*}delete')is None and node.find('{*}showVal')is not None]
        checks['仅末项动态标签']=visible==['2']and last.find('.//{*}dLbl/{*}tx')is None
    elif n==44:
        table=prior.cells[1];rates={table['A'+str(i)]:table['B'+str(i)]for i in [2,3]}
        checks['采用入账日期与精确汇率']=first['E2']==first['C2'] and abs(first['D2']-first['A2']*rates[first['C2']])<1e-5
        checks['日期键及原生动态查找']=f.get('D2')=='A2*VLOOKUP(C2,日汇率!A2:B3,2,FALSE)'and f.get('E2')=='C2'
        cell=after.tabs[0].find(".//{*}c[@r='D2']");st=xml(after.parts['xl/styles.xml']);num=st.find('{*}cellXfs')[int(cell.get('s'))].get('numFmtId')
        checks['保留两位小数']=num=='2'or any(e.get('numFmtId')==num and e.get('formatCode')=='0.00'for e in st.findall('.//{*}numFmt'))
    elif n==46:
        import fitz
        names={v.get('name'):v.text for v in after.book.findall('.//{*}definedName')};doc=fitz.open(stream=out['print.pdf'],filetype='pdf')
        t=''.join(page.get_text() for page in doc)
        checks['限定夜班列区、重复表头']=names.get('_xlnm.Print_Area','').endswith('$A$32:$F$61')and names.get('_xlnm.Print_Titles','').endswith('$1:$1')
        checks['横向单页及库房页脚']=len(doc)==1 and doc[0].rect.width>doc[0].rect.height and '仓库留存'in t and '单号'in t
        checks['逐条互证且不泄露成本']=re.findall(r'W\d\d',t)==[first[f'A{i}'] for i in range(32,62)]and '成本'not in t and '白班'not in t
    elif n==48:
        origin=date(1899,12,30);deadline=origin+timedelta(days=first['A2']);left=first['B2'];holiday=origin+timedelta(days=prior.cells[1]['A2'])
        while left:
            deadline+=timedelta(days=1)
            if deadline.weekday()<5 and deadline!=holiday:left-=1
        checks['重算工作日和自然跨度']=first['C2']==(deadline-origin).days and first['D2']==first['C2']-first['A2']
        checks['公式关联假日表']=f.get('D2')=='C2-A2'and f.get('C2','').endswith('WORKDAY(A2,B2,假日!A2:A2)')
    elif n==52:
        root,series=after.chart();known=[first[f'B{i}']for i in range(2,6)if first[f'C{i}']=='有效']
        average=sum(known)/len(known)
        checks['实际柱和均线数值']=series[0][2]==known and series[1][2]==[average]*len(known)
        checks['组合同源图']=root.find('.//{*}barChart')is not None and root.find('.//{*}lineChart')is not None and all(x[1].endswith('$4') for x in series)
        checks['源数据替换后公式仍使用有效区间']=all(after.fx[1].get(f'C{i}')=='AVERAGE(B2:B4)' and after.fx[1].get(f'B{i}')==f'实验!B{i}' for i in range(2,5))
    return checks
for n,caption in [(36,'会员价动态查找和缺价分支'),(39,'原生透视表、汇总值与缓存关系'),(41,'累计序列、图例与尾点标签'),(44,'按日期换算和两位小数显示'),(46,'打印区、重复表头和导出内容'),(48,'工作日函数与假日引用'),(52,'柱形、均值线及动态源范围')]:
    spec='交 result.xlsx，基于原始样本页签和字段顺序编辑，使用原生公式或图表，需附重算后的缓存。'
    spec+= {36:'订单 C2 至 C4，使用 IFERROR 和精确 VLOOKUP。',39:'创建透视页 A1 至 B4，按门店分组。',41:'图表使用已有计划表，标签只显示动态尾点。',44:'D2 用精确 VLOOKUP，E2 保存汇率日期。',46:'另交实际导出的 print.pdf，横向一页。',48:'C2 用 WORKDAY，D2 作日期差。',52:'图页 A 至 C 列为时间、观测值、平均线，AVERAGE 引用可见观测。'}[n]
    register(f'OF{n:03d}',caption,spec,'脚本读取 OOXML 结构和现有数据。重算记录为已交样件的一次独立抽查。其他等价公式和重排后格式需人工复核。',lambda i,o,n=n:test(n,i,o),None,'XLSX 原生对象','result.xlsx')
