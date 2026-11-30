"""Build a source release using explicit public inputs; never include runtime data or secrets."""
import hashlib
import json
from pathlib import Path
import zipfile


def main(public_only=False):
    root = Path(__file__).resolve().parents[2]
    base = root / 'analysis/integrated'
    names = ['app.py', 'server.py', 'sources.py', 'data_tools.py', 'index.html',
             'README.md', 'PRODUCTION.md', 'requirements.txt', '.env.example', '.gitignore',
             'test_app.py', 'test_server.py', 'test_sources.py', 'smoke.py',
             'source_smoke.py', 'ocr_smoke.py', 'package.py',
             'ambiguity.py', 'ambiguity.js', 'voice-list.js', 'guided-voice.js',
             'submission/COMBINED-APP.txt', 'MANUAL-CHECKS.md',
             'submission/PUBLIC-README.txt', 'submission/LICENSE-INSTRUCTIONS.txt', 'submission/CURRENT-VERIFICATION.txt',
             'submission/A-CODE-AUDIT.txt', 'submission/B-SCALER-FIT.txt',
             'submission/DEVPOST-FINAL.txt', 'submission/SCALER-FINAL.txt',
             'submission/HYBRID-VIDEO-SCRIPT.txt', 'submission/SCALER-VIDEO-SCRIPT.txt',
             'submission/FINALE-PITCH-5MIN.txt', 'submission/TASK-STATUS.txt',
             'submission/screenshots/README.txt',
             'submission/approval-drafts/README.txt',
             'submission/approval-drafts/APACHE-2.0-TEXT.txt',
             'submission/approval-drafts/NOTICE-DRAFT.txt',
             'voice-original/README.md', 'voice-original/index.html',
             'voice-original/src/app.js', 'voice-original/src/styles.css',
             'voice-original/Dockerfile', 'voice-original/compose.yaml', 'voice-original/.env.example', 'firebase-config.example.js',
             'assets/medisafe-logo.png', 'assets/medisafe-logo.prompt.txt',
             'launch.command', 'submission/DEVPOST-DRAFT.txt',
             'submission/DEMO-SCRIPT.txt', 'submission/RELEASE-CHECKLIST.txt',
             'submission/FICTIONAL-REVIEW-WORKSHEET.csv',
             'submission/REVIEW-RESPONSE.txt', 'submission/VERIFIED-DEMO.txt', 'submission/PROJECT-README.txt',
             'templates/indian_catalog.json', 'templates/evaluation_case.json']
    # A focused archive can rebuild itself without historical internal documents.
    public_only = public_only or not (base/'submission/COMBINED-APP.txt').is_file()
    if public_only:
        keep = {'submission/PUBLIC-README.txt', 'submission/LICENSE-INSTRUCTIONS.txt', 'submission/CURRENT-VERIFICATION.txt',
                'submission/DEVPOST-FINAL.txt', 'submission/HYBRID-VIDEO-SCRIPT.txt'}
        names = [name for name in names if not name.startswith('submission/') or name in keep]
    files = [base/name for name in names]
    files += [root/'README.md', root/'.gitignore', root/'.dockerignore',
              root/'Dockerfile', root/'compose.yaml', root/'.env.example', root/'main.py', root/'src/xml_parser.py', root/'src/dailymed_client.py',
              root/'data/metformin_label.xml', root/'data/pharmacokinetics.txt']
    for license_file in ('LICENSE', 'NOTICE'):
        if (root/license_file).is_file():
            files.append(root/license_file)
    payload = {str(Path('PharmaLabel-AI')/p.relative_to(root)): p.read_bytes() for p in files}
    payload['PharmaLabel-AI/MANUAL-CHECKS.md'] = (base/'MANUAL-CHECKS.md').read_bytes()
    readme = base/('submission/PUBLIC-README.txt' if public_only else 'submission/PROJECT-README.txt')
    payload['PharmaLabel-AI/README.md'] = readme.read_bytes()
    if public_only:
        payload['PharmaLabel-AI/LICENSE-INSTRUCTIONS.txt'] = (base/'submission/LICENSE-INSTRUCTIONS.txt').read_bytes()
    manifest = {name: hashlib.sha256(data).hexdigest() for name, data in payload.items()}
    out = root/('exports/DawaaiSathi-Hybrid-review.zip' if public_only else 'exports/PharmaLabel-AI-full-project.zip')
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, data in payload.items():
            archive.writestr(name, data)
        archive.writestr('PharmaLabel-AI/SHA256SUMS.json', json.dumps(manifest, indent=2))
    with zipfile.ZipFile(out) as archive:
        assert archive.testzip() is None
        for name, fingerprint in manifest.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == fingerprint
        assert not any('/store/' in n or n.endswith('/.env') for n in archive.namelist())
        assert not any(n.endswith('/firebase-config.js') for n in archive.namelist())
    print(f'Verified {len(payload)} source files and SHA-256 manifest: {out}')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--hybrid', action='store_true', help='Exclude internal and other-event drafts')
    main(public_only=parser.parse_args().hybrid)
