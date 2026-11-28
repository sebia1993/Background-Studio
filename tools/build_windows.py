"""Build Windows x64 candidates, not a release. Must run on native Windows."""
from pathlib import Path
import argparse
import hashlib
import importlib
import json
import os
import platform
import subprocess
import sys
import struct
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]


def require_build_platform(system,machine,version):
    if system!='Windows': raise RuntimeError('Native Windows is required; Linux cannot build this EXE.')
    if machine.upper() not in ('AMD64','X86_64'): raise RuntimeError('Windows x64 is required.')
    if tuple(version[:2])!=(3,12): raise RuntimeError('Use the approved Python 3.12 x64 environment.')


def build_command(root,output,mode):
    if mode not in ('onedir','onefile'): raise ValueError('Invalid package mode')
    root=Path(root); output=Path(output)
    return [sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--'+mode,
            '--name','BackgroundStudio','--paths',str(root/'src'),
            '--add-data',f'{root/"src/background_studio/resources"}:background_studio/resources',
            '--distpath',str(output/mode),'--workpath',str(output/'work'/mode),
            '--specpath',str(output/'spec'/mode),str(root/'src/background_studio/__main__.py')]


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda:f.read(1024*1024),b''):h.update(data)
    return h.hexdigest()



REQUIRED_GUI_TESTS = frozenset({
    'test_selection', 'test_layer_controls', 'test_resolution_and_validation',
    'test_latest_preview', 'test_unsaved_close', 'test_close_during_render',
    'test_batch_dialog_request', 'test_final_job_produces_real_output',
})


def verify_test_report(path):
    """Fail closed: pytest exit 0 alone does not prove the GUI tests ran."""
    try:
        root = ET.parse(path).getroot()
        suites = [root] if root.tag == 'testsuite' else root.findall('testsuite')
        cases = root.findall('.//testcase')
        if not suites or not cases or sum(int(s.attrib['tests']) for s in suites) != len(cases):
            raise ValueError('no tests or inconsistent count')
        if any(int(s.attrib[k]) > 0 for s in suites for k in ('errors','failures')) or any(c.find('failure') is not None or c.find('error') is not None for c in cases):
            raise RuntimeError('Desktop release gate: tests failed.')
        if any(int(s.attrib['skipped']) > 0 for s in suites) or any(c.find('skipped') is not None for c in cases):
            raise RuntimeError('Desktop release gate: tests skipped.')
    except (OSError, ET.ParseError, KeyError, ValueError) as exc:
        raise RuntimeError(f'Invalid or missing test report: {exc}') from exc
    gui = {c.get('name') for c in cases if c.get('classname','').split('.')[-1] == 'test_gui'}
    missing = REQUIRED_GUI_TESTS - gui
    if missing:
        raise RuntimeError('Desktop release gate: missing GUI tests: ' + ', '.join(sorted(missing)))
    return {'total_passed':len(cases),'gui_passed':len(gui),'report_sha256':sha256(path)}


def prepare_output(path):
    """Use a fresh candidate directory; never overwrite old release evidence."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    if any(path.iterdir()):
        raise RuntimeError('Candidate output directory must be empty; choose a new --output path.')


def verify_executable(path):
    """Check basic native executable headers, not a substitute for a smoke test."""
    try:
        with Path(path).open('rb') as f:
            dos = f.read(64)
            if len(dos)!=64 or dos[:2]!=b'MZ': raise ValueError('missing DOS header')
            offset, = struct.unpack_from('<I',dos,60)
            if offset < 64: raise ValueError('invalid PE offset')
            f.seek(offset); header=f.read(26)
            if len(header)!=26 or header[:4]!=b'PE\0\0': raise ValueError('missing PE signature')
            machine,sections,_,_,_,optional_size,flags,magic = struct.unpack_from('<HHIIIHHH',header,4)
            if machine!=0x8664 or magic!=0x20b: raise RuntimeError('Expected an x64 PE32+ executable.')
            if flags & 0x2000: raise RuntimeError('Candidate is a DLL, not an EXE.')
            if not flags & 2 or sections==0 or optional_size<2: raise ValueError('invalid executable header')
    except (OSError, ValueError, struct.error) as exc:
        raise RuntimeError(f'Invalid PE executable: {exc}') from exc



def verify_self_check(path):
    """Require diagnostic evidence from the frozen binary, not Python source."""
    expected={'navy_cyan','white_diagonal','glowing_lines','blue_halftone','pastel_mesh','black_gold','digital_grid','beige_paper'}
    try:
        data=json.loads(Path(path).read_text(encoding='utf-8'))
        if (data['status']!='passed' or data['frozen'] is not True
            or not isinstance(data['designs'],dict) or set(data['designs'])!=expected
            or not all(isinstance(d,str) and len(d)==64 and all(c in '0123456789abcdef' for c in d) for d in data['designs'].values())
            or data['formats']!=['png','jpg','webp']
            or data['batch']!={'success':12,'failed':0,'cancelled':0}
            or data['cancelled_batch']!={'success':0,'failed':0,'cancelled':12}):
            raise ValueError('missing successful frozen workflow evidence')
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise RuntimeError(f'Self-check evidence rejected: {exc}') from exc
    return {'report_sha256':sha256(path),'status':'passed','designs':8,'batch_images':12}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--output',type=Path,default=ROOT/'dist/windows-candidate'); args=parser.parse_args(argv)
    try: require_build_platform(platform.system(),platform.machine(),sys.version_info)
    except RuntimeError as exc: print(exc,file=sys.stderr);return 2
    if sys.maxsize<=2**32:print('64-bit Python required',file=sys.stderr);return 2
    for name in ('PIL','numpy','PySide6','pytest','pytestqt','PyInstaller'):importlib.import_module(name)
    output=args.output.resolve(); prepare_output(output)
    env=os.environ.copy(); env['QT_QPA_PLATFORM']='offscreen'; env['PYTHONUNBUFFERED']='1'
    report=output/'test-results.xml'
    # An inherited PYTEST_ADDOPTS could deselect tests or turn failures into xfails.
    env.pop('PYTEST_ADDOPTS',None)
    subprocess.run([sys.executable,'-m','pytest','-x','-vv','-rs','--tb=short','-o','faulthandler_timeout=60','--junitxml',str(report)],cwd=ROOT,env=env,check=True,timeout=600)
    verification=verify_test_report(report)
    records=[]
    for mode in ('onedir','onefile'):
        (output/'spec'/mode).mkdir(parents=True,exist_ok=True)
        subprocess.run(build_command(ROOT,output,mode),cwd=ROOT,check=True)
        exe=output/mode/('BackgroundStudio/BackgroundStudio.exe' if mode=='onedir' else 'BackgroundStudio.exe')
        verify_executable(exe)
        subprocess.run([str(exe),'--smoke-test'],cwd=ROOT,env=env,check=True,timeout=120)
        diagnostic=output/'diagnostics'/mode
        subprocess.run([str(exe),'--self-check',str(diagnostic)],cwd=ROOT,env=env,check=True,timeout=180)
        evidence=verify_self_check(diagnostic/'self-check.json')
        records.append({'mode':mode,'path':str(exe.relative_to(output)),'bytes':exe.stat().st_size,'sha256':sha256(exe),'smoke_test':'passed','self_check':evidence})
    from release_materials import collect_release_materials, package_candidate
    collect_release_materials(output/'release-materials',output/'onedir'/'BackgroundStudio')
    (output/'candidate-build.json').write_text(json.dumps({'platform':platform.platform(),'python':sys.version,'status':'candidate only; user manual Windows 11 verification and license review pending','tests':verification,'artifacts':records,'license_review':'release-materials/license-review.json'},indent=2),encoding='utf-8')
    package=package_candidate(output,ROOT)
    print(f'Candidate build and automated smoke tests passed: {package}')
    print('Manual Windows 11 QA and licensing review are separate gates. Not a final release.')
    return 0

if __name__=='__main__':raise SystemExit(main())
