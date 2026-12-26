"""Optional offline XLSX fixture construction, never part of candidate execution."""
from core import *
import xlsxwriter
def pivot(path,label):
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill
    import openpyxl.pivot.table as pt
    import openpyxl.pivot.cache as pc
    import openpyxl.pivot.record as pr
    wb=Workbook();ws=wb.active;ws.title='明细'
    rows=[['门店','销售额','毛利'],['东店',80,20],['东店',120,25],['西店',160,60]]
    for row in rows:ws.append(row)
    if label!='input':
        good=label=='reference';num=2 if good else 1
        view=wb.create_sheet('透视')
        fields=[pc.CacheField(name='门店',sharedItems=pc.SharedItems(_fields=[pc.Text(v='东店'),pc.Text(v='西店')],containsString=True))]
        for j in [1,2]:
            fields.append(pc.CacheField(name=rows[0][j],sharedItems=pc.SharedItems(containsNumber=True,containsInteger=True,containsString=False)))
        cache=pc.CacheDefinition(cacheSource=pc.CacheSource(type='worksheet',worksheetSource=pc.WorksheetSource(ref='A1:C4',sheet='明细')),cacheFields=fields,saveData=True,enableRefresh=True,refreshOnLoad=False,recordCount=3,createdVersion=6,refreshedVersion=6)
        cache.records=pr.RecordList(r=[pr.Record(_fields=[pr.Index(v=0 if who=='东店' else 1),pr.Number(v=amount),pr.Number(v=profit)])for who,amount,profit in rows[1:]])
        pos=[1,0] if good else[0,1]
        pivots=[pt.PivotField(axis='axisRow',items=[pt.FieldItem(x=j)for j in pos]+[pt.FieldItem(t='default')],showAll=False)] + [pt.PivotField(dataField=j==num,showAll=False) for j in (1,2)]
        tbl=pt.TableDefinition(name='StoreSummary',cacheId=1,dataCaption='值',grandTotalCaption='全店总计',location=pt.Location(ref='A1:B4',firstHeaderRow=1,firstDataRow=1,firstDataCol=1),pivotFields=pivots,rowFields=[pt.RowColField(x=0)],rowItems=[pt.RowColItem(x=[pt.Index(v=0)]),pt.RowColItem(x=[pt.Index(v=1)]),pt.RowColItem(t='grand',x=[pt.Index(v=0)])],colItems=[pt.RowColItem(t='data',x=[pt.Index(v=0)])],dataFields=[pt.DataField(name=rows[0][num]+'合计',fld=num,subtotal='sum')],rowGrandTotals=True,colGrandTotals=True,pivotTableStyleInfo=pt.PivotTableStyle(name='PivotStyleLight16',showRowHeaders=True,showColHeaders=True))
        tbl.cache=cache;view.add_pivot(tbl)
        for row in ([['门店','毛利合计'],['西店',60],['东店',45],['全店总计',105]]if good else [['门店','销售额合计'],['东店',200],['西店',160],['全店总计',360]]):view.append(row)
    for sh in wb:
        for k in 'ABC':sh.column_dimensions[k].width=20
        for cell in sh[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='134C59')
    wb.save(path)
def book(n,label):
    d=ROOT/'cases'/f'OF{n:03d}'/label;d.mkdir(exist_ok=True,parents=True);orig=label=='input';good=label=='reference'
    dest=d/('input.xlsx'if orig else'result.xlsx')
    if n==39:return pivot(dest,label)
    b=xlsxwriter.Workbook(str(dest));bh=b.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#0F495A','valign':'vcenter'});num=b.add_format({'num_format':'0.00','bg_color':'#D7F0E7'});dt=b.add_format({'num_format':'yyyy-mm-dd','bg_color':'#EBF4F1'})
    def sheet(title,rows):
        s=b.add_worksheet(title);s.set_column('A:E',18);s.freeze_panes(1,0);s.set_landscape();s.fit_to_pages(1,1);s.hide_gridlines(2)
        for j,row in enumerate(rows):
            s.set_row(j,23);s.write_row(j,0,row,bh if not j else None)
        return s
    if n==36:
        w=sheet('订单',[['产品','数量','金额'],['甲',3],['乙',2],['总计']])
        for name,vals in [('标准价',(10,20)),('会员价',(8,18))]:sheet(name,[['产品','单价'],['甲',vals[0]],['乙',vals[1]]])
        if not orig:
            key='会员价'if good else'标准价'
            for r,v in enumerate(([24,36]if good else[30,40]),2):w.write_formula('C'+str(r),f'=IFERROR(VLOOKUP(A{r},\'{key}\'!$A$2:$B$3,2,FALSE)*B{r},"待核价")',num,v)
            w.write_formula('C4','=SUM(C2:C3)',num,60 if good else 70)
    elif n==41:
        w=sheet('计划',[['月','新增','目标'],['一月',2,4],['二月',3,7],['三月',4,10]])
        for r,v in enumerate([2,5,9],2):w.write_formula('D'+str(r),f'=SUM($B$2:B{r})',None,v)
        w.write('D1','累计',bh)
        line=b.add_chart({'type':'line'})
        line.add_series({'name':'目标','categories':'=计划!$A$2:$A$4','values':'=计划!$C$2:$C$4','line':{'color':'#9EADBA','width':2}})
        if not orig:
            col='D'if good else'B';val=9 if good else 4
            line.add_series({'name':'累计完成'if good else'每月新增','categories':'=计划!$A$2:$A$4','values':f'=计划!${col}$2:${col}$4'.replace('${col}', '$'+col),'line':{'color':'#117468','width':3},'marker':{'type':'circle','size':7},'data_labels':{'value':True,'custom':[{'delete':True},{'delete':True},{'value':str(val)}]}})
        line.set_title({'name':'完成进度与目标'});w.insert_chart('A7',line)
    elif n==44:
        w=sheet('订单',[['原币金额','交易日','入账日','折算金额','采用日期'],[100]])
        dates=[datetime(2027,4,3),datetime(2027,4,4)]
        r=sheet('日汇率',[['日期','折算率']])
        for j,at in enumerate(dates):
            w.write_datetime(1,j+1,at,dt);r.write_datetime(j+1,0,at,dt);r.write(j+1,1,[7.10,7.18][j],num)
        if not orig:
            src='C2'if good else'B2'
            w.write_formula('D2',f"=A2*VLOOKUP({src},'日汇率'!$A$2:$B$3,2,FALSE)",num,718 if good else 710)
            w.write_formula('E2','='+src,dt,(dates[int(good)]-datetime(1899,12,30)).days)
    elif n==48:
        w=sheet('交付',[['开单日','承诺天数','交付日','自然跨度'],[None,3]])
        start=datetime(2027,4,8);w.write_datetime('A2',start,dt)
        cal=sheet('假日',[['假日日期']]);cal.write_datetime('A2',datetime(2027,4,12),dt)
        if not orig:
            days=6 if good else 3;end=(start-datetime(1899,12,30)).days+days
            w.write_formula('C2',"=WORKDAY(A2,B2,'假日'!$A$2:$A$2)"if good else'=A2+B2',dt,end)
            w.write_formula('D2','=C2-A2',None,days)
    elif n==52:
        w=sheet('实验',[['周次','观测值','类型'],['第一周',8,'有效'],['第二周',12,'有效'],['第三周',10,'有效'],['第四周',90,'演练']])
        if not orig:
            g=sheet('图页',[['时间','观测值','平均线']])
            vals=[8,12,10] if good else [8,12,10,90];length=1+len(vals)
            for j,v in enumerate(vals,2):
                g.write_formula(f'A{j}',f"='实验'!A{j}",None,['第一周','第二周','第三周','第四周'][j-2])
                g.write_formula(f'B{j}',f"='实验'!B{j}",None,v)
                g.write_formula(f'C{j}',f'=AVERAGE($B$2:$B${length})',None,sum(vals)/len(vals))
            bar=b.add_chart({'type':'column'});line=b.add_chart({'type':'line'})
            bar.add_series({'name':'观测','categories':['图页',1,0,len(vals),0],'values':['图页',1,1,len(vals),1],'fill':{'color':'#156B66'}})
            line.add_series({'name':'平均','categories':['图页',1,0,len(vals),0],'values':['图页',1,2,len(vals),2],'line':{'color':'#CF652E','width':2.5}})
            bar.combine(line);bar.set_title({'name':'有效观测及均值'if good else'全部观测及均值'});g.insert_chart('A8',bar)
    elif n==46:
        w=sheet('出库',[['单号','班次','库位','品名','件数','单位','内部成本']]+[[f'W{j:02d}','白班'if j<=30 else'夜班',f'L{j%6}','装订夹',j%9+1,'盒',800+j]for j in range(1,61)])
        if not orig:
            w.print_area('A32:F61'if good else'A1:F31');w.repeat_rows(0);w.set_footer('&C仓库留存');w.set_paper(9)
    b.close()
    if n==41 and not orig:
        z=members(dest.read_bytes());ch='xl/charts/chart1.xml'
        head,sep,tail=z[ch].partition(b'<c:dLbls>')
        z[ch]=head+sep+re.sub(rb'<c:tx><c:rich>.*?</c:rich></c:tx>(?=<c:showVal)',b'',tail)
        dest.write_bytes(archive(z))
if __name__=='__main__':
    for n in [36,39,41,44,46,48,52]:
        for mode in ['input','reference','negative']:book(n,mode)
