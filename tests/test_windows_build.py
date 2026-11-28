"""Packaging orchestration contracts; these tests do not run a Windows build."""
import importlib.util
from pathlib import Path
import sys
import pytest

root=Path(__file__).resolve().parents[1]

def module():
    spec=importlib.util.spec_from_file_location('build_windows',root/'tools/build_windows.py')
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


def test_platform_guard():
    m=module()
    with pytest.raises(RuntimeError,match='Windows'): m.require_build_platform('Linux','AMD64',(3,12))
    with pytest.raises(RuntimeError,match='x64'): m.require_build_platform('Windows','ARM64',(3,12))
    with pytest.raises(RuntimeError,match='3.12'): m.require_build_platform('Windows','AMD64',(3,13))
    m.require_build_platform('Windows','AMD64',(3,12))


def test_build_commands_have_separate_outputs_and_include_resources(tmp_path):
    m=module()
    a=m.build_command(root,tmp_path,'onedir'); b=m.build_command(root,tmp_path,'onefile')
    assert '--onedir' in a and '--onefile' in b and '--windowed' in a and '--windowed' in b
    assert a[a.index('--distpath')+1]!=b[b.index('--distpath')+1]
    assert a[a.index('--name')+1]==b[b.index('--name')+1]=='BackgroundStudio'
    assert a[-1]==b[-1]==str(root/'src/background_studio/__main__.py')
    assert 'background_studio/resources' in a[a.index('--add-data')+1]
    with pytest.raises(ValueError):m.build_command(root,tmp_path,'invalid')


def test_sha256_uses_real_binary(tmp_path):
    m=module(); p=tmp_path/'candidate.exe'; p.write_bytes(b'abc')
    assert m.sha256(p)=='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'


def _report(tmp_path, *, names=None, skip=None, failure=None):
    from xml.etree import ElementTree as ET
    names = names if names is not None else [
        'test_selection','test_layer_controls','test_resolution_and_validation',
        'test_latest_preview','test_unsaved_close','test_close_during_render',
        'test_batch_dialog_request','test_final_job_produces_real_output',
    ]
    root = ET.Element('testsuites')
    suite = ET.SubElement(root, 'testsuite', tests=str(len(names)), failures=str(int(failure is not None)), errors='0', skipped=str(int(skip is not None)))
    for name in names:
        case = ET.SubElement(suite, 'testcase', classname='tests.test_gui', name=name)
        if name == skip: ET.SubElement(case, 'skipped')
        if name == failure: ET.SubElement(case, 'failure')
    path=tmp_path/'report.xml'; ET.ElementTree(root).write(path, encoding='utf-8')
    return path


def test_desktop_release_gate_rejects_skipped_and_missing_tests(tmp_path):
    m=module()
    assert m.verify_test_report(_report(tmp_path))['gui_passed']==8
    with pytest.raises(RuntimeError, match='skipped'):
        m.verify_test_report(_report(tmp_path,skip='test_selection'))
    with pytest.raises(RuntimeError, match='missing'):
        m.verify_test_report(_report(tmp_path,names=['test_selection']))
    with pytest.raises(RuntimeError, match='failed'):
        m.verify_test_report(_report(tmp_path,failure='test_selection'))


def test_desktop_release_gate_rejects_absent_or_corrupt_report(tmp_path):
    m=module()
    with pytest.raises(RuntimeError, match='report'):
        m.verify_test_report(tmp_path/'absent.xml')
    p=tmp_path/'bad.xml'; p.write_text('<bad')
    with pytest.raises(RuntimeError, match='report'):
        m.verify_test_report(p)
    p.write_text('<testsuites/>')
    with pytest.raises(RuntimeError, match='report'):
        m.verify_test_report(p)


def test_candidate_output_must_not_reuse_previous_artifacts(tmp_path):
    m=module(); p=tmp_path/'new'
    m.prepare_output(p); assert p.is_dir()
    (p/'candidate-build.json').write_text('old')
    with pytest.raises(RuntimeError, match='empty'):
        m.prepare_output(p)
    assert (p/'candidate-build.json').read_text()=='old'


def test_candidate_must_be_x64_pe_executable(tmp_path):
    import struct
    m=module(); p=tmp_path/'candidate.exe'
    p.write_bytes(b'fake binary')
    with pytest.raises(RuntimeError, match='PE'):
        m.verify_executable(p)
    def write_pe(machine,magic,flags=2):
        data=bytearray(512); data[:2]=b'MZ'; struct.pack_into('<I',data,60,128)
        struct.pack_into('<4sHHIIIHH',data,128,b'PE\0\0',machine,1,0,0,0,240,flags)
        struct.pack_into('<H',data,152,magic); p.write_bytes(data)
    write_pe(0x14c,0x10b)
    with pytest.raises(RuntimeError, match='x64'):
        m.verify_executable(p)
    write_pe(0x8664,0x20b,0x2002)
    with pytest.raises(RuntimeError, match='DLL'):
        m.verify_executable(p)
    write_pe(0x8664,0x20b)
    m.verify_executable(p)


def test_frozen_self_check_gate_rejects_source_and_incomplete_report(tmp_path):
    import json
    m=module(); report=tmp_path/'self-check.json'
    evidence={'status':'passed','frozen':True,'designs':{name:'a'*64 for name in ['navy_cyan','white_diagonal','glowing_lines','blue_halftone','pastel_mesh','black_gold','digital_grid','beige_paper']}, 'formats':['png','jpg','webp'],'batch':{'success':12,'failed':0,'cancelled':0},'cancelled_batch':{'success':0,'failed':0,'cancelled':12}}
    report.write_text(json.dumps(evidence),encoding='utf-8')
    assert m.verify_self_check(report)['report_sha256']==m.sha256(report)
    for bad in (dict(evidence,frozen=False),dict(evidence,designs=['navy_cyan']),dict(evidence,batch={'success':11,'failed':1,'cancelled':0}),dict(evidence,status='failed'),dict(evidence,designs=dict(evidence['designs'],navy_cyan='not-a-hash')),dict(evidence,designs=list(evidence['designs']))):
        report.write_text(json.dumps(bad),encoding='utf-8')
        with pytest.raises(RuntimeError,match='Self-check'):m.verify_self_check(report)
