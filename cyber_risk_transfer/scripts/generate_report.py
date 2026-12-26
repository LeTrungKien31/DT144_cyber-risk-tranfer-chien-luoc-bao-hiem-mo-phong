"""Generate figures and a traceable report draft from one completed run."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.analysis import aggregate_seed_results
from src.dashboard_data import SCENARIO_LABELS
from scripts.presentation_terms import STRATEGY_LABELS


def table_rows(frame, columns, digits=2):
    frame = frame[columns].copy()
    for col in frame.select_dtypes(include='number'):
        frame[col] = frame[col].round(digits)
    return [list(frame.columns), *frame.astype(str).values.tolist()]


def plot_gamma_high_cost_risk(aggregated):
    """Plot saved Gamma/high means and between-seed Student-t CI, not baseline data."""
    selected = aggregated[(aggregated.distribution == 'gamma') &
                          (aggregated.scenario == 'high')].set_index('strategy')
    strategies = list(STRATEGY_LABELS)
    if (len(selected) != 4 or not selected.index.is_unique or
            set(selected.index) != set(strategies)):
        raise ValueError('Gamma/high figure needs exactly four unique strategies')
    selected = selected.loc[strategies]
    columns = ['expected_cost_mean', 'expected_cost_ci95', 'cvar95_mean', 'cvar95_ci95']
    values = selected[columns].to_numpy(dtype=float)
    if (not np.isfinite(values).all() or (values < 0).any() or
            not (selected.n_runs >= 3).all()):
        raise ValueError('Gamma/high figure needs finite nonnegative metrics and >=3 runs')
    fig, ax = plt.subplots(figsize=(12, 4.4))
    positions = np.arange(len(strategies))
    upper_bound = 0.
    for metric, label, offset, color in [
            ('expected_cost', 'Chi phí kỳ vọng', -.18, '#1f77b4'),
            ('cvar95', 'CVaR95 tổng chi phí', .18, '#ff7f0e')]:
        means = selected[metric + '_mean'].to_numpy() / 1000
        halves = selected[metric + '_ci95'].to_numpy() / 1000
        bars = ax.bar(positions + offset, means, yerr=halves, width=.34,
                      color=color, label=label, capsize=3,
                      error_kw={'elinewidth': 1, 'capthick': 1})
        ax.bar_label(bars, labels=[f'{value:.1f}'.replace('.', ',') for value in means],
                     padding=4, fontsize=12)
        upper_bound = max(upper_bound, float((means + halves).max()))
    ax.set_ylim(0, max(upper_bound, 1.) * 1.18)
    ax.set_xticks(positions, list(STRATEGY_LABELS.values()))
    ax.set_xlabel('Chiến lược')
    ax.set_ylabel('Nghìn USD đại diện / năm')
    ax.set_title('Gamma · Rủi ro cao · Trung bình ± CI95 Student-t')
    ax.legend()
    fig.tight_layout()
    return fig


def manifest_for_report(metadata):
    """Use only provenance captured with this run, never current global data."""
    manifest = metadata.get('input_manifest')
    if not manifest or manifest.get('processed_loss_sha256') != metadata.get('data_sha256'):
        raise ValueError('Run lacks a verified input manifest; rerun formal pipeline')
    return manifest


def write_docx(sections, destination, *, font_name=None):
    """Minimal OOXML with explicit section page breaks; no Word automation needed."""
    from PIL import Image
    def paragraph(text, size=22, bold=False):
        font = escape(font_name, {'"':'&quot;'}) if font_name else None
        font_props = f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/>' if font else ''
        props = f'<w:rPr>{font_props}<w:sz w:val="{size}"/>' + ('<w:b/>' if bold else '') + '</w:rPr>'
        return '<w:p><w:r>' + props + '<w:t xml:space="preserve">' + escape(str(text)) + '</w:t></w:r></w:p>'
    body, relationships, images = [], [], []
    for index, section in enumerate(sections):
        if index:
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        body.append(paragraph(section['title'], 30, True))
        for text in section.get('paragraphs', []):
            body.append(paragraph(text))
        if section.get('table'):
            body.append('<w:tbl><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4"/><w:bottom w:val="single" w:sz="4"/><w:insideH w:val="single" w:sz="4"/></w:tblBorders></w:tblPr>')
            for row in section['table']:
                body.append('<w:tr>' + ''.join('<w:tc>' + paragraph(cell, 16) + '</w:tc>' for cell in row) + '</w:tr>')
            body.append('</w:tbl>')
        figure = section.get('figure')
        if figure:
            with Image.open(figure) as raster:
                scale=min(5669280/raster.width,3401568/raster.height)
                cx,cy=round(raster.width*scale),round(raster.height*scale)
            image_id = len(images) + 1
            images.append(figure)
            relationships.append(f'<Relationship Id="rId{image_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image{image_id}.png"/>')
            body.append(f'<w:p><w:r><w:drawing><wp:inline><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{image_id}" name="Figure {image_id}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{image_id}" name="Figure"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rId{image_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
    body.append('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/></w:sectPr>')
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
    with ZipFile(destination, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr('_rels/.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr('word/document.xml', f'<w:document {ns}><w:body>' + ''.join(body) + '</w:body></w:document>')
        archive.writestr('word/_rels/document.xml.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(relationships) + '</Relationships>')
        for index, path in enumerate(images, 1):
            archive.write(path, f'word/media/image{index}.png')


def write_slides(sections, destination):
    """Reuse the existing deck package; replace visible content with current-run evidence."""
    template = ROOT / 'presentation/DT144_Cyber_Risk_Transfer_Final.pptx'
    if not template.exists():
        raise FileNotFoundError(template)
    ns = {'p':'http://schemas.openxmlformats.org/presentationml/2006/main',
          'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
    package_ns = 'http://schemas.openxmlformats.org/package/2006/relationships'
    selected = [sections[i] for i in [0,1,2,3,4,5,6,8,9,10,11,12,13,16,18,20]]
    def shape(identifier, text, x, y, width, height, size):
        paragraphs = ''.join('<a:p><a:r><a:rPr lang="vi-VN" sz="' + str(size) + '"/><a:t>' + escape(p) + '</a:t></a:r></a:p>' for p in text)
        return f'<p:sp><p:nvSpPr><p:cNvPr id="{identifier}" name="Text {identifier}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{width}" cy="{height}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>{paragraphs}</p:txBody></p:sp>'
    with ZipFile(template) as original, ZipFile(destination, 'w', ZIP_DEFLATED) as output:
        presentation = ET.fromstring(original.read('ppt/presentation.xml'))
        size = presentation.find('p:sldSz', ns)
        width, height = int(size.get('cx')), int(size.get('cy'))
        replacements = {}
        for index, section in enumerate(selected, 1):
            margin = int(width * .04)
            title = shape(2, [section['title']], margin, int(height*.04), int(width*.92), int(height*.15), 2600)
            figure = section.get('figure')
            body_width = int(width * (.43 if figure else .92))
            paragraphs = section['paragraphs'][:3]
            if section.get('table') and not figure:
                paragraphs = paragraphs[:2] + [' | '.join(map(str,row)) for row in section['table'][:7]]
            body = shape(3, paragraphs, margin, int(height*.23), body_width, int(height*.65), 1550)
            footer = shape(4, [f'DT144 | {index}/16 | Run: ' + destination.parents[1].name], margin, int(height*.94), int(width*.92), int(height*.04), 900)
            relpath = f'ppt/slides/_rels/slide{index}.xml.rels'
            relroot = ET.fromstring(original.read(relpath))
            for item in list(relroot):
                if not item.get('Type','').endswith('/slideLayout'):
                    relroot.remove(item)
            image = ''
            if figure:
                media = f'updated_run_{index}.png'
                ET.SubElement(relroot, '{'+package_ns+'}Relationship', Id='rIdRunImage', Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image', Target='../media/'+media)
                x,y,cx,cy = int(width*.51),int(height*.26),int(width*.45),int(height*.54)
                image = f'<p:pic><p:nvPicPr><p:cNvPr id="5" name="Run figure"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rIdRunImage"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
                output.write(figure, 'ppt/media/'+media)
            xml = f'<p:sld xmlns:p="{ns["p"]}" xmlns:a="{ns["a"]}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{title}{body}{image}{footer}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
            replacements[f'ppt/slides/slide{index}.xml'] = xml.encode('utf-8')
            replacements[relpath] = ET.tostring(relroot, encoding='utf-8')
        for item in original.infolist():
            output.writestr(item, replacements.get(item.filename, original.read(item.filename)))


def generate(out):
    out = Path(out)
    raw = out / 'raw_results'
    report = out / 'report'
    report.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(raw / 'experiment_results.csv')
    meta = json.loads((raw / 'metadata.json').read_text(encoding='utf-8'))
    cfg = meta['config']
    manifest = manifest_for_report(meta)
    (report / 'data_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    agg = aggregate_seed_results(df)
    base = agg[agg.model == 'baseline']
    sensitivity = pd.read_csv(raw / 'sensitivity_runs.csv')
    abl = pd.read_csv(raw / 'ablation_runs.csv')
    opt = pd.read_csv(raw / 'optimization_best.csv')
    paired = pd.read_csv(raw / 'paired_comparisons_ci95.csv')
    convergence = pd.read_csv(raw / 'convergence_runs.csv')
    convergence_summary = []
    for keys, group in convergence.groupby(['distribution', 'scenario', 'strategy', 'n_simulations']):
        item = dict(zip(['distribution', 'scenario', 'strategy', 'n_simulations'], keys))
        for metric in ('expected_cost', 'cvar95'):
            values = group[metric].to_numpy()
            from scipy.stats import t
            half = t.ppf(.975, len(values)-1) * values.std(ddof=1) / np.sqrt(len(values))
            item[metric + '_mean'] = values.mean()
            item[metric + '_ci95'] = half
            item[metric + '_relative_ci95'] = half / values.mean() if values.mean() else np.nan
        item['n_seeds'] = group.seed.nunique()
        convergence_summary.append(item)
    conv = pd.DataFrame(convergence_summary)
    conv.to_csv(raw / 'convergence_summary.csv', index=False)
    figures = out / 'figures'
    plt.rcParams.update({'font.family':['Times New Roman','DejaVu Serif'],
                         'font.size':14,'axes.titlesize':15,'axes.labelsize':14,
                         'xtick.labelsize':12,'ytick.labelsize':12,'legend.fontsize':12,
                         'figure.facecolor':'#FFF4DF','axes.facecolor':'#FFF4DF',
                         'savefig.facecolor':'#FFF4DF','text.color':'black',
                         'axes.labelcolor':'black','xtick.color':'black','ytick.color':'black'})
    fig = plot_gamma_high_cost_risk(agg)
    fig.savefig(figures / 'gamma_high_cost_risk.png', dpi=160)
    plt.close(fig)
    for metric in ('expected_cost', 'cvar95'):
        fig, ax = plt.subplots(figsize=(12, 4.4))
        for scenario, group in base.groupby('scenario'):
            ax.errorbar([STRATEGY_LABELS.get(x,x) for x in group.strategy], group[metric + '_mean'], yerr=group[metric + '_ci95'], marker='o', capsize=4, label=SCENARIO_LABELS.get(scenario,scenario))
        label='Chi phí kỳ vọng' if metric=='expected_cost' else 'CVaR95 tổng chi phí'
        ax.set_title(cfg['loss_model']['baseline'].title()+' · '+label+' và CI95 Student-t')
        ax.set_ylabel('USD đại diện / năm')
        ax.set_xlabel('Chiến lược')
        ax.legend(title='Kịch bản'); fig.tight_layout(); fig.savefig(figures / (metric + '_ci95.png'), dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(12, 4.4))
    high = sensitivity[sensitivity.scenario == 'high']
    parameter_labels={'control_cost':'Chi phí bảo vệ','deductible':'Mức khấu trừ',
                      'effectiveness':'Hiệu quả bảo vệ','frequency':'Tần suất',
                      'limit':'Hạn mức','premium':'Phí bảo hiểm','severity':'Mức thiệt hại'}
    for parameter, group in high.groupby('parameter'):
        means = group.groupby('multiplier').cvar95.mean()
        ax.plot(means.index, means.values, marker='o', label=parameter_labels.get(parameter,parameter))
    ax.set(title=cfg['loss_model']['baseline'].title()+' · Rủi ro cao · Control + Insurance', xlabel='Hệ số nhân tham số', ylabel='CVaR95 (USD đại diện / năm)')
    ax.set_xticks(sorted(high.multiplier.unique()))
    ax.legend(ncol=2); fig.tight_layout(); fig.savefig(figures / 'sensitivity_parameters.png', dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(12, 4.4))
    variant_labels={'full':'Đầy đủ','without_frequency_effect':'Bỏ giảm\ntần suất',
                    'without_severity_effect':'Bỏ giảm\nmức thiệt hại','without_insurance':'Bỏ\nbảo hiểm',
                    'without_premium_discount':'Bỏ giảm\nphí bảo hiểm'}
    abl.groupby(['variant','scenario']).cvar95.mean().unstack().rename(index=variant_labels,columns=SCENARIO_LABELS).plot.bar(ax=ax)
    ax.set(ylabel='CVaR95 (USD đại diện / năm)', title=cfg['loss_model']['baseline'].title()+' · Phân tích loại bỏ thành phần',xlabel='Biến thể mô hình')
    ax.legend(title='Kịch bản')
    ax.tick_params(axis='x', rotation=0); fig.tight_layout(); fig.savefig(figures / 'ablation.png', dpi=160); plt.close(fig)
    stability = base[['scenario','strategy','expected_cost_mean','expected_cost_sd','expected_cost_ci95']].copy()
    stability['relative_ci95'] = stability.expected_cost_ci95 / stability.expected_cost_mean
    stability.to_csv(raw / 'stability.csv', index=False)
    sections = []
    def add(title, paragraphs, table=None, figure=None):
        sections.append(dict(title=title, paragraphs=paragraphs, table=table, figure=figure))
    add('DT144 — Cyber risk transfer và chiến lược bảo hiểm mô phỏng', [
        'BẢN THẢO TỰ ĐỘNG TỪ KẾT QUẢ THỰC NGHIỆM. Người thực hiện cần bổ sung tên nhóm, lớp, giảng viên và rà soát trình bày trước khi nộp.',
        f"Experiment ID: {meta['experiment_id']}. Timestamp UTC: {meta['created_at_utc']}.",
        'Nghiên cứu so sánh control, risk retention và cyber insurance bằng Monte Carlo trên severity proxy UGRansome; policy terms và annual frequency là giả định.',
        'Tài liệu nền: Woods & Wolff (2025), DOI 10.1093/cybsec/tyae028. Phần tính toán là đóng góp mở rộng của đồ án.'])
    add('1. Câu hỏi nghiên cứu và đối tượng đánh giá', [
        'Trong các điều kiện rủi ro khác nhau, một tổ chức nên phân bổ nguồn lực giữa cyber controls, tự giữ rủi ro và bảo hiểm như thế nào để giảm expected cost và residual risk?',
        'Đơn vị đánh giá là một năm hoạt động mô phỏng của một tổ chức đại diện. Kết quả đo bằng USD proxy và tỷ lệ rủi ro giữ lại. Không suy ra tần suất của tổ chức từ số dòng network dataset.',
        'Phạm vi gồm ba scenario low/medium/high, bốn chiến lược, hai lựa chọn severity distribution, sensitivity, ablation và grid optimization trong ngân sách.'])
    add('2. Giả thuyết và tiêu chí đánh giá', [
        'H1: control giảm phần tổn thất ngẫu nhiên nhưng chi phí cố định có thể làm expected total cost tăng ở scenario thấp. H2: insurance giảm tail retained loss, song không luôn tối ưu expected cost. H3: khuyến nghị nhạy với frequency, severity và giả định hiệu quả control.',
        'Các giả thuyết là phát biểu cần đối chiếu kết quả, không phải kết luận mặc định. So sánh mean, VaR95/99, CVaR95/99, residual risk, Student-t CI và thay đổi ranking giữa seeds.',
        'Optimizer chọn theo mean cost + risk_weight × CVaR95 và kiểm tra lại trên ba seed khác. CI phản ánh Monte Carlo variability có điều kiện trên mô hình đã fit; chưa bao gồm uncertainty của dữ liệu và tham số.'])
    add('3. Phiếu đọc và tái lập bài báo', [
        'PAPER: nghiên cứu lịch sử/khái niệm, sử dụng dữ liệu thứ cấp từ nguồn công khai, bao gồm thông tin thị trường insurance. Không có bộ thực nghiệm riêng để tái lập mô hình tính toán này. Framework gồm Coverage, Solvency, Data Collection và Incentives.',
        'REPLICATION: triển khai có chọn lọc các khái niệm của framework và bảng ánh xạ nguồn → module → output. Không có bảng kết quả Monte Carlo của paper để so khớp số.',
        'EXTENSION: mô hình compound Poisson, severity fit, control effects, annual aggregate policy, optimization và nghiên cứu độ nhạy.',
        'Not exactly reproducible from available information: bộ tham số mô phỏng và target numerical results không được cung cấp cho mô hình DT144 này. Xem docs/paper_mapping.md.'])
    add('4. Hạn chế và điểm cần kiểm chứng', [
        '1) Framework lịch sử không xác định một bộ tham số loss model. 2) Nguồn lịch sử có selection/reporting bias. 3) Quan hệ control–premium không được nhận diện nhân quả bằng pipeline này.',
        '4) Proxy payout tail không mô hình đầy đủ vốn, tài sản và khả năng thanh toán insurer. 5) UGRansome là dữ liệu dẫn xuất có synthetic signatures, không phải claims portfolio.',
        '6) Giả định độc lập các incident bỏ qua systemic/supply-chain risk. 7) Frequency, premium và hiệu quả control cần kiểm định bên ngoài. 8) Ba seeds có thể cho CI rộng khi tail nặng; nghiên cứu hội tụ ở mục 22 không thay thế parameter uncertainty.'])
    add('5. Nguồn dữ liệu và provenance', [
        'File Kaggle sẵn có: data/raw/ugransome.csv. Dataset card: https://www.kaggle.com/datasets/nkongolo/ugransome-dataset . Nghiên cứu gốc UGRansome: https://doi.org/10.3390/info12100405 .',
        f"Raw SHA-256: {manifest['raw_sha256']}",
        'Ngày tải và version Kaggle của bản local chưa được xác minh; ngày chuẩn bị dữ liệu không được dùng thay ngày tải. Giấy phép của snapshot cần xác nhận trước khi phân phối dữ liệu dẫn xuất.',
        'Nguồn UGRansome mô tả kết hợp đặc trưng mạng và ransomware; nhãn SS chỉ synthetic signature. Không coi từng record là sự cố độc lập đã kiểm toán.'])
    add('6. Schema và chất lượng dữ liệu', [
        f"Số dòng raw: {manifest['rows_raw']:,}; số cột: {manifest['columns']}; dòng thiếu ô: tổng {manifest['missing_cells']}; duplicate rows: {manifest['duplicate_rows']}; số dòng positive USD sau làm sạch: {manifest['rows_clean_positive_usd']:,}.",
        'Chuẩn hóa alias Protcol → Protocol và SeddAddress → SeedAddress. Giữ nguyên file raw; chỉ chuẩn hóa trong DataFrame. Numeric USD không hữu hạn hoặc không dương được loại khỏi bước fit, có thống kê chất lượng.',
        'Loại duplicate row sau chuẩn hóa. Giá trị USD bằng nhau ở các dòng khác nhau không tự động bị xóa: thiếu incident identifier để xác định chúng có cùng một sự kiện hay không.'],
        [['Prediction', 'Records'], *[[k, v] for k,v in manifest.get('prediction_counts',{}).items()]])
    add('7. EDA: phân phối USD proxy', [
        'Histogram sau log-transform hỗ trợ quan sát độ lệch và tail. Mô hình severity được fit trên toàn bộ positive USD để nghiên cứu mô phỏng; không có tác vụ classification hoặc train/test Accuracy.',
        'Fit trên cùng dữ liệu để so AIC là in-sample model comparison, chưa chứng minh khả năng dự báo ngoài mẫu. Số records lớn không bảo đảm số incident độc lập lớn.'], figure=figures / 'eda/loss_log_histogram.png')
    fits = pd.DataFrame(meta['candidate_fits'])
    model_means = []
    for fit in meta['candidate_fits']:
        if fit['distribution'] == 'lognormal':
            mean = np.exp(fit['mu'] + fit['sigma']**2 / 2)
        elif fit['distribution'] == 'gamma':
            mean = fit['shape'] * fit['scale']
        else:
            mean = fit['shape'] * fit['scale'] / (fit['shape'] - 1) if fit['shape'] > 1 else np.inf
        model_means.append({'distribution': fit['distribution'], 'fitted_theoretical_mean': float(mean),
                            'observed_proxy_mean': manifest['usd_statistics']['mean']})
    diagnostics = pd.DataFrame(model_means)
    diagnostics.to_csv(raw / 'distribution_diagnostics.csv', index=False)
    add('8. Loss distribution và biến thể', [
        'Baseline distribution là lognormal theo config, không tự đổi baseline sau khi xem kết quả. Variant dùng candidate AIC tốt nhất khác baseline, hoặc alternative nếu baseline đã tốt nhất.',
        'AIC thấp hơn biểu thị độ khớp tương đối trong tập candidates trên mẫu fit; không đủ bảo đảm mô tả đúng extreme tail. Pareto có shape <= 1 thì kỳ vọng lý thuyết không hữu hạn, không dùng để đưa khuyến nghị expected-cost hữu hạn.',
        f"Observed USD mean = {manifest['usd_statistics']['mean']:,.2f}; lognormal fitted theoretical mean = {diagnostics.loc[diagnostics.distribution == 'lognormal', 'fitted_theoretical_mean'].iloc[0]:,.2f}. Chênh lệch lớn là cảnh báo model risk; xem distribution_diagnostics.csv và gamma variant trước khi diễn giải recommendation.",
        'Nghiên cứu sự khác biệt giữa model là stress test cho model risk, không phải tuyên bố vượt kết quả của paper.'], table_rows(fits, ['distribution','aic']), figures / 'eda/distribution_fit.png')
    add('9. Frequency và scenario', [
        'Năm mô phỏng có số incident N ~ Poisson(lambda × scenario frequency multiplier). Tổng gross loss bằng tổng severity của N incident. Lambda không được ước lượng từ dataset thiếu exposure denominator.',
        f"Base lambda = {cfg['frequency']['lambda']}. Mỗi cell có {cfg['experiment']['n_simulations']:,} năm mô phỏng; seeds = {cfg['experiment']['seeds']}.",
        'Scenario multipliers là assumption nghiên cứu: low/medium/high thay đổi đồng thời frequency và severity. Sensitivity one-at-a-time tách ảnh hưởng từng tham số.'],
        [['Scenario','Frequency multiplier','Severity multiplier'], *[[k,v['frequency_multiplier'],v['severity_multiplier']] for k,v in cfg['scenarios'].items()]])
    add('10. Cyber control và mô hình bảo hiểm', [
        'Frequency sau control = lambda × (1 − frequency reduction). Severity sau control = sampled loss × (1 − severity reduction). Hai tác động được mô hình độc lập; chưa hiệu chỉnh quan hệ nhân quả từ dữ liệu.',
        'Policy áp dụng trên tổng loss cả năm: payout = coinsurance × min(max(annual loss − deductible, 0), limit). Limit ở đây là giới hạn layer trước coinsurance, không phải per-incident policy hoặc mức payout cap sau coinsurance.',
        'Retained loss = annual gross loss − payout. Total cost = retained loss + control cost + effective premium. Premium discount là assumption cấu hình. Các cách diễn giải policy khác cần implementation và experiment riêng.'])
    strategy_rows = [['Strategy','Control cost','Premium','Deductible','Layer limit']]
    for name, s in cfg['strategies'].items():
        strategy_rows.append([name,s['control_cost'],s['premium'],s['deductible'],s['limit']])
    add('11. Baseline và protocol thực nghiệm', [
        'Bốn strategy: self_retain, control, insurance, control_plus_insurance. Self-retention là mốc không control/insurance, phù hợp so sánh chi phí và tổn thất còn lại.',
        'Mọi strategy và scenario dùng toàn bộ seeds định trước. Poisson thinning ghép cùng incident tiềm năng trong một model/seed/n/envelope; giảm frequency giữ tập con. Không ghép từng năm giữa hai distributions hoặc các kích thước n khác nhau.',
        f"Ma trận chính có {len(df)} cell summaries. Samples gross/payout/retained/total_cost lưu gzip từng cell và được trỏ bởi cột sample_file. Không chọn seed đẹp nhất."], strategy_rows)
    add('12. Định nghĩa metric và khoảng tin cậy', [
        'VaR dùng linear sample quantile để tương thích workflow hiện có. CVaR được định nghĩa là Expected Shortfall của empirical distribution: lấy đúng khối lượng (1 − alpha) ở đuôi trên, cho phép trọng số phân số tại biên.',
        'Ví dụ 99 số 0 và một số 100: CVaR95 = 20. Cách lấy mean mọi loss >= VaR có thể gộp toàn bộ khối zero và cho 1; lỗi này đã có regression test.',
        'Residual risk = mean retained loss / mean gross loss của strategy self-retain cùng model/scenario/seed. CI95 của mean across seeds = t(0.975, n−1) × sample SD / sqrt(n), báo riêng với phân phối chi phí trong một run.'])
    add('13. Expected cost: kết quả theo scenario', [
        'Bảng và hình sinh từ run hiện tại; đơn vị USD proxy/năm. Thanh sai số là CI95 across seeds. Fixed control/premium có thể làm strategy bảo vệ tốn kém hơn ở mức tổn thất thấp.',
        'Không suy luận ý nghĩa thống kê chỉ từ thứ hạng mean. Đặc biệt, phân phối baseline lognormal fit có thể tạo tail xa ngoài quan sát; cần đọc cùng kết quả variant và độ ổn định.'],
        table_rows(base, ['scenario','strategy','expected_cost_mean']), figures / 'expected_cost_ci95.png')
    add('14. Tail risk và residual risk', [
        'CVaR95 đo mức chi phí bình quân trong 5% năm xấu nhất. Cùng expected cost, tail risk hỗ trợ diễn giải lựa chọn bảo hiểm của tổ chức ngại rủi ro.',
        'Residual risk chỉ tính retained cyber loss, loại fixed costs; vì thế strategy giảm residual risk vẫn có thể tăng total cost. Tất cả VaR99/CVaR99 và payout metrics nằm trong experiment_results.csv.'],
        table_rows(base, ['scenario','strategy','residual_risk_mean']), figures / 'cvar95_ci95.png')
    add('15. Độ ổn định và phân tích lỗi', [
        'Độ rộng CI được dùng để phát hiện cell có Monte Carlo variability lớn. Không xóa runs bất lợi hoặc dùng giá trị mean nhỏ để kết luận chắc chắn.',
        f"Cell có relative CI95 lớn nhất: {stability.sort_values('relative_ci95').iloc[-1]['scenario']} / {stability.sort_values('relative_ci95').iloc[-1]['strategy']}; relative half-width = {stability.relative_ci95.max():.2%}.",
        'Nguồn không ổn định: lognormal tail rộng; severity model không đại diện claims; annual-aggregate coverage khác per-occurrence; giả định Poisson độc lập. CI qua seed chưa đo sampling uncertainty của dữ liệu nguồn.'],
        table_rows(stability.nlargest(6, 'relative_ci95'), ['scenario','strategy','relative_ci95']))
    add('16. Sensitivity analysis', [
        'Bảy tham số được thay đổi riêng rẽ: frequency, severity, effectiveness, control cost, premium, deductible và limit. Mỗi mức multiplier chạy đủ seeds ở ba scenario.',
        'Hình minh họa high scenario. So sánh độ dốc và thay đổi CVaR, không mặc định mọi tăng coverage đều có lợi về total cost. Những tổ hợp nonlinear chưa được khảo sát đầy đủ bằng one-at-a-time.',
        f'Số seed-level sensitivity rows: {len(sensitivity)}. Nguồn: raw_results/sensitivity_runs.csv.'], figure=figures / 'sensitivity_parameters.png')
    add('17. Ablation và đóng góp từng thành phần', [
        'Full model được so với bỏ riêng frequency effect, severity effect, insurance và premium discount. Khi bỏ insurance, premium cũng bằng 0; khi bỏ control effect đơn lẻ, control cost giữ nguyên để đo đóng góp giả định hiệu quả.',
        'Đây là can thiệp trong mô hình, không phải bằng chứng nhân quả thực địa. Mọi biến thể, scenario và seed được giữ trong ablation_runs.csv; baseline distributions riêng ở ma trận chính kiểm tra distribution model risk.'], figure=figures / 'ablation.png')
    add('18. Optimization và đánh giá độc lập', [
        f"Grid objective = E[C] + {cfg['optimization']['risk_weight']} × CVaR95(C), subject to control cost + effective premium <= {cfg['optimization']['budget']:,.0f} USD proxy.",
        'Control intensity nhân vào cost, frequency/severity reductions và discount. Coverage multiplier nhân premium và layer limit. Đây là quan hệ giá giả định tuyến tính, không phải quote của insurer.',
        f"Chọn theo mean objective trên seeds {cfg['experiment']['seeds']}; kiểm tra lại trên {cfg['optimization']['evaluation_seeds']}. Chỉ báo optimum trong grid đã duyệt, không phải nghiệm toàn cục liên tục."],
        table_rows(opt, ['scenario','control_intensity','coverage_multiplier','fixed_cost','evaluation_expected_cost']))
    add('19. Chi phí tính toán, tái lập và an toàn', [
        f"Main experiment elapsed = {meta['elapsed_seconds']:.3f} giây, gồm fit và lưu samples. Môi trường: Python {meta['runtime']['python_version']}, {meta['runtime']['platform']}, {meta['runtime']['processor']}.",
        'pipeline_log.json lưu lệnh, exit codes, output và tổng runtime. environment.lock.txt chụp pip freeze của lần chạy. Nhiều sample files nén tốn storage, nên giữ theo run ID thay vì ghi đè.',
        'Trust boundary là public CSV và configuration; kiểm tra finite/range/schema, không execute nội dung CSV. Không quét hệ thống thật. Không đưa thông tin định danh/secret mới vào artifacts. License snapshot còn cần xác nhận trước redistribution.',
        'Tái lập: cài requirements-lock.txt, đặt raw snapshot đúng checksum, chạy run_windows.bat hoặc python scripts/run_pipeline.py. Dashboard đọc results/latest.json sau khi pipeline thành công.'])
    add('20. Kết luận có điều kiện và công việc nộp bài', [
        'Kết quả hỗ trợ nghiên cứu trade-off giữa fixed costs và retained/tail loss trong mô hình đã khai báo. Khuyến nghị phụ thuộc scenario, risk weight, severity fit và policy terms. Không dùng kết quả để khẳng định superiority so với paper lịch sử hoặc tư vấn giá bảo hiểm thực tế.',
        'Đóng góp riêng: quantitative operationalization của framework, validation/provenance, metric regression tests, repeated sensitivity/ablation, ngân sách grid optimization và evaluation seeds tách biệt.',
        'Cần nhóm rà soát nguồn/giấy phép snapshot, phần tác giả, định dạng 20–30 trang theo Word và yêu cầu giảng viên; cập nhật slide/video theo run ID. Không giữ số liệu slide cũ nếu chưa đối chiếu artifact mới.',
        'Nguồn: docs/assignment_alignment.md; DOI 10.1093/cybsec/tyae028; DOI 10.3390/info12100405; Kaggle nkongolo/ugransome-dataset. Chi tiết metric/config và raw samples nằm trong cùng run directory.'])
    high_paired = paired[(paired.distribution == 'gamma') & (paired.scenario == 'high') &
                         (paired.metric == 'expected_cost')]
    add('21. So sánh ghép cặp và đối chiếu giả thuyết', [
        'Ghép từng strategy với self-retain theo cùng model, scenario và seed. Báo cáo strategy − self-retain: giá trị âm là giảm chi phí. CI Student-t tính trên chênh lệch từng seed, không cộng hai sai số độc lập.',
        'H1 được kiểm tra qua gross loss và total cost riêng: Poisson thinning cùng dòng ngẫu nhiên bảo đảm control không tăng gross loss khi effect không âm, nhưng không bảo đảm total cost giảm vì có fixed cost. H2 được kiểm tra bằng CVaR và expected cost ở từng cell; không khái quát cho mọi policy. H3 được đối chiếu bằng sensitivity và thay đổi ranking giữa distributions.',
        'Bảng: Gamma/high, expected cost (USD proxy). Các CI là từng phép so sánh riêng, chưa hiệu chỉnh multiple comparisons; ba seed ít và không đại diện ba tổ chức quan sát độc lập. Không dùng kết quả này để khẳng định hiệu quả thực địa.'],
        table_rows(high_paired, ['strategy', 'n_pairs', 'mean_difference', 'ci95_lower', 'ci95_upper']))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    conv_high = conv[(conv.scenario == 'high') & (conv.strategy == 'control_plus_insurance')]
    for ax, distribution in zip(axes, sorted(conv_high.distribution.unique())):
        group = conv_high[conv_high.distribution == distribution].sort_values('n_simulations')
        ax.errorbar(group.n_simulations, group.cvar95_mean, yerr=group.cvar95_ci95, marker='o', capsize=4)
        ax.set(title=distribution.title()+' · Control + Insurance', xlabel='Số năm mô phỏng / lần chạy', ylabel='CVaR95 (USD đại diện / năm)')
        ax.set_xscale('log')
    fig.tight_layout(); fig.savefig(figures / 'convergence.png', dpi=160); plt.close(fig)
    add('22. Hội tụ và độ ổn định theo kích thước mô phỏng', [
        f"Thiết kế khai báo trong config: sizes={cfg['convergence']['sample_sizes']}, seeds={cfg['experiment']['seeds']}; chạy cả hai distributions, ba scenario và bốn strategy. Tổng {len(convergence)} seed-level rows, không bỏ mức có kết quả xấu.",
        'Hình: high/combined, mean CVaR95 ± CI95 qua seed tại từng kích thước. Việc tăng n không bảo đảm CI giảm đơn điệu ở tail nặng. Các kích thước dùng lại seed nhưng không có prefix-coupling; không gộp chúng thành các runs độc lập hay suy từ một CI hẹp rằng đã hội tụ.',
        'convergence_runs.csv giữ từng seed và runtime, convergence_summary.csv giữ mean/CI. Chẩn đoán này chỉ phản ánh nhiễu Monte Carlo có điều kiện, chưa khảo sát uncertainty của fit, event dependence hay lựa chọn dataset.'], figure=figures / 'convergence.png')
    comparisons = []
    for distribution, group in conv_high.groupby('distribution'):
        group = group.sort_values('n_simulations')
        first, last = group.iloc[0], group.iloc[-1]
        comparisons.append([distribution, int(first.n_simulations), round(first.cvar95_mean, 2),
                            int(last.n_simulations), round(last.cvar95_mean, 2),
                            f'{last.cvar95_relative_ci95:.2%}'])
    add('23. Kiểm soát sai số và giới hạn triển khai', [
        'Sửa protocol so sánh: phiên bản cũ dùng cùng seed nhưng đổi lambda làm lệch số lượng/thứ tự severity draws. Phiên bản mới dùng một Poisson envelope cố định và uniform thinning, bảo toàn phân phối biên và tạo tập incident lồng nhau khi frequency giảm. Các run cũ giữ nguyên để kiểm toán, không so số giữa hai protocol như cùng một experiment.',
        f"Protocol: {meta.get('random_protocol')}. Cùng stream chỉ được hiểu trong một model/n/seed/envelope; không coi các phân phối khác nhau hoặc sample sizes khác nhau là cặp loss từng năm.",
        f"Study runtime cộng dồn: sensitivity {sensitivity.elapsed_seconds.sum():.2f}s; ablation {abl.elapsed_seconds.sum():.2f}s; hội tụ {convergence.elapsed_seconds.sum():.2f}s. Các phép đo không phải SLA và không chứng minh chi phí triển khai thực tế.",
        'Bảng high/combined so CVaR ở kích thước nhỏ nhất/lớn nhất. Cần claims/exposure và định giá thực tế trước triển khai. Giấy phép/version/ngày tải local snapshot, thông tin nhóm và pagination Word vẫn phải được con người xác minh.'],
        [['Distribution', 'n nhỏ', 'CVaR95 nhỏ', 'n lớn', 'CVaR95 lớn', 'CI tương đối ở n lớn'], *comparisons])
    from src.dashboard_data import FRAMEWORK_MAPPING
    add('24. Từ bốn thách thức đến code, hình và terminal', [
        'Bốn thách thức của paper là khung phân tích; tự giữ/control/insurance/kết hợp là bốn chiến lược thực nghiệm. Không coi hai danh sách này là tương đương.',
        *[f"{item['challenge']}: {item['functions']}. Chỉ số: {item['metrics']}. Hình: {item['figure']}." for item in FRAMEWORK_MAPPING],
        'Bảng đầy đủ: raw_results/paper_framework_mapping.csv và paper_framework_summary.json. Demo chính: run_demo.bat in A–E từ saved artifacts và manifest gắn run, không upload dữ liệu. Phần mở rộng ghi rõ baseline để tránh hiểu nhầm bộ lọc Gamma áp dụng cho study Lognormal. Dashboard cũ là tùy chọn, không cần cho buổi bảo vệ.',
        'VaR/CVaR total cost đánh giá tổ chức; payout VaR/CVaR chỉ đại diện áp lực chi trả insurer, thiếu capital/reserves nên không xác nhận solvency đầy đủ. Hướng dẫn demo riêng mô tả thứ tự thao tác và cách giải thích từng hình.'],
        figure=figures / 'framework_coverage.png')
    lines = []
    for section in sections:
        lines += ['# ' + section['title'], '', *[p + '\n' for p in section['paragraphs']]]
        if section['table']:
            rows = section['table']
            lines += ['| ' + ' | '.join(map(str, rows[0])) + ' |', '| ' + ' | '.join(['---']*len(rows[0])) + ' |']
            lines += ['| ' + ' | '.join(map(str, r)) + ' |' for r in rows[1:]]
        if section['figure']:
            lines += ['', f"![{section['title']}]({Path('..') / 'figures' / section['figure'].relative_to(figures)})"]
        lines.append('')
    (report / 'report.md').write_text('\n'.join(lines), encoding='utf-8')
    write_docx(sections, report / 'report.docx')
    from scripts.generate_demo_guide import generate_demo_guide
    from scripts.demo_terminal import demo_command
    generate_demo_guide(out)
    demo = demo_command(out)
    # The pipeline copies the cream defense deck here after presentation generation.
    (report / 'demo_script.md').write_text(
        '# Kịch bản demo ngắn 3–5 phút\n\n1. Giới thiệu mục tiêu và khung phân tích của bài báo.\n'
        '2. Mở bản kê dữ liệu: nguồn Kaggle, mã kiểm tra, USD đại diện và dấu hiệu tổng hợp.\n'
        '3. Chạy run_windows.bat trước buổi bảo vệ; khi demo chỉ mở nhật ký kiểm thử và thời gian đã lưu.\n'
        f'4. Chạy {demo} --section C; so sánh chi phí kỳ vọng và CVaR95. Giữ tên chiến lược tiếng Anh như trên slide; không cần trang web.\n'
        f'   Đổi ví dụ: {demo} --scenario low --distribution gamma --section C; rồi thêm --scenario high --distribution lognormal.\n'
        '5. Mở kết quả tối ưu: ngân sách, hàm mục tiêu và các giá trị khởi tạo đánh giá khác nhóm lựa chọn.\n'
        '6. Nêu phân tích độ nhạy, loại bỏ thành phần và giới hạn dữ liệu/bất định Monte Carlo.\n'
        '7. Kết thúc bằng mã lần chạy và báo cáo. Kịch bản đầy đủ, thuật ngữ và dự phòng ở Huong_dan_demo.docx.\n', encoding='utf-8')
    print(f'Generated {len(sections)} report sections with explicit page breaks: {report}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    generate(parser.parse_args().out)
