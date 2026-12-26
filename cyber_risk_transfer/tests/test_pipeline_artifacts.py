from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree
import numpy as np
import pandas as pd
import pytest
import yaml
from src.experiment import run_experiment


def test_saved_annual_samples_match_cost_and_retention_identities(tmp_path):
    cfg = yaml.safe_load(Path('config/scenarios.yaml').read_text(encoding='utf-8'))
    cfg['experiment']['n_simulations'] = 100
    cfg['scenarios'] = {'medium': cfg['scenarios']['medium']}
    path = tmp_path / 'config.yaml'
    path.write_text(yaml.safe_dump(cfg), encoding='utf-8')
    runs, _ = run_experiment(path, sample_dir=tmp_path / 'samples')
    for _, row in runs.iterrows():
        sample = pd.read_csv(tmp_path / row.sample_file)
        np.testing.assert_allclose(sample.gross_loss, sample.payout + sample.retained_loss)
        np.testing.assert_allclose(sample.total_cost, sample.retained_loss + row.control_cost + row.effective_premium)
        assert sample.total_cost.mean() == pytest.approx(row.expected_cost)


def test_docx_report_has_valid_xml_and_explicit_sections(tmp_path):
    from scripts.generate_report import write_docx
    target = tmp_path / 'report.docx'
    sections = [dict(title='Đề tài & giới hạn', paragraphs=['USD < loss'], table=[['metric','value'], ['CVaR',20]])] * 2
    write_docx(sections, target)
    with ZipFile(target) as archive:
        for name in archive.namelist():
            if name.endswith(('.xml', '.rels')):
                ElementTree.fromstring(archive.read(name))
        root = ElementTree.fromstring(archive.read('word/document.xml'))
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        assert len(root.findall('.//w:br', ns)) == 1


def test_nonfinite_policy_terms_are_rejected():
    from src.insurance import PolicyTerms
    with pytest.raises(ValueError):
        PolicyTerms(float('nan'), 0, 0)


@pytest.mark.parametrize('pixels,expected_extent',[
    ((200,50),(5669280,1417320)),
    ((100,200),(1700784,3401568)),
])
def test_docx_keeps_figure_aspect_within_report_box(tmp_path,pixels,expected_extent):
    from PIL import Image
    from scripts.generate_report import write_docx
    source=tmp_path/'figure.png'
    Image.new('RGB',pixels,'white').save(source)
    target=tmp_path/'report.docx'
    write_docx([dict(title='Kết quả',figure=source)],target)
    with ZipFile(target) as package:
        document=ElementTree.fromstring(package.read('word/document.xml'))
        assert package.read('word/media/image1.png')==source.read_bytes()
    ns={'wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
        'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
    for query in ('.//wp:extent','.//a:xfrm/a:ext'):
        extent=document.find(query,ns)
        assert (int(extent.get('cx')),int(extent.get('cy')))==expected_extent
