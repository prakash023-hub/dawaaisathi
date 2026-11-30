"""Source-backed evidence; no missing lookup is interpreted as clinical clearance."""
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import urllib.parse
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

import requests
from dotenv import load_dotenv

HOME = Path(__file__).resolve().parent
load_dotenv(HOME / '.env', override=False)
STORE = HOME / 'store'
TTL = dt.timedelta(hours=24)
NS = {'s': 'urn:hl7-org:v3'}
LOCK = threading.RLock()
DOCS = {
    'DailyMed': 'https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm',
    'RxNorm': 'https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.findRxcuiByString.html',
    'CDSCO': 'https://cdsco.gov.in/opencms/opencms/en/Approval_new/Approved-New-Drugs',
    'DrugBank': 'https://go.drugbank.com/clinical/drug_drug_interaction_checker/',
}
SECTION_WORDS = ('indication', 'dosage', 'contraindication', 'warning', 'precaution', 'interaction',
                 'adverse', 'specific population', 'pharmacokinetic', 'clinical pharmacology', 'patient counseling')


def now():
    return dt.datetime.now(dt.timezone.utc)


def utc():
    return now().isoformat()


def canonical(value):
    return ' '.join(value.split()).casefold()


def valid_url(value):
    if not isinstance(value, str):
        return False
    parsed = urllib.parse.urlsplit(value)
    return parsed.scheme == 'https' and bool(parsed.hostname) and not parsed.username and not parsed.password


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with LOCK:
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2))
        temporary.replace(path)


def read_json(path, default=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def fetch_json(url, params=None, headers=None):
    # Endpoints are fixed in code; no user-supplied URLs are requested by the server.
    response = requests.get(url, params=params, headers=headers, timeout=(5, 15), allow_redirects=False)
    response.raise_for_status()
    if not 200 <= response.status_code < 300 or len(response.content) > 8 * 1024 * 1024:
        raise ValueError('Unexpected source response.')
    return response.json()


def provenance(record, fetched_at=None, fresh='live'):
    record = dict(record)
    record['retrieved_at'] = fetched_at or utc()
    record['freshness'] = fresh
    record['content_sha256'] = digest({k: v for k, v in record.items() if k not in ('retrieved_at', 'freshness', 'content_sha256')})
    return record


def cached(provider, key, loader):
    """Cache successful public evidence only; stale fallback is always visibly marked."""
    path = STORE / 'cache' / (digest([provider, key]) + '.json')
    entry = read_json(path, {})
    if not isinstance(entry, dict) or (entry and entry.get('content_sha256') != digest({
            k: v for k, v in entry.items() if k not in ('retrieved_at', 'freshness', 'content_sha256')})):
        entry = {}
    try:
        age = now() - dt.datetime.fromisoformat(entry['retrieved_at'])
        if dt.timedelta(0) <= age < TTL:
            return dict(entry, freshness='cached_under_24_hours')
    except (KeyError, ValueError, TypeError):
        pass
    try:
        record = loader()
        if record:
            record = provenance(record)
            try:
                atomic_json(path, record)
            except OSError:
                record['cache_note'] = 'Evidence retrieved but could not be saved to the local cache.'
            return record
    except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError, ET.ParseError):
        pass
    if entry and entry.get('retrieved_at'):
        return dict(entry, freshness='stale_source_unavailable')
    return None


def rxnorm(name):
    def load():
        ids = fetch_json('https://rxnav.nlm.nih.gov/REST/rxcui.json', {'name': name, 'search': 0}).get('idGroup', {}).get('rxnormId', [])
        ids = [value for value in ids if isinstance(value, str) and re.fullmatch(r'\d+', value)]
        if not ids:
            return None
        concepts = []
        for identifier in ids[:5]:
            item = fetch_json(f'https://rxnav.nlm.nih.gov/REST/rxcui/{identifier}/properties.json').get('properties', {})
            if item.get('rxcui') == identifier:
                concepts.append({k: item[k] for k in ('rxcui', 'name', 'tty') if k in item})
        if not concepts:
            return None
        return {'status': 'exact_concept_found' if len(concepts) == 1 and len(ids) == 1 else 'ambiguous',
                'source': 'RxNorm exact-name search (US terminology)', 'url': DOCS['RxNorm'], 'concepts': concepts,
                'note': 'A terminology match does not verify the supplied strength, formulation, Indian brand or clinical suitability.'}
    return cached('rxnorm-exact-v1', canonical(name), load) or {
        'status': 'unverified', 'source': 'RxNorm', 'url': DOCS['RxNorm'], 'concepts': [],
        'note': 'No exact concept found, or source unavailable. No approximate substitution was applied.'}


def parse_spl(xml, name):
    if len(xml) > 8 * 1024 * 1024 or b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper():
        raise ValueError('Unsupported SPL XML.')
    root = ET.fromstring(xml)
    identities = set()
    exact_products = set()
    single_ingredients = set()
    # Validate product/ingredient identity in structured fields, never against arbitrary label prose.
    for tag in ('manufacturedMedicine', 'manufacturedProduct'):
        for product in root.findall(f'.//s:{tag}', NS):
            for element in product.findall('s:name', NS):
                exact_products.add(canonical(' '.join(element.itertext())))
            ingredients = set()
            for ingredient in product.findall('s:ingredient', NS):
                if ingredient.get('classCode') not in ('ACTIB', 'ACTIM', 'ACTIR'):
                    continue
                for substance in ingredient.findall('s:ingredientSubstance/s:name', NS):
                    ingredients.add(canonical(' '.join(substance.itertext())))
            identities.update(ingredients)
            if len(ingredients) == 1:
                single_ingredients.update(ingredients)
    identities.update(exact_products)
    if canonical(name) not in exact_products | single_ingredients:
        return None
    sections = {}
    for section in root.findall('.//s:section', NS):
        title = section.find('s:title', NS)
        text = section.find('s:text', NS)
        if title is None or text is None:
            continue
        heading = ' '.join(' '.join(title.itertext()).split())
        if any(word in heading.casefold() for word in SECTION_WORDS):
            sections[heading] = ' '.join(' '.join(text.itertext()).split())
    setid = root.find('s:setId', NS)
    effective = root.find('s:effectiveTime', NS)
    version = root.find('s:versionNumber', NS)
    if setid is None or not re.fullmatch(r'[a-fA-F0-9-]{36}', setid.get('root', '')) or not sections:
        return None
    return {'name': name, 'status': 'label_found', 'source': 'DailyMed live SPL (US product label)',
            'url': 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=' + setid.get('root'),
            'label_date': effective.get('value') if effective is not None else None,
            'source_version': version.get('value') if version is not None else None,
            'identities': sorted(identities), 'sections': sections,
            'scope_note': 'One reference label; exact ingredient or product-name match is not confirmation of the dispensed formulation.'}


def dailymed(name):
    def load():
        rows = fetch_json('https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json',
                          {'drug_name': name, 'name_type': 'both', 'pagesize': 5, 'page': 1, 'doctype': '34391-3'}).get('data', [])
        for row in rows[:5]:
            identifier = row.get('setid', '')
            if not re.fullmatch(r'[a-fA-F0-9-]{36}', identifier):
                continue
            response = requests.get(f'https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{identifier}.xml',
                                    timeout=(5, 15), allow_redirects=False)
            response.raise_for_status()
            if response.status_code != 200:
                continue
            record = parse_spl(response.content, name)
            if record:
                return record
        return None
    return cached('dailymed-spl-v2', canonical(name), load)


def openfda(name):
    fields = ['indications_and_usage', 'dosage_and_administration', 'contraindications', 'boxed_warning',
              'warnings_and_cautions', 'warnings', 'drug_interactions', 'adverse_reactions',
              'use_in_specific_populations', 'clinical_pharmacology']
    def load():
        # Name validation happens before this; parameter quoting is not a substitute for identity validation.
        q = f'openfda.generic_name:"{name}" OR openfda.brand_name:"{name}"'
        rows = fetch_json('https://api.fda.gov/drug/label.json', {'search': q, 'limit': 5, 'sort': 'effective_time:desc'}).get('results', [])
        for item in rows:
            names = item.get('openfda', {})
            identities = names.get('generic_name', []) + names.get('brand_name', [])
            if canonical(name) not in [canonical(n) for n in identities]:
                continue
            sections = {f: '\n'.join(item[f]) for f in fields if isinstance(item.get(f), list) and all(isinstance(v,str) for v in item[f])}
            if not sections:
                continue
            return {'name': name, 'status': 'label_found', 'source': 'openFDA SPL (US product label)',
                    'url': 'https://api.fda.gov/drug/label.json?' + urllib.parse.urlencode({'search': 'id:"' + item['id'] + '"'}),
                    'label_date': item.get('effective_time'), 'source_version': item.get('version'),
                    'identities': identities, 'sections': sections,
                    'scope_note': 'One reference product; verify manufacturer, strength, route and formulation.'}
    return cached('openfda-spl-v1', canonical(name), load)


def catalog():
    data = read_json(STORE / 'indian_catalog.json', {'records': [], 'status': 'not_imported'})
    if isinstance(data,dict) and isinstance(data.get('records'),list):
        if not data['records']:
            return data
        try:
            from data_tools import validate_catalog
            validate_catalog(data['records'])
            return data
        except (ValueError,TypeError,KeyError,AttributeError):
            pass
    return {'records': [], 'status': 'invalid_catalog'}


def indian_mapping(name):
    data=catalog()
    if data.get('status')=='invalid_catalog':
        return {'status':'unavailable','note':'The local catalog is invalid. Re-import reviewed data; no mapping was used.'}
    hits = [record for record in data['records'] if canonical(record['brand']) == canonical(name)]
    if not hits:
        return {'status': 'not_found', 'note': 'No pharmacist-reviewed Indian brand mapping has been imported.'}
    if len(hits) != 1:
        return {'status': 'ambiguous', 'note': 'Multiple formulations have this name. Confirm the exact product.', 'candidates': hits}
    result = dict(hits[0], status='reviewed_mapping')
    result['freshness'] = 'review_due' if dt.date.fromisoformat(result['review_due']) < now().date() else 'within_review_window'
    return result


def enrich(name):
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rx = pool.submit(rxnorm, name)
        dm = pool.submit(dailymed, name)
        fd = pool.submit(openfda, name)
        return {'rxnorm': rx.result(), 'dailymed': dm.result(), 'openfda': fd.result(), 'indian_mapping': indian_mapping(name)}


class ApprovalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.cells = None
        self.cell = None
        self.urls = []
    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.cells = []; self.urls = []
        if tag == 'td' and self.cells is not None:
            self.cell = ''
        if tag == 'a' and self.cells is not None:
            href = dict(attrs).get('href', '')
            url = urllib.parse.urljoin(DOCS['CDSCO'], href)
            parsed = urllib.parse.urlsplit(url)
            is_document = parsed.path.lower().endswith('.pdf') or parsed.path.endswith('/download_file_division.jsp')
            if parsed.hostname in ('cdsco.gov.in', 'www.cdsco.gov.in') and is_document:
                self.urls.append(url)
    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data
    def handle_endtag(self, tag):
        if tag == 'td' and self.cell is not None:
            self.cells.append(' '.join(self.cell.split())); self.cell = None
        if tag == 'tr' and self.cells is not None:
            if len(self.cells) >= 4 and 'drug' in self.cells[1].casefold() and 'approv' in self.cells[1].casefold():
                for url in self.urls:
                    if url not in [row['url'] for row in self.links]:
                        self.links.append({'url': url, 'title': self.cells[1], 'release_date_as_published': self.cells[2]})
            self.cells = None; self.cell = None; self.urls = []


def refresh_cdsco():
    response = requests.get(DOCS['CDSCO'], timeout=(5, 20))
    response.raise_for_status()
    if len(response.content) > 4 * 1024 * 1024: raise ValueError('CDSCO response too large.')
    parser = ApprovalLinks(); parser.feed(response.text)
    if not parser.links: raise ValueError('No approval documents found; keeping the previous snapshot.')
    data = provenance({'source': 'CDSCO new-drug approval document index', 'url': DOCS['CDSCO'],
                       'documents': parser.links, 'status': 'document_index_only',
                       'note': 'Approval documents are regulatory references, not a complete brand catalog or safety/interaction check.'})
    atomic_json(STORE / 'cdsco_index.json', data)
    return data


def source_status():
    india = catalog()
    cdsco = read_json(STORE / 'cdsco_index.json', {})
    dataset = read_json(STORE / 'evaluation_manifest.json', {})
    freshness = 'unknown'
    try:
        age = now() - dt.datetime.fromisoformat(cdsco['retrieved_at'])
        freshness = 'retrieved_under_24_hours' if dt.timedelta(0) <= age < TTL else 'refresh_due'
    except (KeyError, ValueError, TypeError):
        pass
    return {'public_sources': [
        {'name': 'DailyMed', 'status': 'configured_on_demand', 'url': DOCS['DailyMed']},
        {'name': 'RxNorm', 'status': 'configured_exact_matching_only', 'url': DOCS['RxNorm']},
        {'name': 'openFDA', 'status': 'configured_on_demand', 'url': 'https://open.fda.gov/apis/drug/label/'},
        {'name': 'CDSCO', 'status': cdsco.get('status', 'not_refreshed'), 'url': DOCS['CDSCO'],
         'retrieved_at': cdsco.get('retrieved_at'), 'freshness': freshness,
         'documents': cdsco.get('documents', []), 'note': cdsco.get('note')}],
        'drugbank': {'status': 'credential_configured_not_clinically_validated' if os.environ.get('DRUGBANK_API_KEY') else 'requires_licensed_api_key', 'url': DOCS['DrugBank']},
        'indian_catalog': {'status': india.get('status', 'imported'), 'record_count': len(india['records']), 'imported_at': india.get('imported_at')},
        'evaluation_data': {'status': dataset.get('status', 'not_imported'), 'record_count': dataset.get('record_count', 0), 'imported_at': dataset.get('imported_at')}}


def drugbank_pair(left, right):
    """The licensed endpoint is queried only with explicit reviewed ingredient IDs."""
    result = {'status': 'unverified', 'source': 'DrugBank', 'url': DOCS['DrugBank'], 'interactions': []}
    key = os.environ.get('DRUGBANK_API_KEY', '').strip()
    if not key:
        return dict(result, reason='Licensed DrugBank API credentials have not been configured.')
    mappings = [indian_mapping(name) for name in (left, right)]
    if any(m.get('status') != 'reviewed_mapping' or m.get('freshness') != 'within_review_window' or not m.get('drugbank_ids') for m in mappings):
        return dict(result, reason='Current pharmacist-reviewed ingredient-to-DrugBank IDs are required for both medicines.')
    ids = sorted(set(identifier for m in mappings for identifier in m['drugbank_ids']))
    if len(ids) < 2:
        return dict(result, reason='Duplicate ingredient or insufficient distinct IDs. Review duplicate therapy manually.')
    try:
        data = fetch_json('https://api.drugbank.com/v1/ddi', {'drugbank_id': ','.join(ids)}, {'Authorization': key, 'Accept': 'application/json'})
        if not isinstance(data, dict) or not isinstance(data.get('interactions'), list):
            raise ValueError('Unexpected response schema.')
        interactions = []
        for item in data['interactions']:
            a = item.get('ingredient', {}).get('drugbank_id')
            b = item.get('affected_ingredient', {}).get('drugbank_id')
            if a not in ids or b not in ids or not isinstance(item.get('description'), str):
                raise ValueError('Unexpected interaction identifiers.')
            interactions.append({k: item[k] for k in ('ingredient', 'affected_ingredient', 'description', 'extended_description', 'severity', 'management', 'evidence_level') if k in item})
        return provenance(dict(result, status='interaction_reported' if interactions else 'no_returned_alert_unverified',
                               interactions=interactions, source_version=data.get('version'),
                               pagination_complete=data.get('total_results') == len(interactions),
                               reason='Provider findings for reviewed IDs only; empty, partial or successful results do not establish prescription safety.'))
    except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError):
        return dict(result, reason='Licensed provider unavailable, access denied, or response could not be validated.')
