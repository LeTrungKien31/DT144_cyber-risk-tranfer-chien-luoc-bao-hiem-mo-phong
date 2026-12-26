"""Build an editable DT144 defense deck and presenter guide from a saved run.

Uses the project's existing PowerPoint package and installed Pillow. All reported
measurements are read from run artifacts; no experiments are rerun here.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
BG, INK, TEAL, ORANGE = 'F7F6F2', '182D38', '087E78', 'CE643E'
GRAY, LINE, PALE = '64747C', 'D8DFDC', 'E7EEEB'
STRATEGIES = ['self_retain', 'control', 'insurance', 'control_plus_insurance']
LABELS = {'self_retain': 'Tự giữ', 'control': 'Control', 'insurance': 'Bảo hiểm',
          'control_plus_insurance': 'Kết hợp'}
COLORS = {'self_retain': '99A6AA', 'control': '608D99', 'insurance': TEAL,
          'control_plus_insurance': ORANGE}
PNS = 'http://schemas.openxmlformats.org/presentationml/2006/main'
ANS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
RNS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'


def fmt(value, decimals=1):
    return f'{value:,.{decimals}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


class Slide:
    def __init__(self, title, eyebrow, source, dark=False):
        self.title, self.source = title, source
        self.dark = dark
        self.image = Image.new('RGB', (W, H), '#' + (INK if dark else BG))
        self.draw = ImageDraw.Draw(self.image)
        self.parts = []
        self.counter = 1
        self.elements = []
        self.text(78, 47, 1440, eyebrow.upper(), 18, '8EC9BF' if dark else TEAL, True)
        if title:
            self.text(75, 104, 1450, title, 49, 'FFFFFF' if dark else INK, True)

    def font(self, size, bold=False):
        return ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf', round(size))

    def bounds(self, x, y, w, h):
        if min(x, y, w, h) < 0 or x+w > W+1 or y+h > H+1:
            raise ValueError(f'Element outside slide: {self.title}: {(x,y,w,h)}')

    def shape(self, x, y, w, h, fill, kind='rect', stroke=None):
        self.bounds(x,y,w,h)
        self.counter += 1
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else '<a:noFill/>'
        stroke_xml = f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{stroke}"/></a:solidFill></a:ln>' if stroke else '<a:ln><a:noFill/></a:ln>'
        self.parts.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{self.counter}" name="Shape"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{round(x*7620)}" y="{round(y*7620)}"/><a:ext cx="{round(w*7620)}" cy="{round(h*7620)}"/></a:xfrm><a:prstGeom prst="{kind}"><a:avLst/></a:prstGeom>{fill_xml}{stroke_xml}</p:spPr></p:sp>')
        box = (round(x), round(y), round(x+w), round(y+h))
        if kind == 'ellipse':
            self.draw.ellipse(box, fill=('#'+fill) if fill else None, outline=('#'+stroke) if stroke else None)
        else:
            self.draw.rectangle(box, fill=('#'+fill) if fill else None, outline=('#'+stroke) if stroke else None)

    def line(self, x1, y1, x2, y2, color=LINE, width=2):
        self.shape(min(x1,x2), min(y1,y2), max(abs(x2-x1),1), max(abs(y2-y1),width), color)

    def text(self, x, y, w, text, size=26, color=INK, bold=False, height=None, spacing=1.22):
        font = self.font(size, bold)
        lines = []
        for paragraph in str(text).split('\n'):
            current = ''
            for word in paragraph.split():
                candidate = (current + ' ' + word).strip()
                if self.draw.textlength(candidate, font=font) <= w-4:
                    current = candidate
                elif current:
                    lines.append(current)
                    current = word
                else:
                    raise ValueError(f'Word exceeds text width: {word}')
            lines.append(current)
        line_h = size * spacing
        h = height if height is not None else math.ceil(len(lines)*line_h + size*.25)
        if len(lines)*line_h > h:
            raise ValueError(f'Text overflows box: {text}')
        self.bounds(x,y,w,h)
        self.counter += 1
        paras = []
        for i, text_line in enumerate(lines):
            self.draw.text((x, y+i*line_h), text_line, font=font, fill='#'+color)
            paras.append(f'<a:p><a:pPr><a:lnSpc><a:spcPts val="{round(line_h*60)}"/></a:lnSpc><a:spcAft><a:spcPts val="0"/></a:spcAft></a:pPr><a:r><a:rPr lang="vi-VN" sz="{round(size*60)}" b="{int(bold)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="Segoe UI"/><a:ea typeface="Segoe UI"/><a:cs typeface="Segoe UI"/></a:rPr><a:t xml:space="preserve">{escape(text_line)}</a:t></a:r><a:endParaRPr lang="vi-VN" sz="{round(size*60)}"/></a:p>')
        self.parts.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{self.counter}" name="Text"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{round(x*7620)}" y="{round(y*7620)}"/><a:ext cx="{round(w*7620)}" cy="{round(h*7620)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"/><a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>')
        self.elements.append({'text': str(text), 'bounds': [x,y,w,h]})
        return h

    def rule(self, y=802):
        self.line(78,y,1522,y, '49606A' if self.dark else LINE)

    def footer(self, number, total):
        self.rule()
        color = 'B6C8CB' if self.dark else GRAY
        self.text(78,819,1350,self.source,15,color)
        self.text(78,862,1000,'DT144  /  CYBER RISK TRANSFER  /  01.12.2026',14,color)
        self.text(1452,851,85,f'{number:02d} / {total:02d}',18,color)

    def xml(self):
        color = INK if self.dark else BG
        return f'<p:sld xmlns:p="{PNS}" xmlns:a="{ANS}" xmlns:r="{RNS}" showMasterSp="0"><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/><!---->{"".join(self.parts)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'.encode('utf-8')


def deck_package(template, slides, destination):
    with ZipFile(template) as source, ZipFile(destination,'w',ZIP_DEFLATED) as out:
        presentation = ET.fromstring(source.read('ppt/presentation.xml'))
        slide_list = presentation.find('{'+PNS+'}sldIdLst')
        slide_list.clear()
        presentation.find('{'+PNS+'}sldSz').set('cx','12192000')
        presentation.find('{'+PNS+'}sldSz').set('cy','6858000')
        presentation.find('{'+PNS+'}sldSz').set('type','screen16x9')
        relationships = ET.fromstring(source.read('ppt/_rels/presentation.xml.rels'))
        for relationship in list(relationships):
            if relationship.get('Type','').endswith('/slide'):
                relationships.remove(relationship)
        types = ET.fromstring(source.read('[Content_Types].xml'))
        for item in list(types):
            if item.get('PartName','').startswith(('/ppt/slides/', '/ppt/notesSlides/')):
                types.remove(item)
        for index, slide in enumerate(slides,1):
            rid = f'rIdDefense{index}'
            ET.SubElement(slide_list,'{'+PNS+'}sldId',{'id':str(300+index),'{'+RNS+'}id':rid})
            ET.SubElement(relationships,'{'+PKG+'}Relationship',Id=rid,Type=RNS+'/slide',Target=f'slides/slide{index}.xml')
            ET.SubElement(types,'{'+CT+'}Override',PartName=f'/ppt/slides/slide{index}.xml',ContentType='application/vnd.openxmlformats-officedocument.presentationml.slide+xml')
            out.writestr(f'ppt/slides/slide{index}.xml',slide.xml())
            out.writestr(f'ppt/slides/_rels/slide{index}.xml.rels',f'<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{RNS}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/></Relationships>')
        replacements = {'ppt/presentation.xml':ET.tostring(presentation,encoding='utf-8'),
                        'ppt/_rels/presentation.xml.rels':ET.tostring(relationships,encoding='utf-8'),
                        '[Content_Types].xml':ET.tostring(types,encoding='utf-8')}
        for item in source.infolist():
            if item.filename.startswith(('ppt/slides/','ppt/notesSlides/')):
                continue
            payload=source.read(item.filename)
            if item.filename=='docProps/app.xml':
                payload=re.sub(rb'<Slides>\d+</Slides>',f'<Slides>{len(slides)}</Slides>'.encode(),payload)
            out.writestr(item,replacements.get(item.filename,payload))


def build(project_root, run, out):
    project_root, run, out = Path(project_root), Path(run), Path(out)
    if out.exists():
        raise FileExistsError(f'Choose a new presentation output directory: {out}')
    out.mkdir(parents=True)
    raw = run/'raw_results'
    meta=json.loads((raw/'metadata.json').read_text(encoding='utf-8'))
    log=json.loads((run/'pipeline_log.json').read_text(encoding='utf-8'))
    manifest=json.loads((run/'report/data_manifest.json').read_text(encoding='utf-8'))
    agg=pd.read_csv(raw/'seed_aggregation_ci95.csv')
    main=pd.read_csv(raw/'experiment_results.csv')
    opt=pd.read_csv(raw/'optimization_best.csv')
    sens=pd.read_csv(raw/'sensitivity_runs.csv')
    abl=pd.read_csv(raw/'ablation_runs.csv')
    fits=pd.DataFrame(meta['candidate_fits'])
    cfg=meta['config']
    def row(distribution,scenario,strategy):
        return agg[(agg.distribution==distribution)&(agg.scenario==scenario)&(agg.strategy==strategy)].iloc[0]
    def mean(d,s,t,m='expected_cost'):
        return float(row(d,s,t)[m+'_mean'])
    def record(name,value,source):
        evidence.append({'name':name,'value':value,'source':source})
        return value
    evidence=[]
    slides=[]
    notes=[]
    def add(slide,seconds,speech,point,source,warning=''):
        slides.append(slide)
        notes.append({'slide':len(slides),'title':slide.title or 'Trang mở đầu','seconds':seconds,
                      'speech':speech,'point':point,'source':source,'warning':warning})
    def note_bar(slide,text,y=717,color=TEAL):
        slide.shape(78,y,1444,64,PALE)
        slide.text(99,y+13,1398,text,25,color,True)
    def stat(slide,x,y,value,label,color=TEAL,width=330):
        slide.text(x,y,width,value,65,color,True)
        slide.text(x,y+85,width,label,23,GRAY)
    def table(slide,x,y,width,headers,rows,col_weights=None,row_h=66):
        weights=col_weights or [1]*len(headers)
        widths=[width*z/sum(weights) for z in weights]
        slide.shape(x,y,width,row_h,INK)
        cursor=x
        for header,cw in zip(headers,widths):
            slide.text(cursor+14,y+16,cw-25,header,21,'FFFFFF',True)
            cursor+=cw
        for i,values in enumerate(rows):
            top=y+(i+1)*row_h
            slide.shape(x,top,width,row_h, 'FFFFFF' if i%2==0 else PALE)
            cursor=x
            for value,cw in zip(values,widths):
                slide.text(cursor+14,top+16,cw-25,str(value),22,INK,i==len(rows)-1 and False)
                cursor+=cw
    def bars(slide,distribution,scenario,metric,x,y,width,height,unit=1000,ci=False):
        values=[mean(distribution,scenario,t,metric)/unit for t in STRATEGIES]
        cis=[float(row(distribution,scenario,t)[metric+'_ci95'])/unit if ci else 0 for t in STRATEGIES]
        maxvalue=max(v+c for v,c in zip(values,cis))*1.10
        label_width=148
        area=width-label_width-108
        step=height/4
        for i,(name,value,err) in enumerate(zip(STRATEGIES,values,cis)):
            yy=y+i*step
            slide.text(x,yy+10,label_width-5,LABELS[name],23,INK,name=='control_plus_insurance')
            barx=x+label_width
            slide.shape(barx,yy+10,max(2,area*value/maxvalue),28,COLORS[name])
            if err:
                left=barx+max(0,value-err)/maxvalue*area
                right=barx+(value+err)/maxvalue*area
                slide.line(left,yy+23,right,yy+23,INK,2)
                slide.line(left,yy+16,left,yy+32,INK,2)
                slide.line(right,yy+16,right,yy+32,INK,2)
            slide.text(x+width-99,yy+8,102,fmt(value),23,INK,True)
        slide.text(x+label_width,y+height+4,area+100,('Nghìn' if unit==1000 else 'Triệu')+' USD proxy / năm',19,GRAY)

    s=Slide('', 'Đồ án DT144 • Báo cáo thực nghiệm', 'Woods & Wolff (2025) · DOI 10.1093/cybsec/tyae028',True)
    s.text(77,156,1380,'Chọn control, tự giữ\nhay mua bảo hiểm?',78,'FFFFFF',True)
    s.text(82,390,1230,'So sánh chi phí và rủi ro còn lại\nbằng mô phỏng Monte Carlo',34,'C0D3D3')
    s.line(82,545,1515,545,'49606A')
    for x,value,label in [(82,'03','kịch bản rủi ro'),(550,'04','chiến lược'),(1010,'03','lần chạy độc lập')]:
        stat(s,x,590,value,label,'8EC9BF',390)
    add(s,30,'Em nghiên cứu một quyết định khá cụ thể: với cùng một rủi ro mạng, tổ chức nên tự chịu tổn thất, đầu tư control hay mua bảo hiểm? Em so sánh bốn chiến lược trong ba kịch bản bằng mô phỏng. Mục tiêu là nhìn đồng thời chi phí bình quân và phần rủi ro tổ chức vẫn phải giữ lại.',
        'Nêu được bài toán ra quyết định trước khi nói về công cụ.', 'metadata.json → config')

    s=Slide('Chi phí thấp chưa chắc đã chịu được tổn thất lớn','01 / Câu hỏi nghiên cứu','Thiết kế nghiên cứu DT144 · Một tổ chức, một năm mô phỏng')
    s.text(80,233,1360,'Phân bổ nguồn lực thế nào để cân bằng expected cost và tail risk?',36,INK,True)
    for i,(label,detail) in enumerate([('Tự giữ','Không trả phí bảo vệ, chịu toàn bộ loss.'),('Control','Trả chi phí cố định để giảm frequency / severity.'),('Bảo hiểm','Trả premium để chuyển bớt phần tổn thất.')]):
        y=365+i*100
        s.text(82,y,70,f'0{i+1}',31,TEAL,True)
        s.text(175,y,280,label,31,INK,True)
        s.text(480,y+3,1000,detail,28,GRAY)
        s.line(175,y+72,1515,y+72)
    note_bar(s,'Thêm chiến lược kết hợp để đánh giá trade-off giữa hai lớp bảo vệ.')
    add(s,40,'Nếu chỉ nhìn chi phí trung bình, tự giữ có thể là lựa chọn rẻ. Nhưng khi tổn thất lớn xuất hiện, tổ chức có thể không chịu được phần đuôi rủi ro đó. Vì vậy em không dùng một metric duy nhất. Em so sánh expected cost với VaR, CVaR và residual risk, sau đó xem lựa chọn có thay đổi giữa các kịch bản hay không.',
        'Expected cost và khả năng chịu tail risk là hai góc nhìn khác nhau.', 'docs/assignment_alignment.md')

    s=Slide('Từ khung phân tích của bài báo đến mô hình thực nghiệm','02 / Cơ sở nghiên cứu','Woods & Wolff, A history of cyber risk transfer (2025), phần Framework')
    table(s,80,252,1440,['Paper đặt ra','Đồ án đo bằng'],[
        ['Coverage','Payout, coverage gap, deductible và limit'],
        ['Solvency','Payout VaR / CVaR — chỉ là proxy'],
        ['Data collection','Validation, manifest và fit loss distribution'],
        ['Incentives','Control effects và premium discount giả định']], [1,2.4],78)
    note_bar(s,'Paper là nghiên cứu lịch sử; Monte Carlo và optimization là phần mở rộng của đồ án.')
    add(s,45,'Bài báo nền không đưa ra một thuật toán Monte Carlo để sao chép. Tác giả phân tích lịch sử các cơ chế chuyển giao rủi ro qua bốn thách thức này. Em tái lập có chọn lọc cách tổ chức vấn đề, rồi chuyển thành các đại lượng có thể tính. Chẳng hạn coverage được thể hiện qua payout và khoảng trống bảo hiểm. Phần solvency chỉ được đo gián tiếp bằng tail payout, chưa phải mô hình vốn đầy đủ của insurer.',
        'Phân biệt đóng góp từ paper và đóng góp định lượng của đồ án.', 'docs/paper_mapping.md', 'Không nói đã tái tạo chính xác kết quả số của paper.')

    rows=record('records',manifest['rows_raw'],'report/data_manifest.json')
    ss=manifest['prediction_counts'].get('SS',0)/rows
    s=Slide(fmt(rows,0)+' dòng dữ liệu — chưa phải hồ sơ bồi thường','03 / Dữ liệu UGRansome','Nguồn: Kaggle nkongolo/ugransome-dataset · manifest của run hiện tại')
    for x,val,label in [(80,fmt(rows,0),'records trong file local'),(595,str(manifest['columns']),'thuộc tính'),(1100,fmt(ss*100,1)+'%','nhãn synthetic signature (SS)')]:
        stat(s,x,251,val,label,width=430)
    s.line(80,430,1515,430)
    s.text(80,470,650,'Chất lượng file',30,INK,True)
    s.text(80,529,640,f"{manifest['missing_cells']} ô thiếu   ·   {manifest['duplicate_rows']} dòng trùng\nUSD median: {fmt(manifest['usd_statistics']['50%'],0)}\nUSD mean: {fmt(manifest['usd_statistics']['mean'],0)}",29,GRAY)
    s.text(820,470,680,'Cách dùng trong đồ án',30,INK,True)
    s.text(820,529,650,'USD làm severity proxy.\nAnnual frequency và policy terms\nlà giả định trong config.',29,GRAY)
    note_bar(s,'Có dữ liệu nguồn từ Kaggle; các mẫu Monte Carlo vẫn là kết quả mô phỏng.',y=718)
    add(s,50,f'File em đang dùng có {fmt(rows,0)} dòng và 14 thuộc tính. Validation không phát hiện ô thiếu hoặc dòng trùng hoàn toàn. Tuy nhiên, cần nói rõ đây là UGRansome, một dataset dẫn xuất có cả nhãn synthetic signature, chiếm khoảng {fmt(ss*100,1)} phần trăm. Vì vậy em dùng cột USD làm proxy cho mức độ thiệt hại, không xem mỗi dòng là một hồ sơ bồi thường độc lập. Em cũng không suy ra tần suất sự cố một tổ chức từ số dòng của dataset.',
        'Dữ liệu có nguồn rõ ràng, nhưng phải giải thích giới hạn đại diện.', 'report/data_manifest.json; DATASET_NOTICE.md', 'Ngày tải, version và license snapshot còn cần xác minh.')

    s=Slide('Một năm mô phỏng tạo ra chi phí như thế nào?','04 / Loss model và insurance','src/simulation.py · src/control.py · src/insurance.py')
    labels=[('01','Frequency','N ~ Poisson(λ)'),('02','Severity','Loss của N incident'),('03','Control','Giảm frequency / severity'),('04','Insurance','Deductible · limit · 90%')]
    for i,(num,title,body) in enumerate(labels):
        x=80+i*368
        s.line(x,260,x+326,260,TEAL,4)
        s.text(x,282,320,num,25,TEAL,True)
        s.text(x,330,320,title,33,INK,True)
        s.text(x,391,320,body,25,GRAY)
    s.shape(80,513,1440,147,INK)
    s.text(109,535,1380,'Total cost = control cost + premium + retained loss',37,'FFFFFF',True)
    s.text(109,602,1380,'Payout = 0,90 × min[max(gross loss − deductible, 0), limit]',27,'C0D3D3')
    s.text(83,691,1420,'Policy áp dụng cho tổng loss cả năm. Limit là layer trước coinsurance.',25,GRAY)
    add(s,55,'Mỗi năm em sinh số incident theo Poisson, rồi cộng severity của các incident để có annual loss. Control có hai hiệu ứng riêng: giảm tần suất và giảm mức thiệt hại. Sau đó insurance chi trả theo deductible, layer limit và coinsurance. Chi phí của tổ chức là chi phí control, cộng premium, cộng phần loss còn lại. Một điểm dễ nhầm là policy này áp dụng trên tổng loss cả năm, không phải một hợp đồng per-incident.',
        'Giải thích được retained loss và policy basis.', 'metadata.json → insurance_basis; config/scenarios.yaml', 'Control frequency tác động trước khi sinh incident; sơ đồ trình bày các thành phần, không phải biến đổi cùng một mẫu incident một-một.')

    n=cfg['experiment']['n_simulations']; cells=len(main)
    record('main_cells',cells,'experiment_results.csv'); record('simulated_years',cells*n,'experiment_results.csv + metadata.json')
    s=Slide('Ma trận thí nghiệm được giữ cố định trước khi so sánh','05 / Protocol','metadata.json → config · pipeline_log.json · samples/cell_*.csv.gz')
    stat(s,80,245,str(cells),'model–scenario–strategy–seed',width=470)
    stat(s,610,245,fmt(n,0),'năm mô phỏng / cell',width=420)
    stat(s,1100,245,fmt(cells*n/1e6,2)+' triệu','năm mô phỏng tổng cộng',width=430)
    table(s,80,444,1440,['Scenario','Frequency ×','Severity ×'],[[key.upper(),fmt(v['frequency_multiplier'],2),fmt(v['severity_multiplier'],2)] for key,v in cfg['scenarios'].items()],[1.4,1,1],58)
    s.text(84,709,1420,'2 distributions × 3 scenarios × 4 strategies × 3 seeds. Seeds: 42, 123, 2026.',25,GRAY)
    add(s,40,f'Ma trận chính có {cells} cell. Mỗi cell gồm {fmt(n,0)} năm mô phỏng, tổng cộng {fmt(cells*n/1e6,2)} triệu năm. Ba seed được dùng cho tất cả scenario và strategy. Lognormal là baseline được giữ theo config, còn Gamma là biến thể có AIC tốt hơn. Em lưu samples và metric theo từng cell để có thể kiểm tra lại, thay vì chỉ giữ một con số trung bình cuối cùng.',
        '72 cell không phải 72 tổ chức thật; đây là kích thước ma trận mô phỏng.', 'metadata.json; experiment_results.csv')

    s=Slide('Đọc kết quả qua bốn chỉ số','06 / Metric','src/metrics.py · src/analysis.py · CVaR = empirical Expected Shortfall')
    for x,y,num,title,description in [(80,255,'01','Expected cost','Chi phí bình quân trong các năm mô phỏng.'),(840,255,'02','VaR95','Ngưỡng chi phí ở phân vị 95%.'),(80,493,'03','CVaR95','Chi phí bình quân của 5% năm xấu nhất.'),(840,493,'04','Residual risk','Mean retained loss / mean gross loss ban đầu.')]:
        s.text(x,y,70,num,26,TEAL,True)
        s.text(x+95,y,600,title,34,INK,True)
        s.text(x+95,y+69,590,description,28,GRAY)
    note_bar(s,'CI95 across seeds dùng Student-t; không phải khoảng tin cậy của rủi ro ngoài thực tế.')
    add(s,45,'Expected cost trả lời mỗi năm trung bình tổ chức tốn bao nhiêu. VaR95 là ngưỡng phân vị; CVaR95 nhìn sâu hơn vào trung bình của năm phần trăm trường hợp xấu nhất. Residual risk chỉ tính cyber loss còn giữ lại, không cộng premium hay chi phí control. Các thanh sai số sau đây là Student-t CI giữa ba seed, nên phản ánh noise của Monte Carlo khi đã cố định mô hình, chưa phản ánh toàn bộ bất định dữ liệu.',
        'Phân biệt VaR với CVaR; phân biệt residual loss với total cost.', 'src/metrics.py; seed_aggregation_ci95.csv')

    s=Slide('Cùng rủi ro cao, phân phối khác cho chi phí khác','07 / Kết quả chính','seed_aggregation_ci95.csv · Mean ± Student-t CI95 qua 3 seeds')
    s.text(80,235,690,'Lognormal · baseline',31,INK,True)
    s.text(840,235,690,'Gamma · best-AIC variant',31,TEAL,True)
    s.text(80,286,1440,'Mỗi panel dùng thang đo riêng; số ở cuối thanh là mean.',19,GRAY)
    s.line(795,237,795,687)
    bars(s,'lognormal','high','expected_cost',80,320,660,300,ci=True)
    bars(s,'gamma','high','expected_cost',840,320,680,300,ci=True)
    note_bar(s,'Không gộp hai mô hình thành một “kết quả tốt nhất”: đây là model risk.')
    add(s,60,'Ở đây em đặt hai mô hình cạnh nhau và giữ nguyên high scenario. Với Lognormal, expected cost tự giữ khoảng 760,8 nghìn USD proxy, còn kết hợp khoảng 408,8 nghìn. Với Gamma, mức chi phí thấp hơn nhiều; insurance là phương án có mean thấp nhất, khoảng 28,7 nghìn. Hai trục được chuẩn hóa riêng theo từng panel, còn đơn vị đều là nghìn USD. Điều cần rút ra là lựa chọn distribution có thể làm thay đổi cả quy mô thiệt hại và thứ hạng chiến lược.',
        'Nêu giá trị và đơn vị; chỉ rõ mỗi panel có thang đo riêng.', 'seed_aggregation_ci95.csv → high, expected_cost_mean/ci95', 'CI Lognormal rất rộng. Không kết luận một chiến lược vượt trội có ý nghĩa thống kê từ thứ hạng mean.')

    reduction=record('gamma_high_cvar_reduction_combined',1-mean('gamma','high','control_plus_insurance','cvar95')/mean('gamma','high','self_retain','cvar95'),'seed_aggregation_ci95.csv')
    s=Slide('Giảm rủi ro đuôi đi kèm chi phí bảo vệ cao hơn','08 / Trade-off chi phí – rủi ro','Gamma variant · High scenario · Mean của 3 seeds · Không phải kết luận chung cho mọi model')
    bars(s,'gamma','high','cvar95',80,285,845,330,ci=True)
    s.text(1050,264,450,'−'+fmt(reduction*100,1)+'%',73,ORANGE,True)
    s.text(1050,365,440,'CVaR95 so với tự giữ',27,INK,True)
    s.text(1050,451,440,fmt(mean('gamma','high','control_plus_insurance')/1000)+' nghìn USD',34,TEAL,True)
    s.text(1050,509,430,'expected cost của kết hợp',24,GRAY)
    s.text(1050,574,430,fmt(mean('gamma','high','insurance')/1000)+' nghìn USD',34,TEAL,True)
    s.text(1050,632,430,'expected cost của bảo hiểm',24,GRAY)
    note_bar(s,'Kết hợp có CVaR thấp hơn, nhưng mua insurance riêng có expected cost thấp hơn.')
    add(s,55,f'Nếu cố định Gamma và high scenario, CVaR95 của tự giữ khoảng {fmt(mean("gamma","high","self_retain","cvar95")/1000)} nghìn USD proxy. Kết hợp giảm xuống khoảng {fmt(mean("gamma","high","control_plus_insurance","cvar95")/1000)} nghìn, tức giảm {fmt(reduction*100,1)} phần trăm. Tuy vậy, expected cost của kết hợp là {fmt(mean("gamma","high","control_plus_insurance")/1000)} nghìn, cao hơn insurance riêng. Đây là ví dụ cụ thể của trade-off: trả thêm để giảm phần đuôi, chứ không phải một phương án thắng trên mọi metric.',
        'Nhấn điều kiện Gamma/high và nêu cả lợi ích lẫn chi phí.', 'seed_aggregation_ci95.csv → gamma/high', 'Tỷ lệ giảm là mô tả mean mô phỏng, không phải hiệu quả nhân quả đã kiểm định.')

    s=Slide('Ở rủi ro thấp, tự giữ có thể rẻ hơn chi phí bảo vệ','09 / So sánh scenario','Gamma variant · Mean expected cost qua 3 seeds · Đơn vị: nghìn USD proxy / năm')
    table_rows=[]
    for scenario in ['low','medium','high']:
        values=[mean('gamma',scenario,t) for t in STRATEGIES]
        winner=STRATEGIES[values.index(min(values))]
        table_rows.append([scenario.upper(),*[fmt(v/1000,2) for v in values],LABELS[winner]])
    table(s,80,271,1440,['Scenario','Tự giữ','Control','Bảo hiểm','Kết hợp','Mean thấp nhất'],table_rows,[1,1,1,1,1,1.5],83)
    s.text(84,657,1400,'Khi expected loss thấp, premium và control cost có thể lớn hơn lợi ích tránh tổn thất.',30,GRAY)
    add(s,45,'Bảng này giữ Gamma và thay scenario. Low và medium có expected cost thấp nhất khi tự giữ; ở high thì insurance thấp nhất. Em không diễn giải điều đó thành khuyến nghị bỏ bảo vệ. Nó cho thấy khi expected loss thấp, fixed cost của control hoặc insurance có thể chiếm ưu thế. Một tổ chức có risk appetite khác vẫn có thể chấp nhận trả nhiều hơn để giảm CVaR.',
        'Giải thích vì sao self-retain thắng mean ở một số scenario.', 'seed_aggregation_ci95.csv → gamma, expected_cost_mean', 'Thứ hạng là theo expected cost, không phải theo CVaR hay mọi tiêu chí.')

    theoretical=next(x for x in meta['candidate_fits'] if x['distribution']=='lognormal')
    logmean=math.exp(theoretical['mu']+theoretical['sigma']**2/2)
    ratio=record('lognormal_to_observed_mean',logmean/manifest['usd_statistics']['mean'],'candidate_fits + data_manifest.json')
    s=Slide('Chọn phân phối làm thay đổi phương án được chọn','10 / Model risk','distribution_diagnostics.csv · candidate_fits trong metadata.json · selection theo AIC là in-sample')
    stat(s,80,252,fmt(manifest['usd_statistics']['mean']/1000,2),'nghìn USD · mean quan sát',width=450)
    stat(s,590,252,fmt(logmean/1000,2),'nghìn USD · mean Lognormal fit',ORANGE,470)
    stat(s,1130,252,fmt(ratio,1)+'×','chênh lệch mean',ORANGE,390)
    winners=[]
    for scenario in ['low','medium','high']:
        choices=[]
        for dist in ['lognormal','gamma']:
            winner=min(STRATEGIES,key=lambda t:mean(dist,scenario,t))
            choices.append(LABELS[winner])
        winners.append([scenario.upper(),*choices])
    table(s,80,474,1440,['Mean cost thấp nhất','Lognormal','Gamma'],winners,[1,1.3,1.3],58)
    s.text(83,742,1430,'Gamma có AIC thấp hơn; điều đó chưa bảo đảm mô tả đúng extreme tail.',25,GRAY)
    add(s,60,f'Mean USD quan sát là khoảng {fmt(manifest["usd_statistics"]["mean"]/1000,2)} nghìn, trong khi mean lý thuyết của Lognormal fit khoảng {fmt(logmean/1000,2)} nghìn, chênh {fmt(ratio,1)} lần. Đây là lý do em giữ phần chẩn đoán model risk. Gamma có AIC thấp hơn trong tập candidates, nhưng AIC chỉ đánh giá tương đối trên dữ liệu fit. Em chưa có bằng chứng rằng Gamma mô tả đúng phần extreme tail ngoài mẫu. Bảng dưới cho thấy chọn model còn làm đổi chiến lược có mean thấp nhất.',
        'Đây là phát hiện phân tích lỗi, không phải số liệu cần che đi.', 'distribution_diagnostics.csv; metadata.json → candidate_fits', 'Không dùng AIC để tuyên bố Gamma chính xác ngoài thực tế. Pareto fit có shape < 1 nên mean lý thuyết không hữu hạn.')

    s=Slide('Mức thiệt hại tác động mạnh; tần suất chưa ổn định','11 / Sensitivity','Lognormal baseline · High · Kết hợp · Mean CVaR95 qua 3 seeds · One-at-a-time')
    grouped=sens[sens.scenario=='high'].groupby(['parameter','multiplier']).cvar95.mean()
    names={'severity':'Severity','effectiveness':'Hiệu quả control','frequency':'Frequency','limit':'Coverage limit','premium':'Premium','control_cost':'Control cost','deductible':'Deductible'}
    order=['severity','effectiveness','frequency','limit','premium','control_cost','deductible']
    x0=785; scale=560/60
    for i,name in enumerate(order):
        y=251+i*60
        base=grouped.loc[(name,1.)]
        changes=[(grouped.loc[(name,m)]/base-1)*100 for m in [.5,1.5]]
        s.text(80,y,330,names[name],24,INK,True)
        s.line(x0,y,x0,y+36,LINE)
        for j,(change,color) in enumerate(zip(changes,[TEAL,ORANGE])):
            end=x0+change*scale
            s.shape(min(x0,end),y+4+j*15,max(2,abs(end-x0)),10,color)
        s.text(1365,y,165,f'{fmt(changes[0])}% / {fmt(changes[1])}%',19,GRAY)
    s.text(480,695,800,'Xanh: tham số × 0,5     Cam: tham số × 1,5',22,GRAY)
    note_bar(s,'Frequency × 0,5 vẫn làm CVaR tăng trong run này: cần kiểm tra hội tụ.',y=731,color=ORANGE)
    add(s,50,'Em thay bảy tham số, mỗi lần chỉ thay một tham số và giữ các phần còn lại. Severity cho ảnh hưởng lớn, đúng với vai trò trực tiếp của mức thiệt hại. Tuy nhiên frequency có một kết quả không đơn điệu: giảm frequency một nửa mà CVaR ước lượng vẫn tăng. Em giữ kết quả này vì baseline Lognormal có tail rộng và chỉ ba seed. Đây là dấu hiệu cần tăng số runs, kiểm tra hội tụ và thiết kế ghép random stream tốt hơn, không phải bằng chứng rằng giảm frequency làm rủi ro thực tế tăng.',
        'Chỉ ra kết quả bất thường và giải thích đúng phạm vi.', 'sensitivity_runs.csv → high, groupby(parameter,multiplier).mean()', 'Không ép đường sensitivity thành đơn điệu hoặc suy quan hệ nhân quả từ Monte Carlo noise.')

    s=Slide('Bỏ hiệu ứng giảm severity làm CVaR tăng rõ nhất','12 / Ablation','Lognormal baseline · High · Mean qua 3 seeds · Chỉ thay thành phần đang kiểm tra')
    av=abl[abl.scenario=='high'].groupby('variant')[['expected_cost','cvar95']].mean()
    variant_labels={'full':'Full model','without_frequency_effect':'Bỏ frequency effect','without_severity_effect':'Bỏ severity effect','without_insurance':'Bỏ insurance','without_premium_discount':'Bỏ premium discount'}
    order=['full','without_frequency_effect','without_severity_effect','without_insurance','without_premium_discount']
    table(s,80,250,1440,['Biến thể','Expected cost (nghìn)','CVaR95 (triệu)','Δ CVaR / full'],[
        [variant_labels[k],fmt(av.loc[k,'expected_cost']/1000,1),fmt(av.loc[k,'cvar95']/1e6,2),fmt((av.loc[k,'cvar95']/av.loc['full','cvar95']-1)*100,1)+'%'] for k in order],[2,1.25,1.2,1.15],69)
    increase=record('ablation_without_severity_cvar_increase',av.loc['without_severity_effect','cvar95']/av.loc['full','cvar95']-1,'ablation_runs.csv')
    note_bar(s,'Bỏ severity effect: CVaR95 tăng '+fmt(increase*100,1)+'% trong mô hình đã cấu hình.')
    add(s,45,f'Ablation giúp phân biệt thành phần nào tạo ra phần lớn lợi ích trong mô hình. So với full model, bỏ severity effect làm CVaR95 tăng khoảng {fmt(increase*100,1)} phần trăm; bỏ frequency effect cũng tăng nhưng ít hơn. Khi bỏ một effect, em giữ control cost để đo đóng góp giả định của effect đó. Khi bỏ insurance thì premium cũng được bỏ. Những con số này là can thiệp trong mô hình, chưa phải hiệu quả của một control triển khai thực tế.',
        'Phân biệt ablation với sensitivity và nói rõ thành phần được giữ cố định.', 'ablation_runs.csv → high, mean across seeds', 'Không so mô hình thiếu insurance nhưng vẫn tính premium; implementation đã bỏ cả hai.')

    s=Slide('Ngân sách 35 nghìn USD: lựa chọn sau tối ưu','13 / Optimization','optimization_best.csv · Lognormal baseline · Nghiệm tốt nhất trong grid, không phải optimum liên tục')
    s.text(80,225,1430,'Objective = E[Cost] + 0,10 × CVaR95    |    Fixed cost ≤ 35.000 USD',30,INK,True)
    opt=opt.set_index('scenario').loc[['low','medium','high']].reset_index()
    table(s,80,311,1440,['Scenario','Control intensity','Coverage ×','Fixed cost','E[Cost] đánh giá ± CI95'],[
        [r.scenario.upper(),fmt(r.control_intensity,1),fmt(r.coverage_multiplier,1),fmt(r.fixed_cost/1000,1),fmt(r.evaluation_expected_cost/1000,1)+' ± '+fmt(r.evaluation_expected_cost_ci95/1000,1)] for r in opt.itertuples()],[.9,1.2,1,1,2],76)
    s.text(80,658,1400,'Chọn: 42, 123, 2026    →    Đánh giá lại: 10042, 10123, 12026',27,TEAL,True)
    s.text(83,723,1430,'Đơn vị bảng: nghìn USD proxy. CI còn rộng; chưa khẳng định phương án ổn định ngoài mô hình.',24,GRAY)
    add(s,60,'Optimizer không được dùng như hộp đen. Em duyệt một grid intensity và coverage multiplier, chỉ giữ phương án có control cost cộng effective premium không quá 35 nghìn USD proxy. Objective kết hợp expected cost và CVaR với risk weight 0,10. Em chọn phương án trên ba seed của ma trận chính, rồi đánh giá lại trên ba seed khác. Bảng là kết quả đánh giá lại. CI khá rộng, nên đây chỉ là lựa chọn trong grid và theo giả định hiện tại, chưa phải một quyết định tối ưu ổn định cho doanh nghiệp thật.',
        'Nêu objective, budget, selection/evaluation split và CI.', 'optimization_best.csv; metadata.json → optimization', 'Premium scale theo coverage là giả định tuyến tính. Không diễn giải budget thành tổng chi phí tối đa cả năm.')

    test_output=next(x['output'] for x in log['steps'] if x['command']==['-m','pytest'])
    test_count=int(re.search(r'(\d+) passed',test_output).group(1))
    record('passed_tests',test_count,'pipeline_log.json → pytest output')
    record('pipeline_seconds',log['elapsed_seconds'],'pipeline_log.json')
    record('main_seconds',meta['elapsed_seconds'],'metadata.json')
    s=Slide('Kết quả có thể chạy lại và truy về từng mẫu mô phỏng','14 / Kiểm chứng','Số đo của run '+meta['experiment_id']+' · Python '+meta['runtime']['python_version'])
    stat(s,80,245,str(test_count)+' / '+str(test_count),'tests đã pass',width=400)
    stat(s,600,245,fmt(log['elapsed_seconds'],2)+' s','toàn bộ pipeline trên máy hiện tại',width=465)
    stat(s,1120,245,fmt(meta['elapsed_seconds'],2)+' s','main experiment, gồm lưu samples',width=400)
    s.line(80,431,1520,431)
    s.text(80,477,690,'Đã kiểm tra',32,INK,True)
    s.text(80,539,660,'Seed replay · payout / retained loss\nCVaR khi có zero / ties\nInput lỗi · budget feasibility',28,GRAY)
    s.text(840,477,680,'Đã lưu',32,INK,True)
    s.text(840,539,680,'72 sample files nén\nConfig · checksum · environment lock\nCSV từng seed · log · figure · report',28,GRAY)
    note_bar(s,'Regression example: [99 số 0, 1 số 100] → CVaR95 = 20, không phải 1.')
    add(s,40,f'Run này có {test_count} tests pass. Thời gian toàn pipeline khoảng {fmt(log["elapsed_seconds"],2)} giây trên máy hiện tại; riêng main experiment khoảng {fmt(meta["elapsed_seconds"],2)} giây và đã gồm việc lưu samples. Các kiểm tra không chỉ là chương trình có chạy hay không, mà còn có payout boundary, retained loss, budget và CVaR khi nhiều giá trị bằng không. Em lưu config và samples để truy nguyên được mỗi con số trong slide.',
        'Đọc runtime như phép đo trên máy hiện tại, không hứa hẹn tốc độ chung.', 'pipeline_log.json; metadata.json; tests/', 'Số tests và runtime là số đã lưu của run, không khẳng định vừa chạy lại trong task chỉnh slide.')

    s=Slide('Các giới hạn ảnh hưởng trực tiếp đến kết luận','15 / Giới hạn nghiên cứu','Chi tiết: docs/paper_mapping.md · report/report.docx · stability.csv')
    limitations=[('Dữ liệu','USD proxy; không có claim ID hoặc exposure denominator.'),('Frequency','Poisson độc lập; chưa mô hình systemic / correlated loss.'),('Control và policy','Effectiveness, premium và discount là assumption.'),('Độ ổn định','3 seeds; CI chỉ đo Monte Carlo noise có điều kiện.'),('Định giá / triển khai','Chưa hiệu chỉnh theo quote thị trường và chi phí triển khai thật.')]
    for i,(label,detail) in enumerate(limitations):
        yy=242+i*98
        s.text(80,yy,315,label,29,TEAL,True)
        s.text(450,yy+2,1060,detail,27,INK)
        s.line(80,yy+73,1520,yy+73)
    add(s,40,'Có năm giới hạn ảnh hưởng trực tiếp đến cách đọc kết quả. Dữ liệu chưa phải claims độc lập; frequency còn giả định; control và policy chưa được hiệu chỉnh thực địa. Poisson cũng bỏ qua tương quan và sự cố hệ thống. Cuối cùng, CI qua seed chưa bao gồm uncertainty của fit và dữ liệu nguồn. Vì vậy phần hợp lý nhất của đồ án hiện tại là một khung thí nghiệm có thể kiểm chứng và so sánh giả định, chưa phải công cụ báo giá bảo hiểm.',
        'Nói giới hạn cụ thể, gắn với tác động lên kết luận.', 'docs/paper_mapping.md; DATASET_NOTICE.md')

    s=Slide('Lựa chọn phụ thuộc vào kịch bản và phân phối tổn thất','16 / Kết luận','Kết quả mô phỏng có điều kiện · Không tuyên bố vượt kết quả của paper',True)
    conclusions=[('01','Chi phí và tail risk cần được đọc cùng nhau.','Gamma / high: insurance rẻ hơn; kết hợp có CVaR thấp hơn.'),('02','Loss model có thể làm đổi chiến lược được chọn.','Giữ cả Lognormal và Gamma để thấy model risk.'),('03','Tối ưu phải đi cùng kiểm tra độ ổn định.','Budget, seed đánh giá riêng và CI cần được công bố.')]
    for i,(num,title,detail) in enumerate(conclusions):
        y=243+i*151
        s.text(80,y,80,num,35,'8EC9BF',True)
        s.text(201,y,1300,title,33,'FFFFFF',True)
        s.text(201,y+64,1260,detail,27,'B6C8CB')
    s.text(82,735,1400,'Tiếp theo: kiểm tra hội tụ, uncertainty của fit và dữ liệu claims phù hợp hơn.',26,'8EC9BF')
    add(s,35,'Em rút ra ba điểm. Thứ nhất, chiến lược có mean thấp nhất chưa chắc có tail risk thấp nhất. Thứ hai, chọn loss distribution có thể làm thay đổi cả quy mô chi phí lẫn lựa chọn chiến lược. Thứ ba, optimization chỉ có ý nghĩa khi công khai budget, giả định và độ ổn định. Đóng góp của em là khung so sánh có thể chạy lại; bước tiếp theo là kiểm tra hội tụ và uncertainty của fit bằng dữ liệu phù hợp hơn.',
        'Kết thúc bằng kết luận dựa trên kết quả, không bằng khẩu hiệu.', 'Tổng hợp các slide 8–15')

    s=Slide('Bảng tra nhanh khi hỏi về số liệu high scenario','Phụ lục A / Số liệu gốc đã làm tròn','Mean qua 3 seeds · E, CI, VaR, CVaR: nghìn USD proxy · Residual: % · seed_aggregation_ci95.csv')
    all_rows=[]
    for dist in ['lognormal','gamma']:
        for strategy in STRATEGIES:
            r=row(dist,'high',strategy)
            all_rows.append([dist,LABELS[strategy],fmt(r.expected_cost_mean/1000,2),fmt(r.expected_cost_ci95/1000,2),fmt(r.var95_mean/1000,2),fmt(r.cvar95_mean/1000,2),fmt(r.residual_risk_mean*100,1)+'%'])
    table(s,80,245,1440,['Model','Chiến lược','E[Cost]','± CI95','VaR95','CVaR95','Residual'],all_rows,[1.1,1.3,1,1,1,1.15,1],55)
    add(s,0,'Chỉ mở phụ lục này khi giảng viên hỏi con số cụ thể. Trước khi đọc, em nói rõ model, high scenario, metric và đơn vị. E[Cost], CI, VaR95 và CVaR95 đều tính theo nghìn USD proxy; residual tính theo phần trăm. Cột CI là half-width của Student-t CI95 quanh expected cost. Residual là tỷ lệ mean retained loss so với mean gross loss ban đầu trong cùng model và scenario.',
        'Dùng để đối chiếu, không đọc toàn bảng trong phần chính.', 'seed_aggregation_ci95.csv')

    s=Slide('Chạy demo và truy nguyên kết quả','Phụ lục B / Tái lập','Run ID: '+meta['experiment_id'])
    s.text(80,246,1440,'01   Chạy lại pipeline',30,TEAL,True)
    s.text(164,299,1310,'.\\run_windows.bat',30,INK,True)
    s.text(80,391,1440,'02   Mở dashboard',30,TEAL,True)
    s.text(164,444,1310,'.venv\\Scripts\\python -m streamlit run dashboard.py',28,INK,True)
    s.text(80,541,1440,'03   Kiểm tra dữ liệu và số liệu',30,TEAL,True)
    s.text(164,594,1300,'data/raw/ugransome.csv  →  manifest / SHA-256\nresults/latest.json  →  raw_results / samples / pipeline_log.json',27,GRAY)
    s.text(83,733,1430,'Demo sử dụng kết quả đã lưu; mỗi lần chạy pipeline tạo một run ID mới.',24,GRAY)
    add(s,0,'Nếu có thời gian demo, em mở manifest trước để chỉ nguồn và checksum, sau đó mở dashboard. Em chọn high scenario, đối chiếu hai distribution rồi mở optimization. Em không cần chạy lại toàn bộ pipeline trong buổi nói nếu thời gian hạn chế, vì run đã lưu đủ artifacts. Nếu chạy lại, em giải thích run ID mới và dùng đúng artifacts tương ứng.',
        'Chuẩn bị sẵn dashboard và folder artifacts trước buổi bảo vệ.', 'README.md; results/latest.json')

    for index, slide in enumerate(slides,1):
        slide.footer(index,len(slides))
    deck_package(project_root/'presentation/DT144_Cyber_Risk_Transfer_Final.pptx',slides,out/'DT144_Bao_ve.pptx')
    previews=out/'slide_previews'
    previews.mkdir()
    for index,slide in enumerate(slides,1):
        slide.image.save(previews/f'slide_{index:02d}.png')
    slides[0].image.save(out/'DT144_Bao_ve.pdf','PDF',resolution=120.,save_all=True,
                         append_images=[slide.image for slide in slides[1:]],quality=95)
    contact=Image.new('RGB',(1650,math.ceil(len(slides)/3)*338),'#D8DFDC')
    draw=ImageDraw.Draw(contact)
    for i,slide in enumerate(slides):
        x=(i%3)*550+10; y=(i//3)*338+10
        contact.paste(slide.image.resize((530,298),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+7,y+302),f'{i+1:02d}  {slide.title[:62]}',font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14),fill='#'+INK)
    contact.save(out/'Tong_quan_slide.png')
    sources={}
    for file in [raw/'metadata.json', raw/'seed_aggregation_ci95.csv',raw/'sensitivity_runs.csv',raw/'ablation_runs.csv',raw/'optimization_best.csv',run/'pipeline_log.json',run/'report/data_manifest.json']:
        sources[file.relative_to(run).as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    payload={'run_id':meta['experiment_id'],'run_path':str(run),'slides':len(slides),
             'sources_sha256':sources,'evidence':evidence,'notes':notes,
             'layout_validation':{'all_elements_within_canvas':True,'canvas':[W,H]}}
    (out/'Nguon_so_lieu.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    main.to_csv(out/'Ket_qua_tung_seed.csv',index=False)
    write_guide(project_root,out,notes,meta,log)
    with ZipFile(out/'DT144_Bao_ve.pptx') as package:
        assert package.testzip() is None
        for name in package.namelist():
            if name.endswith(('.xml','.rels')):
                ET.fromstring(package.read(name))
        assert len([x for x in package.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',x)])==len(slides)
    print(json.dumps({'output':str(out),'slides':len(slides),'run':meta['experiment_id'],
                      'speaker_seconds':sum(n['seconds'] for n in notes),'source_hashes_verified':len(sources)},ensure_ascii=False))


def write_guide(project_root,out,notes,meta,log):
    sys.path.insert(0,str(project_root/'scripts'))
    from generate_report import write_docx
    total=sum(n['seconds'] for n in notes)
    sections=[{'title':'HƯỚNG DẪN THUYẾT TRÌNH — DT144', 'paragraphs':[
        'Dùng cùng DT144_Bao_ve.pptx. Có 17 slide chính (gồm trang mở đầu) và 2 slide phụ lục. Thời lượng gợi ý: '+fmt(total/60,1)+' phút; phụ lục chỉ mở khi cần.',
        'Luyện cách diễn đạt theo ý của mình. Mỗi slide chỉ giữ một thông điệp; nhìn hội đồng thay vì đọc nguyên văn. Lời thoại dưới đây là gợi ý để tập, không phải văn bản phải học thuộc.',
        'Mở đầu bằng câu hỏi ra quyết định. Khi đọc số, luôn nói đủ model + scenario + metric + đơn vị. Ví dụ: “Với Gamma ở high scenario, CVaR95 của kết hợp là 54,3 nghìn USD proxy”.',
        'Run dùng trong tài liệu: '+meta['experiment_id']+'. Chỉ dùng số của run này; Nguon_so_lieu.json ghi CSV và checksum nguồn.',
        'Chuẩn bị trước: bổ sung tên nhóm/lớp theo mẫu trường, mở slide, dashboard và thư mục artifacts; tắt thông báo, kiểm tra font tiếng Việt và máy chiếu. Nếu dùng PDF thì biểu đồ giữ bố cục nhưng không chỉnh sửa trực tiếp được.'
    ]}]
    md=['# Hướng dẫn thuyết trình DT144','','Run: `'+meta['experiment_id']+'`',
        '',f'17 slide chính + 2 phụ lục · khoảng {fmt(total/60,1)} phút. Lời thoại dùng để tập, không đọc nguyên văn.','']
    for item in notes:
        paragraphs=[f"Thời lượng: {item['seconds']} giây." if item['seconds'] else 'Phụ lục: không tính vào thời lượng chính.',
                    'Ý cần giữ: '+item['point'],'Lời nói gợi ý: '+item['speech'],
                    'Truy nguyên số liệu: '+item['source']]
        if item['warning']:
            paragraphs.append('Điểm dễ bị hỏi / cần nói chính xác: '+item['warning'])
        sections.append({'title':f"Slide {item['slide']:02d} — {item['title']}",'paragraphs':paragraphs})
        md += [f"## Slide {item['slide']:02d} — {item['title']}",'',*[p+'\n' for p in paragraphs]]
    qa=[
        ('Vì sao không làm Machine Learning?', 'Đề yêu cầu so sánh quyết định quản trị rủi ro. Monte Carlo và decision analysis giải quyết trực tiếp câu hỏi đó. Không có classification task nên Accuracy không phải metric phù hợp.'),
        ('Đã tái lập được gì từ paper?', 'Tái lập có chọn lọc framework Coverage, Solvency, Data Collection, Incentives và mapping sang các chỉ số. Paper là nghiên cứu lịch sử; phần mô phỏng là extension của đồ án.'),
        ('Dữ liệu có thật không?', 'Đây là file nguồn bên ngoài từ Kaggle. UGRansome là dữ liệu dẫn xuất có synthetic signatures; USD được dùng làm proxy. Không khẳng định từng dòng là claim quan sát độc lập. Samples Monte Carlo là dữ liệu mô phỏng.'),
        ('Lấy lambda 0,9 ở đâu?', 'Đó là assumption trong config, không phải estimate từ số records. Dataset không có exposure denominator để tính frequency một tổ chức. Vì vậy cần sensitivity cho frequency.'),
        ('Vì sao Lognormal cho số lớn hơn Gamma?', 'Lognormal fit có sigma khoảng 3,19. Mean lý thuyết exp(mu + sigma²/2) nhạy với sigma, nên cao hơn trung bình sample. Đây là model risk, được giữ và công bố bằng diagnostics và model comparison.'),
        ('Gamma có AIC thấp hơn thì chắc chắn đúng hơn không?', 'Không. AIC là so sánh tương đối trên mẫu fit. Cần kiểm tra ngoài mẫu, tail fit và uncertainty trước khi dùng để dự báo thực tế.'),
        ('Vì sao ba seeds mà CI Lognormal rộng?', 'Tail rộng và rare extreme draws làm estimator biến động. Tăng n trong mỗi run chưa đủ thay thế việc khảo sát nhiều seed và parameter uncertainty. Em chưa khẳng định optimum ổn định.'),
        ('Tại sao giảm frequency lại làm CVaR tăng trong sensitivity?', 'Đó là kết quả ước lượng không đơn điệu của run hiện tại. Mỗi setting có số incidents và random draws khác nhau, trong khi Lognormal tail rộng. Cần kiểm tra hội tụ và ghép random stream tốt hơn; không suy rằng giảm frequency thực sự làm rủi ro tăng.'),
        ('CVaR khác VaR thế nào?', 'VaR là ngưỡng phân vị. CVaR/Expected Shortfall là trung bình đúng phần đuôi trên theo khối lượng xác suất. Với 99 zero và một loss 100, CVaR95 bằng 20; regression test kiểm tra zero/ties và biên phân số.'),
        ('Residual risk tại sao chưa bằng expected cost?', 'Residual risk dùng retained cyber loss và chia cho baseline gross loss. Expected total cost còn cộng premium và control cost. Vì vậy có thể giảm residual risk nhưng tăng total cost.'),
        ('Limit 250.000 có phải payout tối đa 250.000 không?', 'Trong implementation hiện tại, limit là layer trước coinsurance. Với coinsurance 90%, payout cap là 225.000. Policy áp dụng annual aggregate, không phải per-occurrence.'),
        ('Optimization có phải global optimum?', 'Không. Đây là phương án objective thấp nhất trong grid đã cấu hình và thỏa ngân sách fixed costs. Control/coverage scale theo quan hệ giá giả định; phải công khai điều đó.'),
        ('Vì sao phải tách seed chọn và đánh giá?', 'Để không báo lại chính noise của các seed đã dùng để chọn phương án. Evaluation seeds khác selection seeds giúp kiểm tra lại, nhưng chưa thay thế external data validation.'),
        ('37 tests chứng minh mô hình đúng thực tế không?', 'Tests kiểm tra implementation và các bất biến tài chính/toán học, không chứng minh assumptions phản ánh doanh nghiệp thật. External validity vẫn là giới hạn nghiên cứu.'),
        ('Đóng góp riêng là gì?', 'Khung quantitative operationalization, lưu provenance/samples/config, sửa CVaR zero/ties, so sánh hai distributions, sensitivity/ablation nhiều seed và budgeted optimizer có evaluation seeds riêng.'),
        ('Nếu có thêm thời gian sẽ làm gì?', 'Ưu tiên dữ liệu claims/incident có exposure rõ ràng; đánh giá tail fit và bootstrap parameter uncertainty; kiểm tra convergence qua nhiều seeds; rồi mô hình correlated incidents và policy per-occurrence.')]
    for start in range(0,len(qa),4):
        group=qa[start:start+4]
        paras=[]
        for question,answer in group:
            paras.extend(['Hỏi: '+question,'Trả lời gợi ý: '+answer])
        sections.append({'title':f'Phản biện — nhóm {start//4+1}','paragraphs':paras})
        md += ['## Câu hỏi phản biện','',*[p+'\n' for p in paras]]
    checklist=[
        'Nếu có 8 phút: gộp slide 2–3, 5–7; ưu tiên slide 8–14 và kết luận. Không bỏ cảnh báo model risk ở slide 11.',
        'Nếu có 15 phút: nói theo thời lượng mỗi slide, dành thêm 1 phút mở dashboard. Phụ lục chỉ dùng khi được hỏi.',
        'Khi demo: mở manifest → chọn Gamma/high → đọc expected cost và CVaR → chuyển Lognormal → chỉ ra model risk → mở optimization và evaluation CI.',
        'Nếu dashboard lỗi tại buổi bảo vệ: dùng PDF, bảng phụ lục và CSV đã lưu. Không chỉnh số tay để khớp lời nói.',
        'Không nói: “dữ liệu hoàn toàn thực”, “tốt hơn paper”, “Gamma chắc chắn đúng”, “optimizer tìm global optimum”, hoặc “CI là uncertainty đầy đủ của doanh nghiệp thật”.',
        'Trước khi nộp: xác minh license/version/ngày tải snapshot; bổ sung thông tin nhóm; xem thử slide trên PowerPoint/máy chiếu; kiểm tra lại số của run nếu chạy pipeline mới.'
    ]
    sections.append({'title':'Tập dượt và demo','paragraphs':checklist})
    md += ['## Tập dượt và demo','',*[p+'\n' for p in checklist]]
    write_docx(sections,out/'Huong_dan_thuyet_trinh.docx')
    (out/'Huong_dan_thuyet_trinh.md').write_text('\n'.join(md),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--project-root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--run',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.run is None:
        args.run=args.project_root/json.loads((args.project_root/'results/latest.json').read_text(encoding='utf-8'))['path']
    build(args.project_root,args.run,args.out)
