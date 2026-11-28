"""Collect candidate evidence and license files; this does not certify legal compliance."""
from importlib import metadata
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import shutil
import sys
import tempfile
import os
import zipfile


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inventory_tree(root):
    root = Path(root)
    return [{'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size, 'sha256': digest(p)}
            for p in sorted(root.rglob('*'), key=lambda p: p.relative_to(root).as_posix()) if p.is_file()]


def collect_distributions(output, search_paths=None):
    """Gather declared license/notice files from the actual installed environment.

    This includes build/test dependencies, which may not be in the frozen app.
    Missing files remain explicit review findings; package metadata isn't a license audit.
    """
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    kwargs = {} if search_paths is None else {'path': search_paths}
    records = []
    for dist in sorted(metadata.distributions(**kwargs), key=lambda d: (d.metadata.get('Name') or '').lower()):
        name, version = dist.metadata.get('Name'), dist.version
        if not name or not version:
            continue
        key = re.sub(r'[^A-Za-z0-9_.-]', '_', f'{name}-{version}')
        files = []
        for item in dist.files or ():
            rel = PurePosixPath(str(item).replace('\\', '/'))
            # Only distribution-local notices, not arbitrary RECORD paths.
            if rel.is_absolute() or '..' in rel.parts or ':' in rel.as_posix():
                continue
            if not any(part.lower().endswith('.dist-info') for part in rel.parts):
                continue
            if not any(part.lower() == 'licenses' for part in rel.parts) and not re.match(r'^(licen[cs]e|copying|notice|copyright|authors)([._-]|$)', rel.name, re.I):
                continue
            source = Path(dist.locate_file(item))
            if not source.is_file():
                continue
            target = output/key/Path(*rel.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            files.append({'path': target.relative_to(output).as_posix(), 'sha256': digest(target)})
        records.append({'name':name,'version':version,'license_expression':dist.metadata.get('License-Expression'),
                        'license_metadata':dist.metadata.get('License'), 'license_files':files,
                        'review_required':not bool(files)})
    return records


def collect_release_materials(output, onedir):
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    records = collect_distributions(output/'licenses')
    python_license = Path(sys.base_prefix)/'LICENSE.txt'
    python_record = None
    if python_license.is_file():
        target = output/'licenses'/'Python-LICENSE.txt'
        shutil.copyfile(python_license,target)
        python_record = {'path':target.relative_to(output).as_posix(),'sha256':digest(target)}
    report = {'status':'review required; not legal clearance', 'python':sys.version,
              'python_license':python_record,'installed_distributions':records,
              'onedir_files':inventory_tree(onedir),
              'required_followup':['Match bundled binaries to licenses and corresponding source versions.',
                 'Review Qt LGPL/GPL modules, notices, corresponding source and relinking/replacement rights.',
                 'Confirm original JSX redistribution rights and unsigned executable status.']}
    (output/'license-review.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    return report


def package_candidate(candidate, root):
    """Package onefile candidate with evidence, never mark it as a verified release."""
    candidate=Path(candidate); root=Path(root)
    manifest=candidate/'candidate-build.json'
    data=json.loads(manifest.read_text(encoding='utf-8'))
    matches=[r for r in data['artifacts'] if r['mode']=='onefile']
    exe=candidate/'onefile'/'BackgroundStudio.exe'
    if len(matches)!=1 or matches[0]['sha256']!=digest(exe):
        raise RuntimeError('Candidate SHA-256 mismatch')
    if not str(data['status']).startswith('candidate only'):
        raise RuntimeError('Candidate package requires candidate status')
    dest=candidate/'BackgroundStudio-QA-candidate.zip'
    if dest.exists():
        raise FileExistsError(dest)
    for required in (candidate/'test-results.xml',candidate/'release-materials'/'license-review.json',root/'docs/qa/MANUAL-QA.md',root/'docs/qa/THIRD-PARTY-NOTICES.md'):
        if not required.is_file():
            raise RuntimeError(f'Missing candidate evidence: {required.name}')
    fd, name = tempfile.mkstemp(prefix='.candidate-',suffix='.zip',dir=candidate)
    os.close(fd)
    temporary=Path(name)
    try:
        with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
            archive.write(exe,'BackgroundStudio.exe')
            archive.writestr('SHA256SUMS.txt',f'{digest(exe)}  BackgroundStudio.exe\n')
            archive.write(manifest,'candidate-build.json')
            archive.write(candidate/'test-results.xml','test-results.xml')
            archive.write(root/'docs/qa/MANUAL-QA.md','MANUAL-QA.md')
            archive.write(root/'docs/qa/THIRD-PARTY-NOTICES.md','THIRD-PARTY-NOTICES.md')
            for folder in ('release-materials','diagnostics'):
                for file in sorted((candidate/folder).rglob('*')):
                    if file.is_file(): archive.write(file,file.relative_to(candidate).as_posix())
        if os.name=='nt': os.rename(temporary,dest)
        else: os.link(temporary,dest)
    finally:
        temporary.unlink(missing_ok=True)
    return dest
