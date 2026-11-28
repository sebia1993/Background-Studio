"""Contracts for the build handoff, independent of Windows and third-party installers."""
import hashlib
import importlib.util
import json
from pathlib import Path
import zipfile
import pytest

ROOT = Path(__file__).resolve().parents[1]

def module():
    spec = importlib.util.spec_from_file_location('release_materials', ROOT/'tools/release_materials.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_distribution_inventory_copies_license_files(tmp_path):
    site = tmp_path/'site'; dist = site/'demo-1.0.dist-info'; dist.mkdir(parents=True)
    (dist/'METADATA').write_text('Metadata-Version: 2.4\nName: demo\nVersion: 1.0\nLicense-Expression: MIT\nLicense-File: LICENSE\n',encoding='utf-8')
    (dist/'licenses').mkdir(); (dist/'licenses/LICENSE').write_text('demo copyright and permission notice',encoding='utf-8')
    (dist/'RECORD').write_text('demo-1.0.dist-info/licenses/LICENSE,,\n',encoding='utf-8')
    m=module(); inventory=m.collect_distributions(tmp_path/'licenses',[str(site)])
    assert len(inventory)==1 and inventory[0]['name']=='demo' and inventory[0]['version']=='1.0'
    assert inventory[0]['license_expression']=='MIT'
    copied=tmp_path/'licenses'/inventory[0]['license_files'][0]['path']
    assert copied.read_text(encoding='utf-8')=='demo copyright and permission notice'
    assert inventory[0]['license_files'][0]['sha256']==hashlib.sha256(copied.read_bytes()).hexdigest()


def test_distribution_inventory_reports_missing_license(tmp_path):
    site=tmp_path/'site'; dist=site/'demo-1.0.dist-info'; dist.mkdir(parents=True)
    (dist/'METADATA').write_text('Metadata-Version: 2.1\nName: demo\nVersion: 1.0\n',encoding='utf-8')
    m=module(); inventory=m.collect_distributions(tmp_path/'licenses',[str(site)])
    assert inventory[0]['license_files']==[] and inventory[0]['review_required'] is True


def test_frozen_inventory_records_real_bytes_and_paths(tmp_path):
    m=module(); d=tmp_path/'app'; (d/'_internal').mkdir(parents=True)
    (d/'BackgroundStudio.exe').write_bytes(b'exe'); (d/'_internal'/'Qt6Core.dll').write_bytes(b'qt')
    records=m.inventory_tree(d)
    assert records==[{'path':'BackgroundStudio.exe','bytes':3,'sha256':hashlib.sha256(b'exe').hexdigest()}, {'path':'_internal/Qt6Core.dll','bytes':2,'sha256':hashlib.sha256(b'qt').hexdigest()}]


def test_candidate_package_keeps_exe_and_evidence_without_declaring_release(tmp_path):
    m=module(); candidate=tmp_path/'candidate'; (candidate/'onefile').mkdir(parents=True); (candidate/'release-materials').mkdir(); (candidate/'diagnostics').mkdir()
    exe=candidate/'onefile'/'BackgroundStudio.exe'; exe.write_bytes(b'candidate')
    (candidate/'candidate-build.json').write_text(json.dumps({'status':'candidate only','artifacts':[{'mode':'onefile','sha256':hashlib.sha256(b'candidate').hexdigest()}]}),encoding='utf-8')
    (candidate/'test-results.xml').write_text('<testsuites/>',encoding='utf-8')
    (candidate/'release-materials'/'license-review.json').write_text('{}',encoding='utf-8')
    (candidate/'diagnostics'/'evidence.json').write_text('{}',encoding='utf-8')
    package=m.package_candidate(candidate,ROOT)
    with zipfile.ZipFile(package) as z:
        assert z.read('BackgroundStudio.exe')==b'candidate'
        assert 'MANUAL-QA.md' in z.namelist() and 'SHA256SUMS.txt' in z.namelist()
        assert 'release-materials/license-review.json' in z.namelist() and 'diagnostics/evidence.json' in z.namelist()
        assert 'candidate-build.json' in z.namelist()
    exe.write_bytes(b'tampered')
    with pytest.raises(RuntimeError,match='SHA-256'):m.package_candidate(candidate,ROOT)


def test_missing_evidence_never_leaves_candidate_zip(tmp_path):
    m=module(); candidate=tmp_path/'candidate'; (candidate/'onefile').mkdir(parents=True)
    (candidate/'onefile'/'BackgroundStudio.exe').write_bytes(b'candidate')
    (candidate/'candidate-build.json').write_text(json.dumps({'status':'candidate only','artifacts':[{'mode':'onefile','sha256':hashlib.sha256(b'candidate').hexdigest()}]}),encoding='utf-8')
    with pytest.raises((RuntimeError,OSError)):
        m.package_candidate(candidate,ROOT)
    assert not (candidate/'BackgroundStudio-QA-candidate.zip').exists()
