"""Presentation output contracts: readable academic header and native editable content."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import pytest


def test_reference_format_renders_centered_section_and_editable_body(tmp_path):
    from scripts.build_presentation import Slide, deck_package, PNS, ANS
    slide = Slide('So sánh chi phí và rủi ro', '06 / Kết quả chính', 'CSV của run')
    slide.text(80,250,1440,'Kết quả giữ nguyên từ thực nghiệm.',30)
    slide.caption('Hình 1. Chi phí kỳ vọng theo chiến lược', 680)
    slide.footer(1,1,'08.12.2026')
    root = ET.fromstring(slide.xml())
    ns={'a':ANS,'p':PNS}
    paragraphs=root.findall('.//a:p',ns)
    centered=[''.join(p.itertext()) for p in paragraphs if p.find('a:pPr',ns).get('algn')=='ctr']
    assert '4. KẾT QUẢ THỰC NGHIỆM' in centered
    assert 'Hình 1. Chi phí kỳ vọng theo chiến lược' in centered
    assert root.find('.//p:pic',ns) is None
    assert root.find('.//p:bg//a:srgbClr',ns).get('val')=='FFF4DF'
    assert all(x.get('val')=='000000' for x in root.findall('.//a:rPr/a:solidFill/a:srgbClr',ns))
    assert all(x.get('typeface')=='Times New Roman' for x in root.findall('.//a:latin',ns))
    template=Path('presentation/DT144_Cyber_Risk_Transfer_Final.pptx')
    output=tmp_path/'deck.pptx'
    deck_package(template,[slide],output)
    with ZipFile(output) as package:
        assert package.testzip() is None
        assert 'ppt/media/dt144_reference_cover.png' not in package.namelist()
        assert 'Kết quả giữ nguyên' in package.read('ppt/slides/slide1.xml').decode('utf-8')
        rel=ET.fromstring(package.read('ppt/slides/_rels/slide1.xml.rels'))
        assert not any(x.get('Id')=='rIdBrand' for x in rel)
        core=ET.fromstring(package.read('docProps/core.xml'))
        assert core.find('{http://purl.org/dc/elements/1.1/}title').text=='Cyber risk transfer và chiến lược bảo hiểm mô phỏng'
        theme=ET.fromstring(package.read('ppt/theme/theme1.xml'))
        assert all(x.get('typeface')=='Times New Roman' for x in theme.findall('.//{'+ANS+'}latin'))


def test_centered_text_rejects_overflow_instead_of_clipping():
    from scripts.build_presentation import Slide
    slide=Slide('Chỉ số', '05 / Cách đọc kết quả', '')
    with pytest.raises(ValueError,match='overflows'):
        slide.text(80,250,500,'Dòng dài phải có đủ chiều cao để trình bày rõ ràng.',30,height=10,align='ctr')


def test_takeaways_follow_saved_winners_when_configuration_changes():
    import pandas as pd
    from scripts.build_presentation import strategy_takeaways
    rows=[]
    for scenario in ['low','medium','high']:
        for strategy,mean,tail in [('self_retain',10,100),('control',15,60),
                                   ('insurance',20,40),('control_plus_insurance',25,20)]:
            rows.append(dict(distribution='gamma',scenario=scenario,strategy=strategy,
                             expected_cost_mean=mean,cvar95_mean=tail))
    frame=pd.DataFrame(rows)
    text=strategy_takeaways(frame)
    assert 'E[C] thấp nhất: Risk Retention' in text['gamma_high']
    assert 'CVaR95 thấp nhất: Control + Insurance' in text['gamma_high']
    frame.loc[(frame.scenario=='high')&(frame.strategy=='insurance'),'expected_cost_mean']=1
    frame.loc[(frame.scenario=='high')&(frame.strategy=='control'),'cvar95_mean']=1
    text=strategy_takeaways(frame)
    assert 'E[C] thấp nhất: Cyber Insurance' in text['gamma_high']
    assert 'CVaR95 thấp nhất: Cyber Control' in text['gamma_high']
    assert 'Thấp: Risk Retention' in text['scenarios'] and 'Cao: Cyber Insurance' in text['scenarios']


def test_table_numbers_follow_display_order_not_creation_order():
    from scripts.build_presentation import Slide, finalize_table_captions
    first=Slide('Bảng tạo trước','06 / Kết quả chính','')
    second=Slide('Bảng chiếu trước','06 / Kết quả chính','')
    for slide in [first,second]:
        slide.table_caption=(80,210,1440,slide.title)
    finalize_table_captions([second,first])
    assert 'Bảng 1. Bảng chiếu trước' in second.xml().decode('utf-8')
    assert 'Bảng 2. Bảng tạo trước' in first.xml().decode('utf-8')


def test_submission_does_not_redistribute_obsolete_school_branding(tmp_path):
    from scripts.package_submission import source_files
    asset=tmp_path/'presentation/sample_cover.png'
    asset.parent.mkdir()
    asset.write_bytes(b'user-provided reference; not part of the current design')
    assert asset not in source_files(tmp_path)


def test_formal_deck_rejects_interrogative_content_and_wrong_project_title():
    from scripts.build_presentation import Slide, validate_slide_content
    cover=Slide('', 'Báo cáo DT144', '')
    cover.text(80,235,1440,'Cyber risk transfer\nvà chiến lược bảo hiểm mô phỏng',45)
    validate_slide_content([cover])
    question=Slide('Một câu hỏi?', '01 / Giới thiệu', '')
    with pytest.raises(ValueError,match='interrogative'):
        validate_slide_content([cover,question])
    other=Slide('Tên đề tài khác', '01 / Giới thiệu', '')
    with pytest.raises(ValueError,match='project title'):
        validate_slide_content([other])


def test_presenter_docx_can_use_same_explicit_times_new_roman_font(tmp_path):
    from scripts.generate_report import write_docx
    path=tmp_path/'guide.docx'
    write_docx([dict(title='Lý thuyết',paragraphs=['Tổn thất và chi phí.'])],path,
               font_name='Times New Roman')
    with ZipFile(path) as package:
        document=ET.fromstring(package.read('word/document.xml'))
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    fonts=document.findall('.//w:rFonts',ns)
    assert len(fonts)==2
    assert all(font.get('{'+ns['w']+'}ascii')=='Times New Roman' for font in fonts)


def test_project_figure_keeps_original_bytes_aspect_and_relationship(tmp_path):
    from PIL import Image
    from scripts.build_presentation import Slide, deck_package, PNS, ANS, RNS
    source=tmp_path/'cost.png'
    Image.new('RGB',(200,100),'#123456').save(source)
    slide=Slide('Kết quả','4. KẾT QUẢ THỰC NGHIỆM','')
    slide.picture(source,100,250,600,400,alt='Hình chi phí từ project')
    xml=ET.fromstring(slide.xml())
    ns={'p':PNS,'a':ANS}
    picture=xml.find('.//p:pic',ns)
    assert picture is not None
    offset=picture.find('p:spPr/a:xfrm/a:off',ns)
    extent=picture.find('p:spPr/a:xfrm/a:ext',ns)
    assert (int(offset.get('x')),int(offset.get('y'))) == (100*7620,300*7620)
    assert (int(extent.get('cx')),int(extent.get('cy'))) == (600*7620,300*7620)
    assert slide.image.getpixel((110,310)) == (18,52,86)
    output=tmp_path/'figures.pptx'
    deck_package(Path('presentation/DT144_Cyber_Risk_Transfer_Final.pptx'),[slide],output)
    with ZipFile(output) as package:
        rid=picture.find('.//a:blip',ns).get('{'+RNS+'}embed')
        rels=ET.fromstring(package.read('ppt/slides/_rels/slide1.xml.rels'))
        relationship=next(item for item in rels if item.get('Id')==rid)
        assert relationship.get('Type').endswith('/image')
        target=relationship.get('Target').replace('../','ppt/',1)
        assert package.read(target)==source.read_bytes()
        assert picture.find('p:nvPicPr/p:cNvPr',ns).get('descr')=='Hình chi phí từ project'


@pytest.mark.parametrize('case',['missing','jpeg','outside','zero'])
def test_project_picture_rejects_unusable_source_or_box(tmp_path,case):
    from PIL import Image
    from scripts.build_presentation import Slide
    source=tmp_path/'figure.png'
    Image.new('RGB',(20,10)).save(source,format='JPEG' if case=='jpeg' else 'PNG')
    if case=='missing':
        source=tmp_path/'absent.png'
    slide=Slide('Kết quả','4. KẾT QUẢ THỰC NGHIỆM','')
    expected=FileNotFoundError if case=='missing' else ValueError
    with pytest.raises(expected):
        slide.picture(source,1590 if case=='outside' else 100,250,0 if case=='zero' else 600,400)
