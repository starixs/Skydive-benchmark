"""Build small, reproducible OpenXML workbooks. No submitted formula goes to a calculator."""
from common import *
from xml.sax.saxutils import escape,quoteattr
from xml.etree import ElementTree as ET
from zipfile import ZipFile,ZipInfo,ZIP_STORED

NS="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKGR="http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT="http://schemas.openxmlformats.org/package/2006/content-types"
PREFIX='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
STYLE=f"""<styleSheet xmlns="{NS}">
<fonts count="2"><font><sz val="11"/><name val="Arial"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Arial"/></font></fonts>
<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF17575B"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="2"><border/><border><left style="thin"><color rgb="FFD4E0E0"/></left><right style="thin"><color rgb="FFD4E0E0"/></right><top style="thin"><color rgb="FFD4E0E0"/></top><bottom style="thin"><color rgb="FFD4E0E0"/></bottom></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/><xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/></cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
<dxfs count="1"><dxf><fill><patternFill patternType="solid"><fgColor rgb="FFFFA940"/><bgColor rgb="FFFFA940"/></patternFill></fill></dxf></dxfs>
</styleSheet>"""

def requires_edit(n,c):return n in (53,54,59) or (n==60 and c)

def validate_edit(n,c,edit,f):
    if not requires_edit(n,c):
        need(edit is None,"unexpected_edit")
        return
    need(type(edit)is dict,"edit_schema")
    if n==53:
        need(set(edit)=={"range","operator","threshold","color"}and edit["range"]=="B2:B5" and type(edit["threshold"])is int
             and edit["threshold"]==5 and edit["color"]=="orange"and edit["operator"]==choice(c,"lt","le"),"format_rule")
    if n==54:
        need(set(edit)=={"first","fill"} and edit["fill"]=="B2:B4" and isinstance(edit["first"],str),"copy_range")
        m=re.fullmatch(r"\$?A2\*\$F\$([12])",edit["first"].upper().replace(" ","").removeprefix("="))
        need(m and int(m[1])==1+int(c),"absolute_reference")
    if n==59:
        expected=doc_set(table(f["dictionary.csv"])[int(c)]["允许项"])
        need(set(edit)=={"range","choices"}and edit["range"]=="D2:D4"and edit["choices"]==expected,"validation_choices")
    if n==60:
        need(set(edit)=={"E2","B3"}and edit["E2"]in ("B2+C2-D2","C2+B2-D2")and edit["B3"]=="E2","carry_forward")

def cell(addr,v,heading):
    sty="1"if heading else"2"
    start=f'<c r="{addr}" s="{sty}"'
    if type(v)is tuple:
        formula,number=v
        return start+"><f>"+escape(formula)+"</f><v>"+str(number)+"</v></c>"
    if type(v)in (int,float,Decimal):return start+"><v>"+str(v)+"</v></c>"
    if v=="":return start+"/>"
    return start+' t="inlineStr"><is><t xml:space="preserve">'+escape(str(v))+"</t></is></c>"

def sheet(rows,extra=""):
    cols=max(len(r)for r in rows);need(cols<=26,"sheet_limits")
    payload=f'<worksheet xmlns="{NS}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
    payload+='<cols>'+''.join(f'<col min="{i}" max="{i}" width="23" customWidth="1"/>'for i in range(1,cols+1))+'</cols><sheetData>'
    for i,row in enumerate(rows,1):
        payload+=f'<row r="{i}" ht="{28 if i==1 else 23}" customHeight="1">'
        payload+="".join(cell(chr(65+j)+str(i),v,i==1 and type(v)is str)for j,v in enumerate(row))
        payload+='</row>'
    return payload+'</sheetData>'+extra+'</worksheet>'

def xlsx(sheets):
    books=[];links=[];types=[];parts={"xl/styles.xml":STYLE}
    for i,(name,xml)in enumerate(sheets,1):
        filename=f"worksheets/sheet{i}.xml"
        books.append(f'<sheet name={quoteattr(name)} sheetId="{i}" r:id="rId{i}"/>')
        links.append(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="{filename}"/>')
        types.append(f'<Override PartName="/xl/{filename}" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        parts["xl/"+filename]=xml
    links.append(f'<Relationship Id="rId{len(sheets)+1}" Type="{REL}/styles" Target="styles.xml"/>')
    parts["_rels/.rels"]=f'<Relationships xmlns="{PKGR}"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    parts["xl/workbook.xml"]=f'<workbook xmlns="{NS}" xmlns:r="{REL}"><sheets>'+''.join(books)+'</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>'
    parts["xl/_rels/workbook.xml.rels"]=f'<Relationships xmlns="{PKGR}">'+''.join(links)+'</Relationships>'
    parts["[Content_Types].xml"]=f'<Types xmlns="{CONTENT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'+''.join(types)+'</Types>'
    blob=io.BytesIO()
    with ZipFile(blob,"w")as z:
        for name,xml in parts.items():
            z.writestr(ZipInfo(name,(2024,1,1,0,0,0)),(PREFIX+xml).encode(),compress_type=ZIP_STORED)
    return blob.getvalue()

def workbook(n,c,cfg,edit=None,solved=None,extra=False):
    f=cfg["inputs"];rows=table(f["source.csv"])
    src=[list(rows[0].keys())]+[list(x.values())for x in rows]
    sheets=[];addon=""
    if n==48:
        for month in ("1","2"):
            month_rows=[r for r in rows if r["月份"]==month]
            sheets.append((month+"月",sheet([["编号","金额","行类"]]+[[r["编号"],int(r["金额"]),r["行类"]]for r in month_rows])))
    elif n==53:
        src=[["库存号","库存天数"]]+[[r["单元格"],int(r["库存天数"])]for r in rows]
        if edit:
            op="lessThanOrEqual"if edit["operator"]=="le"else"lessThan"
            addon=f'<conditionalFormatting sqref="B2:B5"><cfRule type="cellIs" dxfId="0" priority="1" operator="{op}"><formula>5</formula></cfRule></conditionalFormatting>'
    elif n==54:
        rates=[Decimal(r["费率"])for r in table(f["rates.csv"])]
        src=[["金额","费率金额","","","费率一",rates[0]]]
        for i,r in enumerate(rows,2):
            pct_index=(1+int(c)) if edit else i-1
            fx=f"A{i}*$F$"+str(pct_index) if edit else f"A{i}*F{pct_index}"
            amount=int(r["金额"]);cached=int(amount*(rates[pct_index-1]if pct_index<=2 else 0))
            src.append([amount,(fx,cached),"","","费率二"if i==2 else"",rates[1]if i==2 else""])
    elif n==59:
        src=[["编号","区域","备注","状态"]]+[[r["单元格"],"测试区","",r["状态"]]for r in rows]
        if edit:
            choices=','.join(edit["choices"])
            addon='<dataValidations count="1"><dataValidation type="list" allowBlank="0" showErrorMessage="1" sqref="D2:D4"><formula1>"'+escape(choices)+'"</formula1></dataValidation></dataValidations>'
    elif n==60:
        old=rows[0];start,incoming,outgoing,old_end=[int(old[k])for k in ("期初","入库","出库","月末")]
        val=start+incoming-outgoing if edit else old_end
        src=[["月份","期初","入库","出库","月末","备注一","备注二"],
            ["本月",start,incoming,outgoing,(edit["E2"],val)if edit else old_end,old["备注一"],old["备注二"]],
            ["下月",("E2",val),"","","","",""]]
    if not sheets:sheets.append(("业务表",sheet(src,addon)))
    if solved:
        sheets.append(("结果",sheet([cfg["main"]]+solved["main"])))
        if extra:sheets.append(("附表",sheet([cfg["detail"]]+solved["detail"])))
    return xlsx(sheets)

def inspect_workbook(n,c,blob,answer):
    with ZipFile(io.BytesIO(blob))as z:
        need(z.testzip()is None,"workbook_crc")
        for name in z.namelist():ET.fromstring(z.read(name))
        xml=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        data={node.get("r"):node for node in xml.findall(".//{*}c")}
        formula=lambda k:data[k].findtext("{*}f")
        value=lambda k:data[k].findtext("{*}v")
        if n==53:
            cond=xml.find("{*}conditionalFormatting");rule=cond.find("{*}cfRule")
            need(cond.get("sqref")=="B2:B5" and all(data[f"B{i}"].get("s")=="2"for i in range(2,6)),"border")
            orange=[f"B{i}"for i in range(2,6)if int(value(f"B{i}"))<5+int(rule.get("operator")=="lessThanOrEqual")]
            need(orange==[r[0]for r in answer["main"]],"conditional_format")
        if n==54:
            actual=[]
            for i in (2,3,4):
                formula_ref=re.fullmatch(r"A(\d)\*\$F\$(\d)",formula(f"B{i}"))
                need(formula_ref and int(formula_ref[1])==i and int(formula_ref[2])==int(c)+1,"rate_reference")
                original=Decimal(value("A"+formula_ref[1]))
                formula_value=original*Decimal(value("F"+formula_ref[2]))
                need(formula_value==Decimal(value(f"B{i}"))==Decimal(answer["main"][i-2][1]),"formula_value")
                actual.append(int(original*Decimal("0.3")))
            need(actual==[3,6,9],"recalculation_probe")
        if n==59:
            valid=xml.find(".//{*}dataValidation")
            allowed=valid.findtext("{*}formula1").strip('"').split(",")
            need(valid.get("sqref")=="D2:D4" and allowed==[r[0] for r in answer["detail"]],"dropdown")
        if n==60:
            original=int(value("B2"))+int(value("C2"))-int(value("D2"))
            need((formula("E2")in("B2+C2-D2","C2+B2-D2")if c else formula("E2")is None)and formula("B3")=="E2","carry_formula")
            need(int(value("E2"))==int(value("B3"))==int(answer["main"][0][2]),"rollover")
            if c:need(int(value("B3"))==original and original+1==19,"inventory_probe")
    return True
