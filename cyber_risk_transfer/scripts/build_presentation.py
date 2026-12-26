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
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.demo_terminal import demo_command
from scripts.presentation_terms import GLOSSARY, STRATEGY_LABELS

W, H = 1600, 900
PROJECT_TITLE = 'Cyber risk transfer và chiến lược bảo hiểm mô phỏng'
BG, INK, TEAL, ORANGE = 'FFF4DF', '000000', '087E78', 'CE643E'
GRAY, LINE, PALE = '000000', 'D4C4A8', 'F3E2C2'
STRATEGIES = ['self_retain', 'control', 'insurance', 'control_plus_insurance']
LABELS = STRATEGY_LABELS
COLORS = {'self_retain': '99A6AA', 'control': '608D99', 'insurance': TEAL,
          'control_plus_insurance': ORANGE}
PNS = 'http://schemas.openxmlformats.org/presentationml/2006/main'
ANS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
RNS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'


def presentation_font(bold=False):
    windows = Path('C:/Windows/Fonts') / ('timesbd.ttf' if bold else 'times.ttf')
    if windows.is_file():
        return str(windows)
    from matplotlib.font_manager import FontProperties, findfont
    return findfont(FontProperties(family='DejaVu Serif', weight='bold' if bold else 'normal'))


def fmt(value, decimals=1):
    return f'{value:,.{decimals}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def strategy_takeaways(aggregated):
    """Describe the selected run's winners, never a previously observed ranking."""
    winners={}
    for scenario in ['low','medium','high']:
        scope=aggregated[(aggregated.distribution=='gamma')&(aggregated.scenario==scenario)]
        if len(scope)!=len(STRATEGIES) or set(scope.strategy)!=set(STRATEGIES):
            raise ValueError('Narrative needs four Gamma strategies per scenario')
        for metric in ['expected_cost_mean','cvar95_mean']:
            if not all(math.isfinite(value) for value in scope[metric]):
                raise ValueError('Narrative metrics must be finite')
        winners[scenario]=(LABELS[scope.loc[scope.expected_cost_mean.idxmin(),'strategy']],
                           LABELS[scope.loc[scope.cvar95_mean.idxmin(),'strategy']])
    return {'gamma_high':f'Gamma / cao — E[C] thấp nhất: {winners["high"][0]}; CVaR95 thấp nhất: {winners["high"][1]}.',
            'scenarios':'; '.join(f'{label}: {winners[key][0]}' for key,label in
                                  [('low','Thấp'),('medium','Vừa'),('high','Cao')])+'.'}


def finalize_table_captions(slides):
    number=0
    for slide in slides:
        if hasattr(slide,'table_caption'):
            number+=1
            x,y,width,title=slide.table_caption
            slide.text(x,y,width,f'Bảng {number}. '+title,23,INK,True)


def validate_slide_content(slides):
    if not slides or not any(PROJECT_TITLE in ' '.join(item['text'].split()) for item in slides[0].elements):
        raise ValueError('Formal deck must use the exact assignment project title')
    for slide in slides:
        if any('?' in item['text'] for item in slide.elements):
            raise ValueError(f'Formal deck contains interrogative content: {slide.title}')


class Slide:
    seed_count = 3
    def __init__(self, title, eyebrow, source, dark=False):
        self.title, self.source = title, source
        self.dark = False
        self.image = Image.new('RGB', (W, H), '#' + BG)
        self.draw = ImageDraw.Draw(self.image)
        self.parts = []
        self.counter = 1
        self.elements = []
        self.pictures = []
        if eyebrow.startswith(('1.','2.','3.','4.','5.','6.','7.')):
            section = eyebrow.upper()
        elif eyebrow in ['TÀI LIỆU THAM KHẢO','TRÂN TRỌNG CẢM ƠN']:
            section = eyebrow
        elif eyebrow.startswith('Phụ lục'):
            section = eyebrow.upper()
        elif eyebrow.startswith(('01 /','02 /')):
            section = '1. GIỚI THIỆU'
        elif eyebrow.startswith(('03 /','04 /','05 /')):
            section = '3. DỮ LIỆU VÀ PHƯƠNG PHÁP'
        elif eyebrow.startswith('14 /'):
            section = '6. GIỚI HẠN CỦA NGHIÊN CỨU'
        elif eyebrow.startswith('15 /'):
            section = '7. KẾT LUẬN'
        else:
            section = '4. KẾT QUẢ THỰC NGHIỆM' if title else 'BÁO CÁO ĐỒ ÁN DT144'
        self.section = section
        if eyebrow != 'TRÂN TRỌNG CẢM ƠN':
            self.text(80,42,1440,section,43,INK,True,align='ctr')
        if title:
            self.text(78,143,1444,title,38,INK,True)

    def caption(self, text, y=675):
        self.text(80,y,1440,text,23,INK,False,align='ctr')

    def font(self, size, bold=False):
        return ImageFont.truetype(presentation_font(bold), round(size))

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

    def text(self, x, y, w, text, size=26, color=INK, bold=False, height=None, spacing=1.22, align='l'):
        color = INK
        text = str(text).replace('3 seed', f'{self.seed_count} lần chạy').replace('3 cặp seed', f'{self.seed_count} cặp lần chạy')
        source_text = text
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
            offset=(w-self.draw.textlength(text_line,font=font))/2 if align=='ctr' else 0
            self.draw.text((x+offset, y+i*line_h), text_line, font=font, fill='#'+color)
            paras.append(f'<a:p><a:pPr algn="{align}"><a:lnSpc><a:spcPts val="{round(line_h*60)}"/></a:lnSpc><a:spcAft><a:spcPts val="0"/></a:spcAft></a:pPr><a:r><a:rPr lang="vi-VN" sz="{round(size*60)}" b="{int(bold)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="Times New Roman"/><a:ea typeface="Times New Roman"/><a:cs typeface="Times New Roman"/></a:rPr><a:t xml:space="preserve">{escape(text_line)}</a:t></a:r><a:endParaRPr lang="vi-VN" sz="{round(size*60)}"/></a:p>')
        self.parts.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{self.counter}" name="Text"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{round(x*7620)}" y="{round(y*7620)}"/><a:ext cx="{round(w*7620)}" cy="{round(h*7620)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"/><a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>')
        self.elements.append({'text': source_text, 'bounds': [x,y,w,h]})
        return h

    def rule(self, y=802):
        self.line(78,y,1522,y, '49606A' if self.dark else LINE)

    def picture(self, path, x, y, w, h, alt=''):
        """Embed the original project PNG, fitting without crop or distortion."""
        if not all(math.isfinite(v) for v in (x,y,w,h)) or min(w,h)<=0:
            raise ValueError('Picture box must be finite with positive size')
        self.bounds(x,y,w,h)
        path=Path(path)
        payload=path.read_bytes()
        with Image.open(path) as original:
            if original.format!='PNG':
                raise ValueError(f'Project figure must be PNG: {path}')
            scale=min(w/original.width,h/original.height)
            width=max(1,round(original.width*scale))
            height=max(1,round(original.height*scale))
            left=round(x+(w-width)/2); top=round(y+(h-height)/2)
            raster=original.convert('RGBA').resize((width,height),Image.Resampling.LANCZOS)
        self.bounds(left,top,width,height)
        self.image.paste(raster,(left,top),raster)
        self.counter+=1
        rid=f'rIdFigure{len(self.pictures)+1}'
        self.pictures.append({'path':path,'data':payload,'rid':rid,'alt':alt,
                              'bounds':[left,top,width,height]})
        description=escape(alt,{'"':'&quot;'})
        self.parts.append(f'<p:pic><p:nvPicPr><p:cNvPr id="{self.counter}" name="Project figure" descr="{description}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="{left*7620}" y="{top*7620}"/><a:ext cx="{width*7620}" cy="{height*7620}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
        self.elements.append({'text':'','image':str(path),'bounds':[left,top,width,height]})

    def footer(self, number, total, run_date=''):
        self.rule()
        color = 'B6C8CB' if self.dark else GRAY
        self.text(78,819,1350,self.source,15,color)
        self.text(78,862,1000,'DT144  /  CHUYỂN GIAO RỦI RO MẠNG  /  '+run_date,14,color)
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
            slide_rels=ET.Element('{'+PKG+'}Relationships')
            ET.SubElement(slide_rels,'{'+PKG+'}Relationship',Id='rId1',Type=RNS+'/slideLayout',Target='../slideLayouts/slideLayout1.xml')
            for number,picture in enumerate(slide.pictures,1):
                filename=f'dt144_figure_{index}_{number}.png'
                out.writestr('ppt/media/'+filename,picture['data'])
                ET.SubElement(slide_rels,'{'+PKG+'}Relationship',Id=picture['rid'],Type=RNS+'/image',Target='../media/'+filename)
            out.writestr(f'ppt/slides/_rels/slide{index}.xml.rels',ET.tostring(slide_rels,encoding='utf-8'))
        if not any(x.get('Extension')=='png' for x in types):
            ET.SubElement(types,'{'+CT+'}Default',Extension='png',ContentType='image/png')
        replacements = {'ppt/presentation.xml':ET.tostring(presentation,encoding='utf-8'),
                        'ppt/_rels/presentation.xml.rels':ET.tostring(relationships,encoding='utf-8'),
                        '[Content_Types].xml':ET.tostring(types,encoding='utf-8')}
        for item in source.infolist():
            if item.filename.startswith(('ppt/slides/','ppt/notesSlides/')):
                continue
            payload=source.read(item.filename)
            if item.filename=='docProps/app.xml':
                payload=re.sub(rb'<Slides>\d+</Slides>',f'<Slides>{len(slides)}</Slides>'.encode(),payload)
            elif item.filename=='docProps/core.xml':
                core=ET.fromstring(payload)
                title=core.find('{http://purl.org/dc/elements/1.1/}title')
                if title is None:
                    title=ET.SubElement(core,'{http://purl.org/dc/elements/1.1/}title')
                title.text=PROJECT_TITLE
                payload=ET.tostring(core,encoding='utf-8')
            elif item.filename.startswith('ppt/theme/') and item.filename.endswith('.xml'):
                theme=ET.fromstring(payload)
                for face in theme.findall('.//{'+ANS+'}latin'):
                    face.set('typeface','Times New Roman')
                payload=ET.tostring(theme,encoding='utf-8')
            out.writestr(item,replacements.get(item.filename,payload))


def build(project_root, run, out):
    project_root, run, out = Path(project_root), Path(run), Path(out)
    demo = demo_command(run, project_root)
    if out.exists():
        raise FileExistsError(f'Choose a new presentation output directory: {out}')
    out.mkdir(parents=True)
    raw = run/'raw_results'
    meta=json.loads((raw/'metadata.json').read_text(encoding='utf-8'))
    log=json.loads((run/'pipeline_log.json').read_text(encoding='utf-8'))
    manifest=json.loads((run/'report/data_manifest.json').read_text(encoding='utf-8'))
    agg=pd.read_csv(raw/'seed_aggregation_ci95.csv')
    takeaways=strategy_takeaways(agg)
    main=pd.read_csv(raw/'experiment_results.csv')
    opt=pd.read_csv(raw/'optimization_best.csv')
    sens=pd.read_csv(raw/'sensitivity_runs.csv')
    abl=pd.read_csv(raw/'ablation_runs.csv')
    conv=pd.read_csv(raw/'convergence_summary.csv')
    paired=pd.read_csv(raw/'paired_comparisons_ci95.csv')
    fits=pd.DataFrame(meta['candidate_fits'])
    cfg=meta['config']
    if (set(cfg['scenarios']) != {'low','medium','high'} or set(cfg['strategies']) != set(STRATEGIES)
            or cfg['loss_model']['baseline'] != 'lognormal' or set(main.distribution) != {'lognormal','gamma'}):
        raise ValueError('Defense template requires low/medium/high, four standard strategies, Lognormal baseline and Gamma variant; update template for another design')
    Slide.seed_count=len(cfg['experiment']['seeds'])
    coin=cfg['strategies']['control_plus_insurance']['coinsurance']
    coin_text=fmt(coin,2)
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
        speech=speech.replace('ba seed',f'{Slide.seed_count} lần chạy').replace('Ba seed',f'{Slide.seed_count} lần chạy').replace('ba cặp seed',f'{Slide.seed_count} cặp lần chạy')
        slides.append(slide)
        notes.append({'slide':len(slides),'title':slide.title or 'Trang mở đầu','seconds':seconds,
                      'speech':speech,'point':point,'source':source,'warning':warning})
    def note_bar(slide,text,y=717,color=TEAL):
        slide.text(80,y+10,1440,'→  '+text,25,INK,True)
    def stat(slide,x,y,value,label,color=TEAL,width=330):
        slide.text(x,y,width,value,65,color,True)
        slide.text(x,y+85,width,label,23,GRAY)
    def table(slide,x,y,width,headers,rows,col_weights=None,row_h=66):
        weights=col_weights or [1]*len(headers)
        widths=[width*z/sum(weights) for z in weights]
        slide.table_caption=(x,y-41,width,slide.title)
        slide.line(x,y,x+width,y,INK,2)
        slide.line(x,y+row_h,x+width,y+row_h,INK,1)
        cursor=x
        for header,cw in zip(headers,widths):
            slide.text(cursor+14,y+16,cw-25,header,21,'FFFFFF',True)
            cursor+=cw
        for i,values in enumerate(rows):
            top=y+(i+1)*row_h
            cursor=x
            for value,cw in zip(values,widths):
                slide.text(cursor+14,top+16,cw-25,str(value),22,INK,i==len(rows)-1 and False)
                cursor+=cw
        slide.line(x,y+(len(rows)+1)*row_h,x+width,y+(len(rows)+1)*row_h,INK,2)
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
        slide.text(x+label_width,y+height+4,area+100,('Nghìn' if unit==1000 else 'Triệu')+' USD đại diện / năm',19,GRAY)

    s=Slide('', 'Đồ án DT144 • Báo cáo thực nghiệm', 'Woods & Wolff (2025) · DOI 10.1093/cybsec/tyae028',True)
    s.text(100,235,1400,PROJECT_TITLE.replace(' và ', '\nvà ', 1),61,INK,True,align='ctr',spacing=1.4)
    s.text(150,447,1300,'Tái lập có chọn lọc “A history of cyber risk transfer”\nvà bổ sung mô phỏng Monte Carlo dưới nhiều kịch bản',31,INK,align='ctr',spacing=1.35)
    s.text(180,590,1240,'Nhóm thực hiện / GVHD: bổ sung trước khi nộp',27,INK,align='ctr')
    s.text(180,660,1240,f"{len(cfg['scenarios'])} kịch bản · {len(cfg['strategies'])} chiến lược · {Slide.seed_count} lần chạy độc lập",28,INK,align='ctr')
    add(s,25,'Tên đề tài là Cyber risk transfer và chiến lược bảo hiểm mô phỏng. Đồ án vận dụng khung phân tích của bài báo A history of cyber risk transfer và bổ sung mô hình Monte Carlo để đánh giá bốn chiến lược quản trị rủi ro trong ba kịch bản.',
        'Giới thiệu đúng tên đề tài, phạm vi và tài liệu nền.', '144.docx; metadata.json → config')

    s=Slide('Cơ sở lý thuyết về quản trị và chuyển giao rủi ro mạng','01 / Giới thiệu','Khái niệm sử dụng trong DT144 · docs/paper_mapping.md')
    s.text(80,228,1440,'Chuyển giao rủi ro mạng là phân bổ một phần hậu quả tài chính của sự cố sang bên khác thông qua hợp đồng.',34,INK,True)
    for i,(label,detail) in enumerate([('Risk Retention','Không trả phí bảo vệ, chịu toàn bộ tổn thất.'),('Cyber Control','Đầu tư biện pháp bảo vệ để giảm tần suất / mức thiệt hại.'),('Cyber Insurance','Trả phí bảo hiểm mạng để chuyển bớt phần tổn thất.')]):
        y=365+i*100
        s.text(82,y,70,f'0{i+1}',31,TEAL,True)
        s.text(175,y,280,label,31,INK,True)
        s.text(480,y+3,1000,detail,28,GRAY)
        s.line(175,y+72,1515,y+72)
    note_bar(s,'Chuyển giao rủi ro không loại bỏ toàn bộ tổn thất; tổ chức vẫn chịu một phần rủi ro còn lại.')
    add(s,40,'Quản trị rủi ro mạng gồm ba cơ chế chính. Tự giữ rủi ro là tổ chức tự chịu tổn thất. Biện pháp bảo vệ làm giảm tần suất hoặc mức thiệt hại. Bảo hiểm mạng chuyển một phần hậu quả tài chính theo điều khoản hợp đồng. Ba cơ chế có thể kết hợp, nhưng chuyển giao không đồng nghĩa loại bỏ hoàn toàn rủi ro.',
        'Trình bày định nghĩa trước khi giới thiệu thực nghiệm.', 'docs/paper_mapping.md; docs/assignment_alignment.md')

    s=Slide('Khung lý thuyết của bài báo nền','02 / Cơ sở nghiên cứu','Woods & Wolff, A history of cyber risk transfer (2025), phần khung phân tích')
    table(s,80,252,1440,['Bài báo đặt ra','Đồ án đo bằng'],[
        ['Coverage','Chi trả, khoảng trống bảo hiểm, khấu trừ và hạn mức'],
        ['Solvency','VaR / CVaR khoản chi trả — chỉ là chỉ số đại diện'],
        ['Data Collection','Kiểm tra dữ liệu và ước lượng phân phối tổn thất'],
        ['Incentives','Tác động của biện pháp bảo vệ và giảm phí giả định']], [1,2.4],78)
    note_bar(s,'Bài báo là nghiên cứu lịch sử; Monte Carlo và tối ưu hóa là phần mở rộng của đồ án.')
    add(s,45,'Bài báo nền không đưa ra một thuật toán Monte Carlo để sao chép. Tác giả phân tích lịch sử chuyển giao rủi ro qua bốn thách thức này. Em tái lập có chọn lọc cách tổ chức vấn đề, rồi chuyển thành các đại lượng có thể tính. Phạm vi bảo hiểm được thể hiện qua khoản chi trả và khoảng trống bảo hiểm. Khả năng thanh toán chỉ được xem xét gián tiếp qua các khoản chi trả cực đoan, chưa có mô hình vốn đầy đủ của bên bảo hiểm.',
        'Phân biệt đóng góp từ bài báo và đóng góp định lượng của đồ án.', 'docs/paper_mapping.md', 'Không nói đã tái tạo chính xác kết quả số của bài báo.')

    rows=record('records',manifest['rows_raw'],'report/data_manifest.json')
    ss=manifest['prediction_counts'].get('SS',0)/rows
    s=Slide('Dữ liệu UGRansome và biến đại diện mức thiệt hại','03 / Dữ liệu UGRansome','Nguồn: Kaggle nkongolo/ugransome-dataset · Bản kê dữ liệu của lần chạy hiện tại')
    for x,val,label in [(80,fmt(rows,0),'bản ghi trong tệp gốc'),(595,str(manifest['columns']),'thuộc tính'),(1100,fmt(ss*100,1)+'%','nhãn tổng hợp (SS)')]:
        stat(s,x,251,val,label,width=430)
    s.line(80,430,1515,430)
    s.text(80,470,650,'Chất lượng dữ liệu',30,INK,True)
    s.text(80,529,640,f"{manifest['missing_cells']} ô thiếu   ·   {manifest['duplicate_rows']} dòng trùng\nTrung vị USD: {fmt(manifest['usd_statistics']['50%'],0)}\nTrung bình USD: {fmt(manifest['usd_statistics']['mean'],0)}",29,GRAY)
    s.text(820,470,680,'Cách dùng trong đồ án',30,INK,True)
    s.text(820,529,650,'Dùng USD đại diện mức thiệt hại.\nTần suất năm và điều khoản bảo hiểm\nlà giả định trong cấu hình.',29,GRAY)
    note_bar(s,'Có dữ liệu nguồn từ Kaggle; các mẫu Monte Carlo vẫn là kết quả mô phỏng.',y=718)
    add(s,50,f'Tệp em đang dùng có {fmt(rows,0)} dòng và 14 thuộc tính. Kiểm tra dữ liệu không phát hiện ô thiếu hoặc dòng trùng hoàn toàn. UGRansome là bộ dữ liệu dẫn xuất có nhãn dấu hiệu tổng hợp, chiếm khoảng {fmt(ss*100,1)} phần trăm. Em dùng cột USD làm biến đại diện mức thiệt hại, không xem mỗi dòng là một hồ sơ bồi thường độc lập. Số dòng cũng không đủ để suy ra tần suất sự cố của một tổ chức.',
        'Dữ liệu có nguồn rõ ràng, nhưng phải giải thích giới hạn đại diện.', 'report/data_manifest.json; DATASET_NOTICE.md', 'Ngày tải, phiên bản và giấy phép bản dữ liệu lưu trên máy còn cần xác minh.')

    s=Slide('Quy trình mô phỏng Monte Carlo và tổng chi phí năm','04 / Mô hình tổn thất và bảo hiểm','src/simulation.py · src/control.py · src/insurance.py')
    labels=[('01','Tần suất','N ~ Poisson(λ)'),('02','Mức thiệt hại','Tổn thất của N sự cố'),('03','Cyber Control','Giảm tần suất / mức thiệt hại'),('04','Cyber Insurance','Khấu trừ · hạn mức · '+fmt(coin*100,0)+'%')]
    for i,(num,title,body) in enumerate(labels):
        x=80+i*368
        s.line(x,260,x+326,260,TEAL,4)
        s.text(x,282,320,num,25,TEAL,True)
        s.text(x,330,320,title,33,INK,True)
        s.text(x,391,320,body,25,GRAY)
    s.shape(80,513,1440,147,PALE)
    s.text(109,535,1380,'Tổng chi phí = Chi phí bảo vệ + Phí bảo hiểm + Tổn thất giữ lại',35,INK,True)
    s.text(109,602,1380,'Chi trả = '+coin_text+' × min[max(tổn thất − khấu trừ, 0), hạn mức]',27,'C0D3D3')
    s.text(83,691,1420,'Bảo hiểm áp dụng cho tổng tổn thất cả năm. Hạn mức tính trước tỷ lệ chi trả.',25,GRAY)
    add(s,55,'Mỗi năm em sinh số sự cố theo Poisson, rồi cộng mức thiệt hại của các sự cố để có tổng tổn thất năm. Biện pháp bảo vệ có hai tác động riêng: giảm tần suất và giảm mức thiệt hại. Bảo hiểm chi trả theo mức khấu trừ, hạn mức và tỷ lệ chia sẻ đã cấu hình. Tổng chi phí gồm chi phí bảo vệ, phí bảo hiểm và tổn thất giữ lại. Hợp đồng áp dụng trên tổng tổn thất cả năm, không phải trên từng sự cố.',
        'Giải thích tổn thất giữ lại và cách áp dụng hợp đồng.', 'metadata.json → insurance_basis; config/scenarios.yaml', 'Lọc Poisson dùng chung tập sự cố tiềm năng để ghép cặp các chiến lược; không thay đổi phân phối biên.')

    n=cfg['experiment']['n_simulations']; cells=len(main)
    record('main_cells',cells,'experiment_results.csv'); record('simulated_years',cells*n,'experiment_results.csv + metadata.json')
    s=Slide('Ma trận thí nghiệm được giữ cố định trước khi so sánh','Phụ lục B / Thiết kế chi tiết','metadata.json → Cấu hình · pipeline_log.json · samples/cell_*.csv.gz')
    stat(s,80,245,str(cells),'tổ hợp mô hình–kịch bản–chiến lược–lần chạy',width=470)
    stat(s,610,245,fmt(n,0),'năm mô phỏng / tổ hợp',width=420)
    stat(s,1100,245,fmt(cells*n/1e6,2)+' triệu','năm mô phỏng tổng cộng',width=430)
    scenario_labels={'low':'THẤP','medium':'VỪA','high':'CAO'}
    table(s,80,444,1440,['Kịch bản','Tần suất ×','Mức thiệt hại ×'],[[scenario_labels[key],fmt(v['frequency_multiplier'],2),fmt(v['severity_multiplier'],2)] for key,v in cfg['scenarios'].items()],[1.4,1,1],58)
    s.text(84,709,1420,f"{main.distribution.nunique()} phân phối × {len(cfg['scenarios'])} kịch bản × {len(cfg['strategies'])} chiến lược × {Slide.seed_count} lần chạy. Giá trị khởi tạo: "+', '.join(map(str,cfg['experiment']['seeds'])),25,GRAY)
    add(s,40,f'Ma trận chính có {cells} tổ hợp. Mỗi tổ hợp gồm {fmt(n,0)} năm mô phỏng, tổng cộng {fmt(cells*n/1e6,2)} triệu năm. Các giá trị khởi tạo ngẫu nhiên được dùng cho tất cả kịch bản và chiến lược. Lognormal là mô hình cơ sở theo cấu hình; Gamma là biến thể có AIC thấp hơn. Em lưu mẫu mô phỏng và chỉ số theo từng tổ hợp để kiểm tra lại, không chỉ giữ trung bình cuối cùng.',
        f'{cells} tổ hợp không phải {cells} tổ chức thật; đây là kích thước ma trận mô phỏng.', 'metadata.json; experiment_results.csv')

    s=Slide('Chỉ số đánh giá chi phí và rủi ro','05 / Chỉ số đánh giá','src/metrics.py · src/analysis.py · CVaR dùng trung bình phần đuôi trên thực nghiệm')
    for x,y,num,title,description in [
        (80,255,'01','Chi phí kỳ vọng','E[C] ≈ (1/n) × Σ C_i.\nTổng chi phí bình quân của tổ chức.'),
        (840,255,'02','VaR95 / VaR99','VaR_α(C): ước lượng phân vị α của tổng chi phí.\nMức α sử dụng: 95% và 99%.'),
        (80,493,'03','CVaR95 / CVaR99','Trung bình đúng phần (1 − α) chi phí lớn nhất.\nCó trọng số biên khi giá trị trùng nhau.'),
        (840,493,'04','Rủi ro còn lại','E[tổn thất giữ lại] / E[tổn thất ban đầu].\nKhông cộng chi phí bảo vệ hay phí bảo hiểm.')]:
        s.text(x,y,70,num,26,TEAL,True)
        s.text(x+95,y,600,title,34,INK,True)
        s.text(x+95,y+69,590,description,28,GRAY)
    note_bar(s,'CI95 giữa các lần chạy dùng Student-t; chưa phản ánh đầy đủ rủi ro ngoài thực tế.')
    add(s,45,'Chi phí kỳ vọng được ước lượng bằng trung bình tổng chi phí qua các năm mô phỏng. VaR là ước lượng phân vị, dùng nội suy tuyến tính. CVaR lấy đúng khối lượng phần đuôi trên, có trọng số biên khi cần, thay vì lấy mọi quan sát lớn hơn VaR. Rủi ro còn lại là tỷ số kỳ vọng tổn thất giữ lại trên kỳ vọng tổn thất ban đầu. Khoảng tin cậy Student-t giữa các lần chạy phản ánh nhiễu Monte Carlo có điều kiện, khác với mức phân vị 95% hoặc 99%.',
        'Phân biệt VaR với CVaR; phân biệt tổn thất giữ lại với tổng chi phí.', 'src/metrics.py; seed_aggregation_ci95.csv')

    s=Slide('Chi phí kỳ vọng qua ba kịch bản rủi ro','06 / Kết quả chính','figures/expected_cost_ci95.png · Lognormal cơ sở · Trung bình ± CI95 Student-t qua 3 seed')
    s.picture(run/'figures/expected_cost_ci95.png',80,224,1440,468,
              alt='Chi phí kỳ vọng của bốn chiến lược trong ba kịch bản, Lognormal cơ sở')
    s.caption('Hình 1. Chi phí kỳ vọng và CI95 theo chiến lược và kịch bản (Lognormal).',703)
    note_bar(s,'Hình này dùng Lognormal; ví dụ Gamma ở slide tiếp theo là một điều kiện mô hình khác.',y=739)
    add(s,60,f'Đây là ảnh xuất trực tiếp từ project, dùng Lognormal cơ sở. Trục ngang là bốn chiến lược; màu phân biệt ba kịch bản; trục dọc là USD đại diện mỗi năm. Thanh sai số là CI95 giữa các lần chạy. Ở rủi ro cao, chi phí kỳ vọng Risk Retention khoảng {fmt(mean("lognormal","high","self_retain")/1000)} nghìn, Control + Insurance khoảng {fmt(mean("lognormal","high","control_plus_insurance")/1000)} nghìn. Không đọc nối các điểm như quan hệ liên tục giữa chiến lược. Slide sau minh họa Gamma, vì vậy cần nói rõ khi đổi phân phối.',
        'Chỉ lần lượt trục, chú giải, thanh sai số và một so sánh; không đọc toàn bộ hình.', 'figures/expected_cost_ci95.png; seed_aggregation_ci95.csv → lognormal', 'Đơn vị ảnh là USD/năm, không phải nghìn USD. Thứ hạng trung bình chưa chứng minh khác biệt có ý nghĩa thống kê.')

    reduction=record('gamma_high_cvar_reduction_combined',1-mean('gamma','high','control_plus_insurance','cvar95')/mean('gamma','high','self_retain','cvar95'),'seed_aggregation_ci95.csv')
    s=Slide('Chi phí và rủi ro đuôi ở kịch bản rủi ro cao','07 / Đánh đổi chi phí – rủi ro','figures/gamma_high_cost_risk.png · Gamma · Rủi ro cao · Trung bình ± CI95 qua 3 seed')
    s.picture(run/'figures/gamma_high_cost_risk.png',80,224,1440,468,
              alt='Biểu đồ cột ghép chi phí kỳ vọng và CVaR95 của bốn chiến lược, Gamma ở kịch bản rủi ro cao')
    s.caption('Hình 2. Đánh đổi giữa chi phí kỳ vọng và CVaR95 (Gamma, rủi ro cao).',703)
    note_bar(s,takeaways['gamma_high'],y=739)
    add(s,55,f'Ảnh biểu đồ cột ghép dùng Gamma ở kịch bản rủi ro cao, đơn vị nghìn USD đại diện mỗi năm. Trục ngang là bốn chiến lược. Mỗi nhóm có cột xanh biểu diễn chi phí kỳ vọng và cột cam biểu diễn CVaR95; cả hai dùng chung trục dọc bắt đầu từ không. Thanh sai số là CI95 giữa các lần chạy. CVaR95 của Risk Retention khoảng {fmt(mean("gamma","high","self_retain","cvar95")/1000)} nghìn; Control + Insurance là {fmt(mean("gamma","high","control_plus_insurance","cvar95")/1000)} nghìn, giảm {fmt(reduction*100,1)} phần trăm. Nhưng chi phí kỳ vọng của kết hợp là {fmt(mean("gamma","high","control_plus_insurance")/1000)} nghìn, cao hơn Cyber Insurance với {fmt(mean("gamma","high","insurance")/1000)} nghìn. '+takeaways['gamma_high']+' Cần đọc cả trung bình và rủi ro đuôi thay vì dùng một chỉ số duy nhất.',
        'Đọc chú giải màu, rồi so các cột cùng màu giữa bốn chiến lược; hai chỉ số dùng chung đơn vị và thang đo.', 'figures/gamma_high_cost_risk.png; seed_aggregation_ci95.csv → gamma/high', 'CI95 chỉ phản ánh nhiễu Monte Carlo có điều kiện; tỷ lệ giảm không phải hiệu quả nhân quả đã kiểm định.')

    s=Slide('So sánh chi phí giữa ba kịch bản rủi ro','08 / So sánh kịch bản','Biến thể Gamma · Chi phí kỳ vọng qua 3 seed · Đơn vị: nghìn USD đại diện / năm')
    table_rows=[]
    for scenario in ['low','medium','high']:
        values=[mean('gamma',scenario,t) for t in STRATEGIES]
        winner=STRATEGIES[values.index(min(values))]
        table_rows.append([scenario_labels[scenario],*[fmt(v/1000,2) for v in values],LABELS[winner]])
    table(s,80,271,1440,['Kịch bản',*[LABELS[key] for key in STRATEGIES],'Chi phí thấp nhất'],table_rows,[1,1,1,1,1,1.5],83)
    s.text(84,657,1400,'Khi tổn thất kỳ vọng thấp, phí bảo vệ có thể lớn hơn lợi ích tránh tổn thất.',30,GRAY)
    add(s,45,'Bảng này giữ Gamma và thay kịch bản. Chiến lược có chi phí kỳ vọng thấp nhất trong lần chạy này: '+takeaways['scenarios']+' Em không diễn giải thứ hạng trung bình thành khuyến nghị cho mọi tổ chức. Tổ chức có mức chấp nhận rủi ro khác vẫn có thể trả nhiều hơn để giảm CVaR.',
        'Đọc thứ hạng theo chi phí kỳ vọng và liên hệ với mức chấp nhận rủi ro.', 'seed_aggregation_ci95.csv → gamma, expected_cost_mean', 'Thứ hạng theo chi phí kỳ vọng, không phải theo CVaR hay mọi tiêu chí.')

    theoretical=next(x for x in meta['candidate_fits'] if x['distribution']=='lognormal')
    logmean=math.exp(theoretical['mu']+theoretical['sigma']**2/2)
    ratio=record('lognormal_to_observed_mean',logmean/manifest['usd_statistics']['mean'],'candidate_fits + data_manifest.json')
    s=Slide('Rủi ro mô hình và độ nhạy theo phân phối tổn thất','09 / Rủi ro mô hình','distribution_diagnostics.csv · Ước lượng trong metadata.json · AIC tính trên mẫu dùng để ước lượng')
    stat(s,80,252,fmt(manifest['usd_statistics']['mean']/1000,2),'nghìn USD · trung bình quan sát',width=450)
    stat(s,590,252,fmt(logmean/1000,2),'nghìn USD · Lognormal ước lượng',ORANGE,470)
    stat(s,1130,252,fmt(ratio,1)+'×','chênh lệch trung bình',ORANGE,390)
    winners=[]
    for scenario in ['low','medium','high']:
        choices=[]
        for dist in ['lognormal','gamma']:
            winner=min(STRATEGIES,key=lambda t:mean(dist,scenario,t))
            choices.append(LABELS[winner])
        winners.append([scenario_labels[scenario],*choices])
    table(s,80,474,1440,['Chi phí kỳ vọng thấp nhất','Lognormal','Gamma'],winners,[1,1.3,1.3],58)
    s.text(83,742,1430,'Gamma có AIC thấp hơn; chưa bảo đảm mô tả đúng các tổn thất cực đoan.',25,GRAY)
    add(s,60,f'Trung bình USD quan sát khoảng {fmt(manifest["usd_statistics"]["mean"]/1000,2)} nghìn, trong khi kỳ vọng lý thuyết của Lognormal đã ước lượng khoảng {fmt(logmean/1000,2)} nghìn, chênh {fmt(ratio,1)} lần. Vì vậy em giữ phần chẩn đoán rủi ro mô hình. Gamma có AIC thấp hơn trong các phân phối ứng viên, nhưng AIC chỉ so sánh tương đối trên dữ liệu ước lượng. Chưa có bằng chứng Gamma mô tả đúng tổn thất cực đoan ngoài mẫu. Chọn phân phối cũng có thể làm đổi chiến lược có chi phí kỳ vọng thấp nhất.',
        'Đây là phát hiện phân tích lỗi, không phải số liệu cần che đi.', 'distribution_diagnostics.csv; metadata.json → candidate_fits', 'Không dùng AIC để tuyên bố Gamma đúng thực tế. Pareto ước lượng có tham số dạng < 1 nên kỳ vọng lý thuyết không hữu hạn.')

    s=Slide('Phân tích độ nhạy của các tham số mô hình','10 / Phân tích độ nhạy','figures/sensitivity_parameters.png · Lognormal · Rủi ro cao · Control + Insurance · Mỗi lần thay một tham số')
    s.picture(run/'figures/sensitivity_parameters.png',80,224,1440,468,
              alt='Phân tích độ nhạy từng tham số tại rủi ro cao, Lognormal và Control + Insurance')
    s.caption('Hình 3. Độ nhạy CVaR95 khi thay từng tham số (Lognormal, rủi ro cao).',703)
    note_bar(s,'Trục ngang: hệ số 0,5 / 1 / 1,5. Trục dọc: CVaR95; đường dốc hơn thể hiện độ nhạy cao hơn.',y=739)
    add(s,50,'Đây là ảnh độ nhạy từ project. Em giảm hoặc tăng từng tham số 50%, giữ các phần còn lại. Hệ số một là cấu hình gốc. Trục dọc là CVaR95 tuyệt đối, không phải phần trăm thay đổi. Đường đi lên nghĩa là rủi ro đuôi tăng; đường đi xuống nghĩa là giảm. Độ dốc lớn cho thấy kết quả nhạy hơn với tham số đó. Các đường thể hiện những thí nghiệm thay từng tham số, không phải thay tất cả đồng thời.',
        'Đọc trục, hệ số gốc và đường nhạy nhất; giữ điều kiện Lognormal, rủi ro cao, Control + Insurance.', 'figures/sensitivity_parameters.png; sensitivity_runs.csv; metadata.json → random_protocol', 'Đây là biến động trong mô hình với luồng ngẫu nhiên được kiểm soát, không phải hiệu quả thực địa.')

    s=Slide('Phân tích loại bỏ thành phần bảo vệ','11 / Loại bỏ thành phần','figures/ablation.png · Lognormal cơ sở · Ba kịch bản · Trung bình qua 3 seed')
    av=abl[abl.scenario=='high'].groupby('variant')[['expected_cost','cvar95']].mean()
    s.picture(run/'figures/ablation.png',80,224,1440,468,
              alt='CVaR95 của mô hình đầy đủ và các biến thể loại bỏ thành phần trong ba kịch bản')
    s.caption('Hình 4. CVaR95 khi loại bỏ từng thành phần bảo vệ (Lognormal, ba kịch bản).',703)
    increase=record('ablation_without_severity_cvar_increase',av.loc['without_severity_effect','cvar95']/av.loc['full','cvar95']-1,'ablation_runs.csv')
    note_bar(s,'Ở rủi ro cao, bỏ giảm mức thiệt hại làm CVaR95 tăng '+fmt(increase*100,1)+'% so với mô hình đầy đủ.',y=739)
    add(s,45,f'Hình từ project giữ đủ ba kịch bản, mỗi nhóm cột là một biến thể. Ở rủi ro cao, bỏ tác động giảm mức thiệt hại làm CVaR95 thay đổi khoảng {fmt(increase*100,1)} phần trăm so với mô hình đầy đủ. Khi bỏ một tác động bảo vệ, chi phí bảo vệ giữ nguyên; khi bỏ bảo hiểm thì bỏ cả phí bảo hiểm. Đây là can thiệp trong mô hình, chưa chứng minh hiệu quả thực tế.',
        'Chọn đúng màu kịch bản cao rồi so cột đầy đủ với cột bỏ giảm mức thiệt hại.', 'figures/ablation.png; ablation_runs.csv → high, mean across seeds', 'Hình thể hiện CVaR95; chi phí kỳ vọng từng biến thể vẫn lưu trong CSV, không được suy từ chiều cao cột.')

    budget=cfg['optimization']['budget']; weight=cfg['optimization']['risk_weight']
    s=Slide('Tối ưu hóa phân bổ nguồn lực dưới ràng buộc ngân sách','12 / Tối ưu hóa','optimization_best.csv · Lognormal cơ sở · Nghiệm tốt nhất trong lưới thử, chưa phải tối ưu liên tục')
    s.text(80,225,1430,f'Mục tiêu = E[C] + {fmt(weight,2)} × CVaR95    |    Chi phí cố định ≤ {fmt(budget,0)} USD',30,INK,True)
    opt=opt.set_index('scenario').loc[['low','medium','high']].reset_index()
    table(s,80,311,1440,['Kịch bản','Mức đầu tư bảo vệ','Hạn mức ×','Chi phí cố định','E[C] đánh giá ± CI95'],[
        [scenario_labels[r.scenario],fmt(r.control_intensity,1),fmt(r.coverage_multiplier,1),fmt(r.fixed_cost/1000,1),fmt(r.evaluation_expected_cost/1000,1)+' ± '+fmt(r.evaluation_expected_cost_ci95/1000,1)] for r in opt.itertuples()],[.9,1.2,1,1,2],76)
    s.text(80,658,1400,'Chọn: '+', '.join(map(str,cfg['experiment']['seeds']))+'    →    Đánh giá lại: '+', '.join(map(str,cfg['optimization']['evaluation_seeds'])),27,TEAL,True)
    s.text(83,723,1430,'Đơn vị: nghìn USD đại diện. Khoảng tin cậy còn rộng; chưa khẳng định ổn định ngoài mô hình.',24,GRAY)
    add(s,60,f'Em duyệt lưới mức đầu tư bảo vệ và hệ số hạn mức, chỉ giữ phương án có chi phí cố định không quá {fmt(budget,0)} USD đại diện. Hàm mục tiêu kết hợp chi phí kỳ vọng và CVaR với trọng số {fmt(weight,2)}. Chọn trên các giá trị khởi tạo {cfg["experiment"]["seeds"]}, rồi đánh giá lại bằng {cfg["optimization"]["evaluation_seeds"]}. Đây là kết quả trong lưới thử theo giả định hiện tại, chưa phải quyết định tối ưu ổn định cho doanh nghiệp thật.',
        'Nêu hàm mục tiêu, ngân sách, tách lần chạy chọn/đánh giá và khoảng tin cậy.', 'optimization_best.csv; metadata.json → optimization', 'Phí bảo hiểm tỷ lệ với hạn mức là giả định tuyến tính. Ngân sách không phải trần tổng chi phí cả năm.')

    s=Slide('So sánh ghép cặp và khoảng tin cậy của chênh lệch chi phí','Phụ lục C / So sánh ghép cặp','Gamma · Rủi ro cao · Chi phí kỳ vọng: chiến lược trừ tự giữ · Nghìn USD đại diện')
    comparison=paired[(paired.distribution=='gamma')&(paired.scenario=='high')&(paired.metric=='expected_cost')]
    table(s,80,270,1440,['Chiến lược','Chênh lệch TB','Cận dưới CI95','Cận trên CI95'],[
        [LABELS[r.strategy],fmt(r.mean_difference/1000,2),fmt(r.ci95_lower/1000,2),fmt(r.ci95_upper/1000,2)]
        for r in comparison.itertuples()],[1.5,1,1,1],85)
    s.text(82,655,1410,'Âm: rẻ hơn tự giữ. CI95 qua 3 cặp lần chạy, chưa hiệu chỉnh nhiều phép so sánh.',27,GRAY)
    note_bar(s,'Không suy ra hiệu quả thực địa từ một khoảng tin cậy Monte Carlo.')
    add(s,45,'Em tính chênh lệch chi phí trong từng cặp lần chạy trước, rồi tính trung bình và khoảng tin cậy giữa các cặp. Cách này phù hợp khi các chiến lược dùng chung sự cố mô phỏng. Dấu âm nghĩa là rẻ hơn tự giữ. Khoảng tin cậy chỉ phản ánh bất định Monte Carlo có điều kiện, chưa bao gồm bất định dữ liệu và chưa hiệu chỉnh nhiều phép so sánh.',
        'Đọc dấu, khoảng tin cậy và phạm vi của kết luận.', 'paired_comparisons_ci95.csv → gamma/high/expected_cost')

    s=Slide('Phân tích hội tụ theo số năm mô phỏng','Phụ lục D / Kiểm tra hội tụ','figures/convergence.png · Rủi ro cao · Control + Insurance · Đơn vị: USD đại diện / năm')
    s.picture(run/'figures/convergence.png',80,224,1440,468,
              alt='CVaR95 và CI95 theo số năm mô phỏng của Control + Insurance, Gamma và Lognormal, rủi ro cao')
    s.caption('Hình 5. CVaR95 và CI95 theo số năm mô phỏng (rủi ro cao, Control + Insurance).',703)
    note_bar(s,'Hai biểu đồ có thang dọc riêng; trục ngang dùng thang logarit. Chưa đo bất định tham số/dữ liệu.',y=739)
    add(s,50,'Em khai báo trước ba cỡ mẫu và chạy đủ các cấu hình. Hình rút riêng Control + Insurance ở rủi ro cao, hai ô là Gamma và Lognormal với thang dọc riêng. Trục ngang dùng thang logarit. Cần đọc cả CVaR và thanh sai số, không so chiều cao hai ô như cùng một thang. Các cỡ mẫu dùng lại giá trị khởi tạo không phải các lần chạy độc lập để gộp khoảng tin cậy. Khoảng rộng hoặc trung bình biến động cho thấy bằng chứng hội tụ còn hạn chế.',
        'Không tuyên bố hội tụ chỉ vì tăng n; đọc đúng hai thang dọc riêng.', 'figures/convergence.png; convergence_runs.csv; convergence_summary.csv')

    test_output=next(x['output'] for x in log['steps'] if x['command']==['-m','pytest'])
    test_count=int(re.search(r'(\d+) passed',test_output).group(1))
    record('passed_tests',test_count,'pipeline_log.json → pytest output')
    record('pipeline_seconds',log['elapsed_seconds'],'pipeline_log.json')
    record('main_seconds',meta['elapsed_seconds'],'metadata.json')
    s=Slide('Kiểm chứng tính đúng đắn và khả năng tái lập','13 / Kiểm chứng','Số đo của lần chạy '+meta['experiment_id']+' · Python '+meta['runtime']['python_version'])
    stat(s,80,245,str(test_count)+' / '+str(test_count),'kiểm thử đạt',width=400)
    stat(s,600,245,fmt(log['elapsed_seconds'],2)+' s',f'{len(log["steps"])} bước trước slide / ZIP',width=465)
    stat(s,1120,245,fmt(meta['elapsed_seconds'],2)+' s','thực nghiệm chính, gồm lưu mẫu',width=400)
    s.line(80,431,1520,431)
    s.text(80,477,690,'Đã kiểm tra',32,INK,True)
    s.text(80,539,660,'Tái lập · khoản chi trả / tổn thất giữ lại\nCVaR khi có 0 / giá trị trùng\nDữ liệu lỗi · ràng buộc ngân sách',28,GRAY)
    s.text(840,477,680,'Đã lưu',32,INK,True)
    s.text(840,539,680,f'{len(main)} tệp mẫu mô phỏng đã nén\nCấu hình · mã kiểm tra · môi trường\nCSV từng lần chạy · nhật ký · hình · báo cáo',28,GRAY)
    note_bar(s,'Ví dụ kiểm thử hồi quy: [99 số 0, 1 số 100] → CVaR95 = 20, không phải 1.')
    add(s,40,f'Lần chạy này có {test_count} kiểm thử đạt. Các bước tính toán và xuất báo cáo mất khoảng {fmt(log["elapsed_seconds"],2)} giây, chưa gồm tạo slide và ZIP; thực nghiệm chính khoảng {fmt(meta["elapsed_seconds"],2)} giây, đã gồm lưu mẫu. Có kiểm tra khoản chi trả, tổn thất giữ lại, ngân sách và CVaR khi nhiều giá trị bằng không. Cấu hình và mẫu mô phỏng được lưu để truy nguyên từng con số.',
        'Thời gian là phép đo trên máy hiện tại, không hứa hẹn tốc độ chung.', 'pipeline_log.json; metadata.json; tests/', 'Số kiểm thử và thời gian lấy từ nhật ký của đúng lần chạy.')

    s=Slide('Giới hạn dữ liệu, mô hình và khả năng áp dụng','14 / Giới hạn nghiên cứu','Chi tiết: docs/paper_mapping.md · report/report.docx · stability.csv')
    limitations=[('Dữ liệu','USD là biến đại diện; thiếu mã sự cố và mức phơi nhiễm.'),('Tần suất','Poisson độc lập; chưa mô phỏng tổn thất hệ thống / tương quan.'),('Bảo vệ và bảo hiểm','Hiệu quả bảo vệ, phí và mức giảm phí là giả định.'),('Độ ổn định','3 lần chạy; CI chỉ đo nhiễu Monte Carlo có điều kiện.'),('Định giá / triển khai','Chưa hiệu chỉnh theo báo giá và chi phí triển khai thực tế.')]
    for i,(label,detail) in enumerate(limitations):
        yy=242+i*98
        s.text(80,yy,315,label,29,TEAL,True)
        s.text(450,yy+2,1060,detail,27,INK)
        s.line(80,yy+73,1520,yy+73)
    add(s,40,'Có năm giới hạn ảnh hưởng trực tiếp đến kết luận. Dữ liệu chưa phải hồ sơ bồi thường độc lập; tần suất còn là giả định; biện pháp bảo vệ và hợp đồng chưa được hiệu chỉnh thực địa. Poisson bỏ qua tương quan và sự cố hệ thống. Khoảng tin cậy giữa các lần chạy chưa bao gồm bất định của ước lượng tham số và dữ liệu nguồn. Đây là khung thí nghiệm để kiểm chứng, so sánh giả định, chưa phải công cụ báo giá bảo hiểm.',
        'Nói giới hạn cụ thể, gắn với tác động lên kết luận.', 'docs/paper_mapping.md; DATASET_NOTICE.md')

    s=Slide('Kết luận và định hướng phát triển','15 / Kết luận','Kết quả mô phỏng có điều kiện · Không tuyên bố vượt kết quả của bài báo',True)
    conclusions=[('01','Chi phí và rủi ro đuôi cần được đọc cùng nhau.',takeaways['gamma_high']),('02','Phân phối tổn thất có thể làm đổi chiến lược được chọn.','Giữ cả Lognormal và Gamma để thấy rủi ro mô hình.'),('03','Tối ưu phải đi cùng kiểm tra độ ổn định.','Công bố ngân sách, lần chạy đánh giá riêng và khoảng tin cậy.')]
    for i,(num,title,detail) in enumerate(conclusions):
        y=243+i*151
        s.text(80,y,80,num,35,'8EC9BF',True)
        s.text(201,y,1300,title,33,'FFFFFF',True)
        s.text(201,y+64,1260,detail,27,'B6C8CB')
    s.text(82,735,1400,'Tiếp theo: tăng số lần chạy, phân tích bất định tham số và bổ sung dữ liệu bồi thường.',26,'8EC9BF')
    add(s,35,'Em rút ra ba điểm. Thứ nhất, chi phí kỳ vọng thấp nhất chưa chắc có rủi ro đuôi thấp nhất. Thứ hai, phân phối tổn thất làm đổi quy mô chi phí và lựa chọn chiến lược. Thứ ba, tối ưu hóa cần công khai ngân sách, giả định và độ ổn định. Phân tích hội tụ còn cho thấy đuôi Lognormal chưa ổn định qua các cỡ mẫu. Bước tiếp theo là tăng số lần chạy, nghiên cứu bất định tham số và bổ sung dữ liệu phù hợp hơn.',
        'Kết thúc bằng kết luận dựa trên kết quả, không bằng khẩu hiệu.', 'seed_aggregation_ci95.csv; optimization_best.csv; convergence_summary.csv')

    s=Slide('Bảng tra nhanh số liệu ở kịch bản rủi ro cao','Phụ lục A / Số liệu gốc đã làm tròn','Trung bình qua 3 seed · E, CI, VaR, CVaR: nghìn USD đại diện · Rủi ro còn lại: % · seed_aggregation_ci95.csv')
    all_rows=[]
    for dist in ['lognormal','gamma']:
        for strategy in STRATEGIES:
            r=row(dist,'high',strategy)
            all_rows.append([dist,LABELS[strategy],fmt(r.expected_cost_mean/1000,2),fmt(r.expected_cost_ci95/1000,2),fmt(r.var95_mean/1000,2),fmt(r.cvar95_mean/1000,2),fmt(r.residual_risk_mean*100,1)+'%'])
    table(s,80,245,1440,['Mô hình','Chiến lược','E[C]','± CI95','VaR95','CVaR95','Còn lại (%)'],all_rows,[1.1,1.3,1,1,1,1.15,1],55)
    add(s,0,'Chỉ mở phụ lục khi cần đối chiếu con số cụ thể. Nói rõ mô hình, kịch bản rủi ro cao, chỉ số và đơn vị. E[C], CI, VaR95 và CVaR95 tính theo nghìn USD đại diện; rủi ro còn lại tính theo phần trăm. Cột ± CI95 là nửa độ rộng khoảng tin cậy Student-t quanh chi phí kỳ vọng. Rủi ro còn lại là kỳ vọng tổn thất giữ lại chia kỳ vọng tổn thất ban đầu trong cùng mô hình và kịch bản.',
        'Dùng để đối chiếu, không đọc toàn bảng trong phần chính.', 'seed_aggregation_ci95.csv')

    s=Slide('Trình diễn bằng dòng lệnh — không cần trang web','Phụ lục E / Tái lập','Mã lần chạy: '+meta['experiment_id'])
    s.text(80,246,1440,'01   Chạy lại quy trình',30,TEAL,True)
    s.text(164,299,1310,'.\\run_windows.bat',30,INK,True)
    s.text(80,391,1440,'02   Hiện kết quả A–E bằng dòng lệnh',30,TEAL,True)
    command_height=s.text(164,444,1310,demo+' --section C',26,INK,True)
    next_y=max(541,444+command_height+25)
    s.text(80,next_y,1440,'03   Kiểm tra dữ liệu và số liệu',30,TEAL,True)
    s.text(164,next_y+53,1300,'data/raw/ugransome.csv  →  manifest / SHA-256\nresults/latest.json  →  raw_results / samples / pipeline_log.json',27,GRAY)
    s.text(83,733,1430,'Bản trình diễn dùng kết quả đã lưu; mỗi lần chạy quy trình tạo mã lần chạy mới.',24,GRAY)
    add(s,0,'Em chạy run_demo.bat để hiện dữ liệu và kết quả bằng dòng lệnh. Mục A có nguồn và mã kiểm tra; C có chi phí, VaR, CVaR và từng lần chạy; E có độ nhạy, loại bỏ thành phần và tối ưu hóa. Em đổi sang kịch bản thấp, rồi sang Lognormal để thấy kết luận thay đổi. Không mở trang web hoặc tải dữ liệu lên mạng. Nếu thiếu thời gian, dùng bản xuất đã lưu thay vì chạy lại toàn bộ quy trình.',
        'Mở sẵn cửa sổ dòng lệnh và report/Ket_qua_terminal.txt trước buổi bảo vệ.', 'README.md; results/latest.json')

    # Follow the reference's academic sequence without importing its ML problem or metrics.
    s=Slide('Khoảng trống và phạm vi nghiên cứu của đồ án','1. GIỚI THIỆU','docs/paper_mapping.md · docs/assignment_alignment.md')
    for y,head,body in [
        (247,'Từ khung khái niệm đến quyết định định lượng',
         'Bài báo phân tích lịch sử chuyển giao rủi ro; đồ án xây khung thực nghiệm để so sánh phương án.'),
        (400,'So sánh có kiểm soát và truy nguyên được',
         'Cùng kịch bản và luồng ngẫu nhiên; lưu kết quả từng lần chạy, khoảng tin cậy và mẫu mô phỏng.'),
        (553,'Kiểm tra kết luận trước các giả định khác nhau',
         'Đối chiếu hai phân phối; phân tích độ nhạy, loại bỏ thành phần và tối ưu trong ngân sách.')]:
        s.text(82,y,1430,'□  '+head,31,INK,True)
        s.text(130,y+58,1370,'▪  '+body,28,INK)
    note_bar(s,'Đây là nhu cầu của đồ án, không phải tuyên bố toàn bộ lĩnh vực còn thiếu phương pháp.')
    add(s,35,'Bài báo cung cấp góc nhìn lịch sử về chuyển giao rủi ro. Đồ án bổ sung một thí nghiệm định lượng, có so sánh công bằng và lưu đủ bằng chứng. Việc bài báo không chạy Monte Carlo không phải thiếu sót của bài báo; em cũng không khẳng định đây là khoảng trống chưa ai nghiên cứu.',
        'Nêu khoảng trống của sản phẩm thực nghiệm DT144, không phóng đại tính mới.', 'docs/paper_mapping.md')

    s=Slide('Mục tiêu nghiên cứu','2. MỤC TIÊU NGHIÊN CỨU','Thiết kế nghiên cứu DT144 · config/scenarios.yaml')
    objectives=[
        'Xây dựng quy trình Python tái lập được từ dữ liệu Kaggle sẵn có.',
        f"So sánh {len(cfg['strategies'])} chiến lược trong {len(cfg['scenarios'])} kịch bản, qua {Slide.seed_count} lần chạy độc lập.",
        'Đo chi phí kỳ vọng, VaR95/99, CVaR95/99, rủi ro còn lại và khoảng tin cậy.',
        'Phân tích độ nhạy, loại bỏ thành phần, tối ưu ngân sách và rủi ro mô hình.'
    ]
    for i,text in enumerate(objectives):
        s.text(85,255+i*111,1420,'▪  '+text,32,INK)
    note_bar(s,'Đánh giá chiến lược tự giữ rủi ro, đầu tư biện pháp bảo vệ, bảo hiểm mạng và kết hợp.')
    add(s,30,'Đồ án có bốn mục tiêu: xây quy trình tái lập; so sánh đủ chiến lược và kịch bản; đánh giá cả chi phí kỳ vọng lẫn rủi ro đuôi; kiểm tra kết luận khi thay giả định. Đây là chỉ số chi phí và rủi ro, không phải độ chính xác của bài toán phân loại.',
        'Chốt mục tiêu trước khi trình bày dữ liệu và phương pháp.', 'docs/assignment_alignment.md; config/scenarios.yaml')

    s=Slide('Diễn giải kết quả và ý nghĩa ra quyết định','5. THẢO LUẬN','seed_aggregation_ci95.csv · convergence_summary.csv · optimization_best.csv')
    discussion=[
        f"Gamma / cao: bảo hiểm có E[C] {fmt(mean('gamma','high','insurance')/1000,1)} nghìn USD đại diện; kết hợp có CVaR95 {fmt(mean('gamma','high','control_plus_insurance','cvar95')/1000,1)} nghìn.",
        'Chi phí kỳ vọng thấp và rủi ro đuôi thấp không luôn thuộc cùng một chiến lược.',
        'Thay phân phối mức thiệt hại có thể đổi lựa chọn; không chọn Gamma chỉ vì kết quả dễ nhìn.',
        'CI giữa các lần chạy chỉ đo nhiễu Monte Carlo. Đuôi Lognormal chưa ổn định đầy đủ.',
        'Tối ưu hóa chỉ so sánh trong lưới thử và ngân sách giả định, chưa thay thế báo giá thực tế.'
    ]
    for i,text in enumerate(discussion):
        s.text(85,244+i*96,1420,'▪  '+text,29,INK)
    add(s,40,'Kết quả thể hiện sự đánh đổi giữa chi phí và rủi ro. '+takeaways['gamma_high']+' Khi đổi phân phối, quy mô tổn thất và lựa chọn có thể đổi. Khung này giúp nhìn rõ điều kiện đằng sau quyết định, không cung cấp một khuyến nghị cố định cho mọi doanh nghiệp.',
        'Giải thích điều kết quả cho phép nói và điều chưa cho phép nói.', 'seed_aggregation_ci95.csv; convergence_summary.csv')

    s=Slide('','TÀI LIỆU THAM KHẢO','Nguồn đã dùng trong đồ án DT144')
    s.title='Tài liệu tham khảo'
    # Use an unnumbered academic heading for the bibliography, as in the reference.
    references=[
        'Woods & Wolff (2025). A history of cyber risk transfer. Journal of Cybersecurity.',
        'DOI: 10.1093/cybsec/tyae028',
        'UGRansome — nghiên cứu gốc: DOI 10.3390/info12100405.',
        'Kaggle: nkongolo/ugransome-dataset. Bản lưu trên máy được nhận diện bằng SHA-256.',
        'Đề DT144 (144.docx), đề cương và các tài liệu đối chiếu trong docs/.',
        'Lưu ý: phiên bản, giấy phép và ngày tải bản dữ liệu trên máy chưa xác minh.'
    ]
    for i,text in enumerate(references):
        s.text(85,245+i*79,1420,'▪  '+text,29,INK)
    add(s,20,'Nguồn đã dùng gồm bài báo nền, nghiên cứu và bộ dữ liệu UGRansome, cùng đề DT144. Em phân biệt nguồn nghiên cứu với dữ liệu thực nghiệm và lưu mã kiểm tra cho bản dữ liệu trên máy. Thông tin chưa kiểm chứng được ghi rõ là chưa xác minh.',
        'Chỉ liệt kê nguồn gắn với đề tài DT144.', 'docs/paper_mapping.md; DATASET_NOTICE.md')

    s=Slide('', 'TRÂN TRỌNG CẢM ƠN', 'DT144 · Thảo luận và phản biện')
    s.title='Cảm ơn'
    s.text(80,330,1440,'TRÂN TRỌNG CẢM ƠN',58,INK,True,align='ctr')
    s.text(180,447,1240,'Kính mời thầy/cô góp ý và đặt câu hỏi.',33,INK,align='ctr')
    add(s,10,'Em xin kết thúc phần trình bày. Em cảm ơn thầy cô đã lắng nghe và mong nhận được góp ý về dữ liệu, giả định và thiết kế thực nghiệm.',
        'Dừng để nhận câu hỏi; chỉ mở phụ lục khi cần.', 'Không có số liệu mới')

    s=Slide('Lý thuyết mô hình tổn thất tổng hợp','3. DỮ LIỆU VÀ PHƯƠNG PHÁP','Mô hình mở rộng DT144 · src/simulation.py · src/loss_models.py')
    s.text(85,241,1420,'•  Tần suất mô tả số sự cố trong một năm; mức thiệt hại mô tả tổn thất của một sự cố.',32)
    s.text(100,346,1400,'N ~ Poisson(λ);     G = L_1 + L_2 + ... + L_N',43,INK,True,align='ctr')
    s.text(85,438,1420,'•  L_i độc lập, cùng phân phối và độc lập với N; G = 0 khi N = 0.',32)
    s.text(85,520,1420,'•  Lognormal là mô hình cơ sở; Gamma là biến thể so sánh. Pareto chỉ là ứng viên ước lượng.',32)
    s.text(100,624,1400,'Khi E[L] hữu hạn: E[G] = λ × E[L].',37,INK,True,align='ctr')
    note_bar(s,'λ là giả định trong cấu hình; thiếu dữ liệu phơi nhiễm để ước lượng tần suất của tổ chức.')
    add(s,40,'Tổn thất năm dùng mô hình Poisson tổng hợp. Số sự cố N có phân phối Poisson; tổn thất L của mỗi sự cố được lấy từ phân phối mức thiệt hại. Các tổn thất và N được giả định độc lập. Tổng tổn thất G bằng không nếu không có sự cố. Kỳ vọng tổng bằng lambda nhân kỳ vọng mức thiệt hại khi kỳ vọng này hữu hạn. Đây là mô hình mở rộng, không phải thuật toán do bài báo lịch sử đề xuất.',
        'Phân biệt tần suất, mức thiệt hại và tổng tổn thất năm; nêu điều kiện hữu hạn của kỳ vọng.', 'src/simulation.py; src/loss_models.py; docs/experimental_protocol.md')

    control=cfg['strategies']['control']
    s=Slide('Lý thuyết tác động của Cyber Control','3. DỮ LIỆU VÀ PHƯƠNG PHÁP','Mô hình mở rộng DT144 · src/control.py · config/scenarios.yaml')
    s.text(85,241,1420,'•  Biện pháp bảo vệ giảm tần suất, mức thiệt hại hoặc cả hai, đồng thời phát sinh chi phí đầu tư.',32)
    s.text(100,347,1400,'λ_c = (1 − e_f) × λ;     L_c = (1 − e_s) × L',43,INK,True,align='ctr')
    s.text(85,445,1420,'•  e_f và e_s là tỷ lệ giảm tần suất và mức thiệt hại, nằm trong khoảng [0, 1].',32)
    s.text(85,531,1420,'•  p_0 là phí bảo hiểm gốc; δ là tỷ lệ giảm phí giả định: p_eff = p_0 × (1 − δ).',32)
    s.text(85,620,1420,f"Cấu hình: e_f = {fmt(control['control_frequency_reduction'],2)}; e_s = {fmt(control['control_severity_reduction'],2)}; chi phí bảo vệ = {fmt(control['control_cost'],0)} USD đại diện/năm.",29,INK,True)
    note_bar(s,'Hiệu quả bảo vệ và giảm phí là giả định; không phải ước lượng nhân quả từ UGRansome.')
    add(s,40,'Biện pháp bảo vệ được mô hình hóa qua hai tác động. e_f giảm tham số tần suất; e_s giảm mức thiệt hại của mỗi sự cố. Hai tỷ lệ từ không đến một; không mặc định biện pháp loại hết rủi ro. Chi phí bảo vệ được cộng vào tổng chi phí năm. Khi kết hợp bảo hiểm, phí có thể giảm theo tỷ lệ delta đã cấu hình. Đây là giả định về khuyến khích, không phải quan hệ nhân quả suy ra từ dữ liệu.',
        'Giải thích tác động bảo vệ và chi phí; tách giả định khỏi bằng chứng dữ liệu.', 'src/control.py; config/scenarios.yaml')

    s=Slide('Mô hình Cyber Insurance và tổng chi phí','3. DỮ LIỆU VÀ PHƯƠNG PHÁP','Mô hình mở rộng DT144 · src/insurance.py · src/strategies.py')
    s.text(85,239,1420,'•  Bảo hiểm chuyển giao một phần tổn thất, có phí bảo hiểm, mức khấu trừ, hạn mức và tỷ lệ chi trả.',32)
    s.text(100,338,1400,'I(G_c) = q × min[max(G_c − d, 0), M]',43,INK,True,align='ctr')
    s.text(85,426,1420,'•  G_c: tổn thất năm sau bảo vệ; d: mức khấu trừ; M: hạn mức trước tỷ lệ chi trả; q: tỷ lệ bên bảo hiểm trả.',31)
    s.text(100,522,1400,'R = G_c − I(G_c);     C = K_c + p_eff + R',41,INK,True,align='ctr')
    s.text(85,608,1420,'•  R: tổn thất giữ lại; K_c: chi phí bảo vệ. Tổng chi phí gồm chi phí cố định và tổn thất giữ lại.',31)
    note_bar(s,'Hợp đồng áp dụng tổng tổn thất năm; chi trả tối đa q × M. Chưa mô hình mọi điều khoản loại trừ.')
    add(s,40,'Mức khấu trừ áp dụng lên tổng tổn thất năm sau bảo vệ. Bên bảo hiểm trả tỷ lệ q của lớp tổn thất trên mức khấu trừ nhưng không vượt hạn mức M. Khoản chi trả tối đa là q nhân M, không phải M khi q nhỏ hơn một. Tổn thất giữ lại bằng tổn thất trước bảo hiểm trừ khoản chi trả. Tổng chi phí gồm chi phí bảo vệ, phí bảo hiểm sau giảm phí và tổn thất giữ lại. Mô hình chưa biểu diễn đủ điều khoản loại trừ thực tế.',
        'Trình bày rõ ký hiệu, cách áp dụng và giới hạn hợp đồng mô phỏng.', 'src/insurance.py; src/strategies.py; metadata.json → insurance_basis')

    primary = [0,1,2,21,22,3,26,27,28,4,6,7,8,9,10,11,12,13,16,23,17,18,24,25]
    appendix = [19,5,14,15,20]
    slides = [slides[i] for i in primary + appendix]
    notes = [notes[i] for i in primary + appendix]
    for index, item in enumerate(notes, 1):
        item['slide'] = index
        if index > len(primary):
            item['seconds'] = 0

    finalize_table_captions(slides)
    for index, slide in enumerate(slides,1):
        slide.footer(index,len(slides),'.'.join(reversed(meta['created_at_utc'][:10].split('-'))))
    validate_slide_content(slides)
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
        draw.text((x+7,y+302),f'{i+1:02d}  {slide.title[:62]}',font=ImageFont.truetype(presentation_font(),14),fill='#'+INK)
    contact.save(out/'Tong_quan_slide.png')
    sources={}
    embedded_figures=[]
    for index,slide in enumerate(slides,1):
        for number,picture in enumerate(slide.pictures,1):
            relative=picture['path'].resolve().relative_to(run.resolve()).as_posix()
            digest=hashlib.sha256(picture['data']).hexdigest()
            if hashlib.sha256(picture['path'].read_bytes()).hexdigest()!=digest:
                raise ValueError(f'Project figure changed during build: {relative}')
            sources[relative]=digest
            embedded_figures.append({'slide':index,'source':relative,'sha256':digest,
                                    'media':f'ppt/media/dt144_figure_{index}_{number}.png',
                                    'description':picture['alt'],'bounds':picture['bounds']})
    for file in [raw/'metadata.json', raw/'seed_aggregation_ci95.csv',raw/'sensitivity_runs.csv',raw/'ablation_runs.csv',raw/'optimization_best.csv',raw/'paired_comparisons_ci95.csv',raw/'convergence_summary.csv',run/'pipeline_log.json',run/'report/data_manifest.json']:
        sources[file.relative_to(run).as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    main.to_csv(out/'Ket_qua_tung_seed.csv',index=False)
    write_guide(project_root,out,notes,meta,log,run)
    artifact_hashes={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in out.rglob('*') if p.is_file()}
    payload={'run_id':meta['experiment_id'],'run_path':str(run),'slides':len(slides),
             'format_reference':'BaoCao-09.8.2025.pptx; section structure only; no school branding',
             'project_title':PROJECT_TITLE,'text_font':'Times New Roman','logo_used':False,
             'section_headings':[slide.section for slide in slides],
             'sources_sha256':sources,'embedded_figures':embedded_figures,'evidence':evidence,'notes':notes,
             'artifacts_sha256':artifact_hashes,
             'layout_validation':{'all_elements_within_canvas':True,'canvas':[W,H]}}
    (out/'Nguon_so_lieu.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    with ZipFile(out/'DT144_Bao_ve.pptx') as package:
        assert package.testzip() is None
        for name in package.namelist():
            if name.endswith(('.xml','.rels')):
                ET.fromstring(package.read(name))
        assert len([x for x in package.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',x)])==len(slides)
    print(json.dumps({'output':str(out),'slides':len(slides),'run':meta['experiment_id'],
                      'speaker_seconds':sum(n['seconds'] for n in notes),'source_hashes_verified':len(sources)},ensure_ascii=False))


def write_guide(project_root,out,notes,meta,log,run=None):
    sys.path.insert(0,str(project_root/'scripts'))
    from generate_report import write_docx
    total=sum(n['seconds'] for n in notes)
    cfg=meta['config']
    demo=demo_command(run or project_root/'results/runs'/meta['experiment_id'], project_root)
    policy=cfg['strategies']['control_plus_insurance']
    sigma=next(x['sigma'] for x in meta['candidate_fits'] if x['distribution']=='lognormal')
    sections=[{'title':'HƯỚNG DẪN THUYẾT TRÌNH — DT144', 'paragraphs':[
        f'Dùng cùng DT144_Bao_ve.pptx. Có {sum(n["seconds"] > 0 for n in notes)} slide chính (gồm trang mở đầu) và {sum(n["seconds"] == 0 for n in notes)} phụ lục. Thời lượng gợi ý: '+fmt(total/60,1)+' phút; phụ lục chỉ mở khi cần.',
        'Luyện cách diễn đạt theo ý của mình. Mỗi slide chỉ giữ một thông điệp; nhìn hội đồng thay vì đọc nguyên văn. Lời thoại dưới đây là gợi ý để tập, không phải văn bản phải học thuộc.',
        'Mở đầu bằng đúng tên đề tài, khái niệm chuyển giao rủi ro và cơ sở lý thuyết. Trình bày định nghĩa/ký hiệu trước công thức; không đặt tiêu đề dạng câu hỏi. Khi đọc kết quả, nói đủ mô hình, kịch bản, chỉ số và đơn vị.',
        'Mã lần chạy: '+meta['experiment_id']+'. Chỉ dùng số của lần chạy này; Nguon_so_lieu.json ghi CSV và mã kiểm tra nguồn.',
        'Chuẩn bị: điền nhóm/lớp; mở slide, cửa sổ dòng lệnh và thư mục kết quả. Phóng to chữ, tắt thông báo, kiểm tra font và máy chiếu. Không mở trang web hoặc tải dữ liệu lên mạng. PDF giữ bố cục nhưng không chỉnh sửa trực tiếp được.',
        'Quy ước: giữ tên chiến lược Risk Retention, Cyber Control, Cyber Insurance, Control + Insurance bằng tiếng Anh. Giải thích ý nghĩa bằng tiếng Việt theo bảng thuật ngữ; không đổi tên giữa các biểu đồ. Tên đề tài giữ nguyên theo đề DT144.',
        'Slide 12, 13, 16, 17 và phụ lục 28 nhúng ảnh PNG do script của project sinh từ cùng lần chạy. Đọc trục, chú giải và đơn vị trước kết luận; nguồn và mã kiểm tra từng ảnh nằm trong Nguon_so_lieu.json. Không kéo giãn hoặc sửa số trong ảnh.'
    ]}]
    md=['# Hướng dẫn thuyết trình DT144','','Mã lần chạy: `'+meta['experiment_id']+'`',
        '',f'{sum(n["seconds"] > 0 for n in notes)} slide chính + {sum(n["seconds"] == 0 for n in notes)} phụ lục · khoảng {fmt(total/60,1)} phút. Lời thoại dùng để tập, không đọc nguyên văn.','']
    for start in range(0,len(GLOSSARY),6):
        title=f'Thuật ngữ thống nhất — phần {start//6+1}'
        paragraphs=GLOSSARY[start:start+6]
        sections.append({'title':title,'paragraphs':paragraphs})
        md += ['## '+title,'',*[p+'\n' for p in paragraphs]]
    for item in notes:
        paragraphs=[f"Thời lượng: {item['seconds']} giây." if item['seconds'] else 'Phụ lục: không tính vào thời lượng chính.',
                    'Ý cần giữ: '+item['point'],'Lời nói gợi ý: '+item['speech'],
                    'Truy nguyên số liệu: '+item['source']]
        if item['warning']:
            paragraphs.append('Điểm dễ bị hỏi / cần nói chính xác: '+item['warning'])
        sections.append({'title':f"Slide {item['slide']:02d} — {item['title']}",'paragraphs':paragraphs})
        md += [f"## Slide {item['slide']:02d} — {item['title']}",'',*[p+'\n' for p in paragraphs]]
    qa=[
        ('Vì sao không dùng học máy?', 'Đề yêu cầu so sánh quyết định quản trị rủi ro. Mô phỏng Monte Carlo và phân tích quyết định giải quyết trực tiếp mục tiêu này. Không có nhiệm vụ phân loại nên độ chính xác không phải chỉ số chính.'),
        ('Đã tái lập được gì từ bài báo?', 'Vận dụng có chọn lọc bốn thách thức: phạm vi bảo hiểm, khả năng thanh toán, thu thập dữ liệu và cơ chế khuyến khích. Bài báo là nghiên cứu lịch sử; mô hình định lượng là phần mở rộng của đồ án.'),
        ('Dữ liệu có thật không?', 'Tệp nguồn lấy từ Kaggle. UGRansome là dữ liệu dẫn xuất có dấu hiệu tổng hợp; USD chỉ là biến đại diện. Không khẳng định mỗi dòng là hồ sơ bồi thường độc lập. Mẫu Monte Carlo là dữ liệu mô phỏng.'),
        ('Lấy lambda ở đâu?', f"Lambda cơ sở {cfg['frequency']['lambda']} là giả định trong cấu hình, không suy ra từ số bản ghi. Dữ liệu thiếu số tổ chức và thời gian được theo dõi để tính tần suất; vì vậy cần phân tích độ nhạy tần suất."),
        ('Vì sao Lognormal cho số lớn hơn Gamma?', f'Lognormal có sigma ước lượng khoảng {fmt(sigma,2)}. Kỳ vọng lý thuyết exp(mu + sigma²/2) nhạy với sigma, có thể cao hơn trung bình mẫu. Đây là rủi ro mô hình, được công bố bằng chẩn đoán và so sánh phân phối.'),
        ('Gamma có AIC thấp hơn thì chắc chắn đúng hơn không?', 'Không. AIC chỉ so sánh tương đối trên mẫu ước lượng. Cần kiểm tra ngoài mẫu, độ phù hợp phần đuôi và bất định tham số trước khi dự báo thực tế.'),
        ('Vì sao khoảng tin cậy Lognormal rộng?', 'Các tổn thất cực đoan hiếm gặp làm ước lượng biến động. Tăng cỡ mẫu mỗi lần chưa thay thế việc tăng số lần chạy và phân tích bất định tham số. Chưa thể khẳng định phương án ổn định.'),
        ('Vì sao phải kiểm soát giá trị khởi tạo ngẫu nhiên?', 'Cùng giá trị khởi tạo chưa đủ nếu đổi lambda làm lệch thứ tự lấy mẫu tổn thất. Lọc Poisson dùng chung ngưỡng bao tần suất và luồng lấy mẫu; giảm lambda giữ tập con sự cố. Cách này giảm nhiễu so sánh, không sửa số bằng tay và không thay thế kiểm chứng ngoài mẫu.'),
        ('CVaR khác VaR thế nào?', 'VaR là ngưỡng phân vị. CVaR là bình quân đúng phần đuôi trên theo khối lượng xác suất. Với 99 số 0 và một tổn thất 100, CVaR95 bằng 20. Kiểm thử hồi quy bao phủ giá trị bằng không, giá trị trùng và trọng số biên.'),
        ('Vì sao rủi ro còn lại khác chi phí kỳ vọng?', 'Rủi ro còn lại dùng tổn thất giữ lại chia tổn thất ban đầu. Tổng chi phí còn cộng phí bảo hiểm và chi phí bảo vệ. Do đó giảm rủi ro còn lại chưa chắc giảm tổng chi phí.'),
        ('Hạn mức có phải khoản chi trả tối đa không?', f"Hạn mức áp dụng trước tỷ lệ chi trả. Với hạn mức {fmt(policy['limit'],0)} và tỷ lệ {fmt(policy['coinsurance']*100,0)}%, khoản trả tối đa là {fmt(policy['limit']*policy['coinsurance'],0)} USD đại diện. Hợp đồng theo tổng tổn thất năm, không theo từng sự cố."),
        ('Tối ưu hóa có tìm được nghiệm tối ưu toàn cục không?', 'Không. Đây là phương án có hàm mục tiêu thấp nhất trong lưới đã cấu hình, thỏa ngân sách chi phí cố định. Quan hệ giữa giá và mức bảo vệ/hạn mức là giả định phải công khai.'),
        ('Vì sao tách lần chạy lựa chọn và đánh giá?', 'Để không báo lại chính nhiễu đã dùng chọn phương án. Các giá trị khởi tạo đánh giá khác nhóm lựa chọn giúp kiểm tra lại, nhưng chưa thay thế kiểm chứng bằng dữ liệu độc lập.'),
        ('Kiểm thử đạt có chứng minh mô hình đúng thực tế không?', 'Kiểm thử xác nhận cách tính và các bất biến toán học/tài chính, không chứng minh giả định phản ánh doanh nghiệp thật. Khả năng áp dụng thực tế vẫn là giới hạn.'),
        ('Đóng góp riêng là gì?', 'Chuyển khung khái niệm thành phép đo; lưu nguồn, mẫu và cấu hình; kiểm tra CVaR khi có giá trị trùng; so sánh hai phân phối; phân tích độ nhạy, loại bỏ thành phần và tối ưu với lần chạy đánh giá riêng.'),
        ('Nếu có thêm thời gian sẽ làm gì?', 'Ưu tiên dữ liệu sự cố/bồi thường có mức phơi nhiễm rõ ràng; đánh giá phần đuôi và bất định tham số bằng lấy mẫu lại; kiểm tra hội tụ qua nhiều lần chạy; sau đó mô hình tương quan và hợp đồng theo từng sự cố.')]
    for start in range(0,len(qa),4):
        group=qa[start:start+4]
        paras=[]
        for question,answer in group:
            paras.extend(['Hỏi: '+question,'Trả lời gợi ý: '+answer])
        sections.append({'title':f'Phản biện — nhóm {start//4+1}','paragraphs':paras})
        md += ['## Câu hỏi phản biện','',*[p+'\n' for p in paras]]
    checklist=[
        'Nếu có 8 phút: tóm tắt giới thiệu/mục tiêu (2–5); nêu định nghĩa và công thức cốt lõi (6–11), hai kết quả chính (12–15), tóm tắt mở rộng (16–18) rồi kết luận (22). Không đọc toàn bộ bảng.',
        'Bản đầy đủ khoảng 17 phút. Nếu có 15 phút, rút ngắn giới thiệu và nêu một kết quả chính mỗi phân tích; giữ lý thuyết, giả định và rủi ro mô hình. Năm phụ lục chỉ mở khi cần.',
        f'Trình diễn: {demo} --section A để kiểm tra nguồn; đổi A thành C để đọc kết quả hoặc E để xem mở rộng. Giữ nguyên --run. Thêm --scenario high --distribution lognormal để chỉ rủi ro mô hình; --scenario low --distribution gamma để đổi kịch bản.',
        'Nếu cửa sổ dòng lệnh lỗi: dùng report/Ket_qua_terminal.txt, PDF và phụ lục. Không chỉnh số tay để khớp lời nói.',
        'Không nói: “dữ liệu hoàn toàn thực”, “tốt hơn bài báo”, “Gamma chắc chắn đúng”, “đã tìm tối ưu toàn cục”, hoặc “khoảng tin cậy phản ánh toàn bộ bất định thực tế”.',
        'Trước khi nộp: xác minh giấy phép, phiên bản và ngày tải dữ liệu; bổ sung thông tin nhóm; mở thử PowerPoint/máy chiếu. Nếu chạy lại quy trình, phải dùng slide và tài liệu của cùng mã lần chạy mới.'
    ]
    sections.append({'title':'Tập dượt và demo','paragraphs':checklist})
    md += ['## Tập dượt và demo','',*[p+'\n' for p in checklist]]
    write_docx(sections,out/'Huong_dan_thuyet_trinh.docx',font_name='Times New Roman')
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
