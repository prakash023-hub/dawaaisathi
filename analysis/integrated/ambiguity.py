"""Opt-in candidate discovery. Suggestions never authorize label retrieval."""
import datetime as dt
import difflib
from decimal import Decimal
import re
import secrets
import threading
import time
from collections import OrderedDict

import requests

import app
import sources

LIMIT = 5
DISCOVERY_LIMIT = 20
SESSIONS = OrderedDict()
LOCK = threading.Lock()
SESSION_SECONDS = 900


def model_review(value, candidate_id):
    """Validate browser-reported model evidence; this is not server attestation."""
    if not isinstance(value, dict) or value.get('candidate_id') != candidate_id:
        raise app.InputError('Run AI candidate review again before confirming a match.')
    explanation = value.get('explanation')
    source = value.get('inference_source')
    consent = value.get('cloud_consent')
    if (not isinstance(explanation, str) or not 1 <= len(explanation.strip()) <= 500
            or source not in ('on_device', 'in_cloud') or not isinstance(consent, bool)):
        raise app.InputError('The AI review evidence is incomplete. Review the candidates again.')
    if source == 'in_cloud' and not consent:
        raise app.InputError('Cloud review requires explicit consent before inference.')
    return {'candidate_id': candidate_id, 'explanation': explanation.strip(),
            'inference_source': source, 'cloud_consent': consent,
            'provenance': 'browser_reported_sdk_response_not_server_attested'}


def strengths(text):
    units = {'g': ('mg', Decimal(1000)), 'mg': ('mg', Decimal(1)),
             'mcg': ('mg', Decimal('0.001')), 'ml': ('ml', Decimal(1)),
             'units': ('units', Decimal(1)), '%': ('%', Decimal(1))}
    values = []
    for number, unit in re.findall(r'(\d+(?:\.\d+)?)\s*(mcg|mg|ml|g|units|%)(?![a-z])', text, re.I):
        normalized_unit, scale = units[unit.lower()]
        values.append((Decimal(number) * scale, normalized_unit))
    return values


def qualifiers(text):
    patterns = {
        'extended release': r'\b(?:XR|ER|XL|extended[ -]+release)\b',
        'immediate release': r'\b(?:IR|immediate[ -]+release)\b',
        'sustained release': r'\b(?:SR|sustained[ -]+release)\b',
        'controlled release': r'\b(?:CR|controlled[ -]+release)\b',
        'modified release': r'\b(?:MR|modified[ -]+release)\b',
        'delayed release': r'\b(?:DR|delayed[ -]+release)\b',
        'enteric coated': r'\b(?:EC|enteric[ -]+coated)\b',
        'long acting': r'\b(?:LA|long[ -]+acting)\b',
        'tablet': r'\b(?:tab\.?|tablet)\b',
        'capsule': r'\b(?:cap\.?|capsule)\b',
        'solution': r'\bsolution\b',
        'suspension': r'\bsuspension\b',
        'oral': r'\boral\b',
        'topical': r'\btopical\b',
        'injection': r'\b(?:injection|injectable)\b'
    }
    return {key for key, pattern in patterns.items() if re.search(pattern, text, re.I)}


def fragment(value):
    # Accept a single medication fragment, never a complete OCR document.
    if not isinstance(value, str) or not 2 <= len(value) <= 120:
        raise app.InputError('Enter one medicine fragment, up to 120 characters.')
    value = value.strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,59}(?:\s+\d+(?:\.\d+)?\s*(?:mcg|mg|g|ml|units|%)(?:\s*/\s*\d*(?:\.\d+)?\s*(?:ml|mg|g))?(?:\s+[A-Za-z -]+)?)?", value, re.I):
        raise app.InputError('Use only one medicine name and its strength/formulation. Remove identifiers and instructions.')
    if re.search(r'\b(patient|name|dob|age|address|phone|email|mrn|take|daily|twice|doctor|dr)\b', value, re.I):
        raise app.InputError('Remove patient information and directions from the medicine fragment.')
    entries = app.medicine_entries(value)
    if len(entries) != 1:
        raise app.InputError('Review one medicine fragment at a time.')
    return entries[0]


def candidates(value, attested):
    if attested is not True:
        raise app.InputError('Confirm this is a fictional medicine fragment with no patient information.')
    entry = fragment(value)
    original = entry['supplied_entries'][0]
    choices = []
    seen = set()

    def add(identifier, name, source, url, details=''):
        if identifier in seen or len(choices) >= LIMIT:
            return
        evidence = name + ' ' + details
        # Missing/conflicting supplied strength or formulation cannot be repaired by a model.
        if strengths(original) and strengths(original) != strengths(evidence):
            return
        original_qualifiers, candidate_qualifiers = qualifiers(original), qualifiers(evidence)
        release_types = {'extended release', 'immediate release', 'sustained release',
                         'controlled release', 'modified release', 'delayed release',
                         'enteric coated', 'long acting'}
        if (not original_qualifiers.issubset(candidate_qualifiers)
                or original_qualifiers & release_types != candidate_qualifiers & release_types):
            return
        # The existing parser must accept the provider's lookup name too.
        try:
            parsed = app.medicine_entries(name)
        except ValueError:
            return
        if len(parsed) != 1:
            return
        seen.add(identifier)
        choices.append({'id': identifier, 'name': name, 'lookup_name': parsed[0]['name'],
                        'source': source, 'url': url, 'details': details[:500]})

    # Use only current reviewed catalog records. Retain each formulation as a separate choice.
    for record in sources.catalog()['records']:
        if dt.date.fromisoformat(record['review_due']) < sources.now().date():
            continue
        similarity = difflib.SequenceMatcher(None, sources.canonical(entry['name']),
                                           sources.canonical(record['brand'])).ratio()
        if similarity >= 0.65:
            add('catalog:' + sources.digest(record), record['brand'], 'Reviewed Indian catalog',
                record['source_url'], ' · '.join(record[k] for k in ('strength', 'form', 'route', 'manufacturer')))

    exact = sources.rxnorm(entry['name'])
    for concept in exact.get('concepts', []):
        add('rxnorm:' + concept['rxcui'], concept['name'], 'RxNorm', exact['url'])
    notes = []
    if len(choices) < LIMIT:
        try:
            data = sources.fetch_json('https://rxnav.nlm.nih.gov/REST/approximateTerm.json',
                                      {'term': original, 'maxEntries': DISCOVERY_LIMIT, 'option': 1})
            for item in (data.get('approximateGroup', {}).get('candidate') or [])[:DISCOVERY_LIMIT]:
                identifier = item.get('rxcui', '')
                if not isinstance(identifier, str) or not re.fullmatch(r'\d+', identifier):
                    continue
                if 'rxnorm:' + identifier in seen or len(choices) >= LIMIT:
                    continue
                properties = sources.fetch_json(
                    f'https://rxnav.nlm.nih.gov/REST/rxcui/{identifier}/properties.json').get('properties', {})
                if properties.get('rxcui') == identifier and properties.get('name'):
                    add('rxnorm:' + identifier, properties['name'], 'RxNorm',
                        'https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.getApproximateMatch.html')
        except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError):
            notes.append('RxNorm candidate discovery unavailable or incomplete.')

    if not choices and (strengths(original) or qualifiers(original)):
        notes.append('No candidate preserved all supplied strength/formulation details. Concentration equivalence and complex release naming are not normalized. Do not remove details to force a match; seek pharmacist clarification.')

    # Session contents are bounded, in memory only, and expire after fifteen minutes.
    ticket = secrets.token_urlsafe(32)
    created_at = sources.now()
    expires_at = (created_at + dt.timedelta(seconds=SESSION_SECONDS)).isoformat()
    with LOCK:
        expired = [key for key, session in SESSIONS.items() if session['expires'] <= time.monotonic()]
        for key in expired:
            del SESSIONS[key]
        SESSIONS[ticket] = {'expires': time.monotonic() + SESSION_SECONDS,
                            'created_at': created_at.isoformat(), 'original': original,
                            'original_name': entry['name'], 'candidates': choices}
        while len(SESSIONS) > 128:
            SESSIONS.popitem(last=False)
    return {'ticket': ticket, 'ocr_text': original, 'candidates': choices, 'notes': notes,
            'expires_at': expires_at,
            'status': 'candidates_for_review' if choices else 'needs_pharmacist_clarification'}


def confirmed_matches(text, reviews):
    """Validate membership again at the boundary that can retrieve official labels."""
    if not isinstance(reviews, list) or len(reviews) > 12:
        raise app.InputError('Invalid ambiguity reviews.')
    entries = app.medicine_entries(text)
    matches = {}
    with LOCK:
        for review in reviews:
            if not isinstance(review, dict) or review.get('pharmacist_confirmed') is not True:
                raise app.InputError('A pharmacist must explicitly confirm each candidate.')
            ticket, identifier = review.get('ticket'), review.get('candidate_id')
            if not isinstance(ticket, str) or not isinstance(identifier, str):
                raise app.InputError('Invalid ambiguity review.')
            session = SESSIONS.get(ticket)
            if not session or session['expires'] <= time.monotonic():
                raise app.InputError('Candidate review expired. Review possible matches again.')
            choice = next((item for item in session['candidates'] if item['id'] == identifier), None)
            # One review cannot silently resolve multiple supplied strengths/formulations.
            entry = next((item for item in entries if item['name'] == session['original_name']), None)
            if not choice or not entry or entry['supplied_entries'] != [session['original']]:
                raise app.InputError('The medicine entry changed or has multiple formulations. Review each separately.')
            if entry['name'] in matches:
                raise app.InputError('Duplicate ambiguity review.')
            ai_review = model_review(review.get('model_review'), identifier)
            matches[entry['name']] = dict(
                choice, original=session['original'], pharmacist_confirmed=True,
                confirmation_received_at=sources.utc(), candidate_list_created_at=session['created_at'],
                ai_review=ai_review,
                candidates_considered=[{'id': item['id'], 'name': item['name'],
                                        'details': item['details'], 'source': item['source']}
                                       for item in session['candidates']])
    resolved = [sources.canonical(matches.get(entry['name'], {}).get('lookup_name', entry['name']))
                for entry in entries]
    if len(set(resolved)) != len(resolved):
        raise app.InputError('Two entries resolve to the same lookup name. Review these formulations separately.')
    return matches
