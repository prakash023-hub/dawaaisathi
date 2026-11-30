"""Offline import and evaluation tools. Never invent clinical mappings or patient examples."""
import argparse
import datetime as dt
import json
from pathlib import Path
import re

import sources


def text(value, field, limit=300):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f'{field}: a nonempty string up to {limit} characters is required.')
    return value.strip()


def date(value, field):
    try:
        if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value): raise ValueError()
        return dt.date.fromisoformat(value)
    except (ValueError, TypeError):
        raise ValueError(f'{field}: use YYYY-MM-DD.') from None


def reviewed(record):
    for key in ('source_url', 'source_version', 'license', 'reviewer_id', 'reviewed_at', 'review_due'):
        if key not in record: raise ValueError(f'Missing {key}.')
    if not sources.valid_url(record['source_url']): raise ValueError('source_url must use HTTPS.')
    for key in ('source_version', 'license', 'reviewer_id'): text(record[key], key)
    start = date(record['reviewed_at'], 'reviewed_at')
    due = date(record['review_due'], 'review_due')
    if start > sources.now().date() or due < start: raise ValueError('Review dates are inconsistent or in the future.')
    if record.get('review_status') != 'pharmacist_reviewed': raise ValueError('A pharmacist-reviewed record is required.')


def validate_catalog(records):
    if not isinstance(records, list) or not records or len(records) > 100000:
        raise ValueError('Provide a nonempty JSON array of up to 100,000 reviewed products.')
    seen = set()
    for r in records:
        if not isinstance(r, dict): raise ValueError('Each product must be an object.')
        allowed = {'brand', 'ingredients', 'strength', 'form', 'route', 'manufacturer', 'country', 'source_url',
                   'source_version', 'license', 'reviewer_id', 'reviewed_at', 'review_due', 'review_status', 'drugbank_ids'}
        if set(r) - allowed: raise ValueError('Unexpected catalog fields.')
        reviewed(r)
        for key in ('brand', 'strength', 'form', 'route', 'manufacturer'):
            text(r.get(key), key)
        if r.get('country') != 'IN': raise ValueError('This catalog is restricted to Indian products (country IN).')
        ingredients = r.get('ingredients')
        if not isinstance(ingredients, list) or not ingredients or len(ingredients) > 20:
            raise ValueError('ingredients must contain 1–20 ingredient names.')
        for value in ingredients: text(value, 'ingredient', 100)
        ids = r.get('drugbank_ids', [])
        if not isinstance(ids, list) or any(not isinstance(i,str) or not re.fullmatch(r'DB\d{5}', i) for i in ids):
            raise ValueError('drugbank_ids must contain DrugBank ingredient IDs.')
        if ids and len(ids) != len(ingredients):
            raise ValueError('Provide one pharmacist-reviewed DrugBank ID for every ingredient.')
        identity = tuple(sources.canonical(r[k]) for k in ('brand', 'strength', 'form', 'route', 'manufacturer'))
        if identity in seen: raise ValueError('Duplicate product record.')
        seen.add(identity)
    return records


def import_catalog(path):
    raw = Path(path).read_bytes()
    if len(raw)>20*1024*1024: raise ValueError('Catalog exceeds 20 MB.')
    records = validate_catalog(json.loads(raw))
    result = {'status': 'imported_operator_attested_reviews', 'records': records, 'imported_at': sources.utc(),
              'content_sha256': sources.hashlib.sha256(raw).hexdigest(),
              'note': 'Review provenance is supplied by the importing organization; the app cannot authenticate a pharmacist credential.'}
    sources.atomic_json(sources.STORE/'indian_catalog.json',result)
    return {'status': result['status'], 'record_count': len(records)}


def validate_evaluation(records):
    if not records or len(records)>10000: raise ValueError('Supply 1–10,000 de-identified evaluation cases.')
    seen = set(); groups = {}
    allowed = {'case_id', 'document_group_id', 'split', 'deidentified', 'permission_basis', 'reviewer_id', 'text',
               'expected_medicines', 'expected_interactions', 'source_url', 'source_version', 'license',
               'reviewed_at', 'review_due', 'review_status', 'language'}
    for r in records:
        if not isinstance(r,dict) or set(r)-allowed: raise ValueError('Unexpected evaluation fields; patient identifiers must not be imported.')
        reviewed(r)
        if r.get('deidentified') is not True: raise ValueError('Explicit de-identification attestation is required.')
        text(r.get('permission_basis'), 'permission_basis')
        for key in ('case_id','document_group_id'):
            if not isinstance(r.get(key),str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',r[key]): raise ValueError('Use pseudonymous case and document-group IDs.')
        if r['case_id'] in seen: raise ValueError('Duplicate case ID.')
        seen.add(r['case_id'])
        if r.get('split') not in ('train','validation','test'): raise ValueError('Choose train, validation or test split.')
        if groups.setdefault(r['document_group_id'],r['split']) != r['split']: raise ValueError('Document group appears in multiple splits (evaluation leakage).')
        value = text(r.get('text'), 'text', 8000)
        # This detects some obvious identifiers; it is not a de-identification service.
        if re.search(r'\b(?:patient|address|dob|date of birth|phone|mobile|hospital id|mrn)\s*[:=]|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b\d{10,}\b', value, re.I):
            raise ValueError('Possible patient identifiers. Redact and review offline before import.')
        if r.get('language') not in ('en','ml','hi','ta'): raise ValueError('Unsupported evaluation language.')
        expected = r.get('expected_medicines')
        if not isinstance(expected,list) or not expected or len(expected)>12: raise ValueError('Expected medicine names are required (1–12).')
        for value in expected: text(value,'expected medicine',100)
        if len(set(sources.canonical(x) for x in expected)) != len(expected): raise ValueError('Duplicate expected medicine.')
        for pair in r.get('expected_interactions',[]):
            if not isinstance(pair,dict) or set(pair) != {'medicines','expectation','source_url'}: raise ValueError('Invalid expected interaction.')
            if pair['expectation'] not in ('interaction','requires_review'): raise ValueError('Do not use safe or negative clearance labels.')
            if not isinstance(pair['medicines'],list) or len(pair['medicines'])!=2 or any(n not in expected for n in pair['medicines']): raise ValueError('Expected pair must refer to two annotated medicines.')
            if not sources.valid_url(pair['source_url']): raise ValueError('Interaction annotation requires an HTTPS source.')
    return records


def import_evaluation(path):
    raw=Path(path).read_bytes()
    if len(raw)>20*1024*1024: raise ValueError('Evaluation data exceeds 20 MB.')
    records=validate_evaluation([json.loads(line) for line in raw.decode().splitlines() if line.strip()])
    sources.atomic_json(sources.STORE/'evaluation_cases.json',records)
    manifest={'status':'imported_operator_attested_deidentified','record_count':len(records),'imported_at':sources.utc(),
              'content_sha256':sources.hashlib.sha256(raw).hexdigest(), 'split_counts':{s:sum(r['split']==s for r in records) for s in ('train','validation','test')}}
    sources.atomic_json(sources.STORE/'evaluation_manifest.json',manifest)
    return manifest


def evaluate(split='test'):
    from app import medicines
    cases=sources.read_json(sources.STORE/'evaluation_cases.json',[])
    selected=[r for r in cases if r['split']==split]
    if not selected: raise ValueError('No imported cases for this split. Import permissioned, reviewed cases first.')
    tp=fp=fn=exact=0
    for case in selected:
        try: predicted={sources.canonical(n) for n in medicines(case['text'])}
        except ValueError: predicted=set()
        expected={sources.canonical(n) for n in case['expected_medicines']}
        tp+=len(expected&predicted); fp+=len(predicted-expected); fn+=len(expected-predicted); exact+=predicted==expected
    result={'generated_at':sources.utc(),'scope':'Medicine-name parser only, using supplied OCR transcriptions; not OCR image accuracy or clinical validation.',
            'split':split,'cases':len(selected),'exact_list_accuracy':exact/len(selected),'precision':tp/(tp+fp) if tp+fp else 0,
            'recall':tp/(tp+fn) if tp+fn else 0,'interaction_accuracy':'not_assessed','clinical_readiness':'not_established'}
    sources.atomic_json(sources.STORE/'evaluation_result.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for command in ('import-catalog','import-evaluation'):
        sub.add_parser(command).add_argument('path')
    sub.add_parser('refresh-cdsco')
    sub.add_parser('status')
    sub.add_parser('evaluate').add_argument('--split',choices=('train','validation','test'),default='test')
    args=parser.parse_args()
    try:
        if args.command=='import-catalog':result=import_catalog(args.path)
        elif args.command=='import-evaluation':result=import_evaluation(args.path)
        elif args.command=='refresh-cdsco':result=sources.refresh_cdsco()
        elif args.command=='evaluate':result=evaluate(args.split)
        else:result=sources.source_status()
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,sources.requests.RequestException) as error:
        parser.exit(1,'Failed: '+str(error)+'\n')

if __name__=='__main__':main()
