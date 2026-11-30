"""Unified local prescription review. Run with the repository's .venv Python."""
import concurrent.futures
import datetime as dt
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import requests
import sources

ROOT = Path(__file__).resolve().parents[2]
FIELDS = ['indications_and_usage', 'dosage_and_administration', 'contraindications', 'boxed_warning', 'warnings_and_cautions', 'warnings', 'drug_interactions', 'adverse_reactions', 'use_in_specific_populations', 'clinical_pharmacology']
LANGUAGES = {'en':'English', 'ml':'Malayalam', 'hi':'Hindi', 'ta':'Tamil'}
PAIR_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=4)
PAIR_TIMEOUT = 45

class InputError(ValueError):
    """A fixed, safe-to-display validation message authored by this application."""

NOTICE = {
'en':'Verification incomplete. Safety is not established. Review every medicine, dose and interaction with a pharmacist. Do not change treatment based on this report.',
'ml':'പരിശോധന അപൂർണ്ണമാണ്. സുരക്ഷ സ്ഥിരീകരിച്ചിട്ടില്ല. ഓരോ മരുന്നും ഡോസും മരുന്നുകൾ തമ്മിലുള്ള പ്രതികരണങ്ങളും ഫാർമസിസ്റ്റുമായി പരിശോധിക്കുക. ഈ റിപ്പോർട്ടിന്റെ അടിസ്ഥാനത്തിൽ ചികിത്സ മാറ്റരുത്.',
'hi':'सत्यापन अधूरा है। सुरक्षा स्थापित नहीं हुई है। प्रत्येक दवा, खुराक और दवाओं की परस्पर क्रिया की फार्मासिस्ट से जाँच कराएँ। इस रिपोर्ट के आधार पर उपचार न बदलें।',
'ta':'சரிபார்ப்பு முழுமையடையவில்லை. பாதுகாப்பு உறுதி செய்யப்படவில்லை. ஒவ்வொரு மருந்து, அளவு மற்றும் மருந்து இடைவினையையும் மருந்தாளரிடம் சரிபார்க்கவும். இந்த அறிக்கையின் அடிப்படையில் சிகிச்சையை மாற்ற வேண்டாம்.'}

def medicine_entries(text):
    if not isinstance(text, str) or len(text)>8000:
        raise ValueError('Enter up to 8,000 characters.')
    entries={}
    for line in re.split(r'[,;\n]+', text):
        name=re.sub(r'^\s*(?:\d+[.)]|[-•])\s*', '', line).strip()
        parts=re.split(r'\s+\d',name,maxsplit=1)
        if len(parts)>1 and ('+' in parts[1] or re.search(r'/\s*[^\W\d_]|\band\b',parts[1],re.I)):
            raise ValueError('A combination medicine may have been entered. Confirm every ingredient separately before analysis.')
        original=name
        name=parts[0].strip()
        if len(parts)>1:
            release=re.search(r'\b(?:XR|ER|SR|CR|IR|MR|DR|EC|XL|LA|(?:extended|immediate|sustained|controlled|modified|delayed)[ -]+release|enteric[ -]+coated)\b',parts[1],re.I)
            if release:
                name+=' '+release.group()
        name=re.sub(r'^(?:tab(?:let)?|cap(?:sule)?)\.?\s+', '',name,flags=re.I)
        if name:
            entry=entries.setdefault(name.casefold(),{'name':name,'supplied_entries':[]})
            if original not in entry['supplied_entries']:
                entry['supplied_entries'].append(original)
    names=[entry['name'] for entry in entries.values()]
    if not names or len(names)>12 or any(not re.fullmatch(r"[\w '\-()./+]+",n) or len(n)>100 for n in names):
        raise ValueError('Enter 1–12 medicine names, one per line or separated by commas. Review names and strengths separately.')
    return list(entries.values())

def medicines(text):
    return [entry['name'] for entry in medicine_entries(text)]

def reference_label(*records):
    """Prefer current evidence over stale fallback, retaining provider order on ties."""
    available=[record for record in records if record]
    rank={'live':0,'cached_under_24_hours':1,'stale_source_unavailable':2}
    return min(available,key=lambda r:rank.get(r.get('freshness'),3)) if available else None

def local_label(name):
    if name.casefold() not in ('metformin','metformin hydrochloride'): return None
    root=ET.parse(ROOT/'data/metformin_label.xml').getroot()
    ns={'s':'urn:hl7-org:v3'}
    sections={}
    for section in root.findall('.//s:section',ns):
        title=section.find('s:title',ns); body=section.find('s:text',ns)
        if title is not None and body is not None:
            heading=' '.join(''.join(title.itertext()).split())
            sections[heading]=' '.join(' '.join(body.itertext()).split())
    return {'name':name,'status':'label_found','source':'Bundled SPL label (offline snapshot)', 'url':'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid='+root.find('s:setId',ns).get('root'), 'label_date':root.find('s:effectiveTime',ns).get('value'), 'sections':sections}

def label(name):
    evidence=sources.enrich(name)
    primary=reference_label(evidence['dailymed'],evidence['openfda']) or local_label(name)
    if primary is None:
        primary={'name':name,'status':'unverified','reason':'No exact reference label found, or sources unavailable. Confirm brand, ingredients and formulation.', 'label_date':None,'sections':{}}
    else:
        primary=dict(primary)
        if 'retrieved_at' not in primary:
            primary.update(retrieved_at=None, freshness='bundled_snapshot_not_revalidated',content_sha256=sources.digest(primary['sections']))
        primary['lookup_note']='Reference label only. Verify actual strength, formulation, manufacturer and all active ingredients.'
    primary['identity']=evidence['rxnorm']
    primary['indian_mapping']=evidence['indian_mapping']
    primary['source_records']=[{k:v for k,v in record.items() if k!='sections'} for record in (evidence['dailymed'],evidence['openfda']) if record]
    mapping=evidence['indian_mapping']
    primary['ingredient_references']=[]
    if mapping.get('status')=='reviewed_mapping' and mapping.get('freshness')=='within_review_window':
        for ingredient in mapping['ingredients']:
            reference=reference_label(sources.dailymed(ingredient),sources.openfda(ingredient))
            if reference:
                primary['ingredient_references'].append(reference)
    return primary

def translate(text, language):
    # Translation is an explicit external request, enabled by the user in the UI.
    pieces=[]
    for offset in range(0,len(text),2500):
        r=requests.get('https://translate.googleapis.com/translate_a/single',params={'client':'gtx','sl':'en','tl':language,'dt':'t','q':text[offset:offset+2500]},timeout=15)
        r.raise_for_status()
        pieces.append(''.join(s[0] for s in r.json()[0] if s[0]))
    return ''.join(pieces)

def translate_sections(result,language,translation):
    result['translation_status']='original_english'
    if language!='en' and translation:
        if sum(len(v) for v in result['sections'].values()) > 60000:
            result['translation_status']='label_too_long_original_shown'
            return
        try:
            original=result['sections']
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                values=list(pool.map(lambda v:translate(v,language), original.values()))
            result['translated_sections']=dict(zip(original,values))
            result['translation_status']='machine_translated_verify_against_original'
        except (requests.RequestException, ValueError, TypeError, IndexError):
            result['translation_status']='unavailable_original_shown'
    elif language!='en':result['translation_status']='not_requested_original_shown'

def analyze(text,language='en',translation=False,confirmed_matches=None):
    if language not in LANGUAGES: raise ValueError('Unsupported language.')
    entries=medicine_entries(text)
    confirmed_matches = confirmed_matches or {}
    names=[confirmed_matches.get(entry['name'], {}).get('lookup_name', entry['name']) for entry in entries]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(label,names))
    for result,entry in zip(results,entries):
        result['supplied_entries']=entry['supplied_entries']
        if entry['name'] in confirmed_matches:
            result['ambiguity_review'] = confirmed_matches[entry['name']]
    pairs=[{'medicines':[a,b],'status':'unverified','reason':'Label text alone does not establish a complete pairwise interaction check.'} for i,a in enumerate(names) for b in names[i+1:]]
    for pair in pairs:
        evidence=[]
        for result in results:
            if result['name'] not in pair['medicines']: continue
            other=next(n for n in pair['medicines'] if n!=result['name'])
            for heading, passage in result['sections'].items():
                if 'interaction' not in heading.casefold(): continue
                if re.search(r'(?<!\w)'+re.escape(other)+r'(?!\w)',passage,re.I):
                    evidence.append({'label':result['name'],'section':heading,'url':result.get('url')})
        pair['label_mentions']=evidence
        if evidence:
            pair['reason']='The other medicine is mentioned in an interaction section. Review the linked label; clinical significance and completeness remain unverified.'
    checks={PAIR_POOL.submit(sources.drugbank_pair,*pair['medicines']):pair for pair in pairs}
    if checks:
        done,pending=concurrent.futures.wait(checks,timeout=PAIR_TIMEOUT)
        for future in done:
            try:
                checks[future]['provider_check']=future.result()
            except Exception:
                checks[future]['provider_check']=unverified_check('Provider check failed. Review this pair manually.')
        for future in pending:
            future.cancel()
            checks[future]['provider_check']=unverified_check('Provider time budget exceeded. This pair was not fully checked.')
    for result in results:
        translate_sections(result,language,translation)
        for reference in result.get('ingredient_references',[]):
            translate_sections(reference,language,translation)
    for pair in pairs:
        for finding in pair['provider_check'].get('interactions',[]):
            view={'sections':{k:finding[k] for k in ('description','extended_description','management') if finding.get(k)}}
            translate_sections(view,language,translation)
            finding['translation_status']=view['translation_status']
            finding['translated_details']=view.get('translated_sections',{})
    return {'status':'verification_incomplete','safe':False,'notice':NOTICE[language], 'language':language,'generated_at':dt.datetime.now(dt.timezone.utc).isoformat(),'medicines':results,'pairs':pairs,'data_sources':sources.source_status()}

def unverified_check(reason):
    return {'status':'unverified','source':'DrugBank','url':sources.DOCS['DrugBank'],'interactions':[],'reason':reason}

def ocr(data):
    if not data or len(data)>8*1024*1024: raise InputError('Upload an image under 8 MB.')
    if not (data.startswith(b'\x89PNG\r\n\x1a\n') or data.startswith(b'\xff\xd8')): raise InputError('Use a PNG or JPEG image.')
    with tempfile.TemporaryDirectory(dir=ROOT/'analysis') as temp:
        path=Path(temp)/'upload';path.write_bytes(data)
        p=subprocess.run(['tesseract',str(path),'stdout','--psm','6'],capture_output=True,timeout=35)
        if p.returncode: raise InputError('OCR could not read this image. Upload a clearer image or enter medicine names manually.')
        text=p.stdout.decode().strip()
        if not text: raise InputError('No readable text. Try a sharper image or enter names manually.')
        return {'text':text,'confirmation_required':True}

if __name__ == '__main__':
    from server import main
    main()
