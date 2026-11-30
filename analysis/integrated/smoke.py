import requests
BASE='http://127.0.0.1:8765'
r=requests.get(BASE+'/health');assert r.json()['status']=='ok'; print('Health: OK')
r=requests.get(BASE);assert 'dawaaisathi' in r.text.lower();print('Interface: OK')
r=requests.post(BASE+'/api/analyze',json={'text':'metformin','confirmed':False});assert r.status_code==400;print('Confirmation gate: OK')
r=requests.post(BASE+'/api/analyze',json={'text':'metformin, utterlyunknownmedicine','confirmed':True},timeout=65);r.raise_for_status();d=r.json();assert not d['safe'];assert d['medicines'][1]['status']=='unverified';assert d['medicines'][0]['label_date'];print('Live report:',[(m['name'],m['status'],m.get('source')) for m in d['medicines']])
for lang in ('ml','hi','ta'):
    r=requests.get('https://translate.googleapis.com/translate_a/single',params={'client':'gtx','sl':'en','tl':lang,'dt':'t','q':'Warnings and precautions'},timeout=20);r.raise_for_status();assert r.json()[0][0][0];print('Translation '+lang+': OK')

from pathlib import Path
r=requests.post(BASE+'/api/ocr',data=Path(__file__).with_name('ocr_fixture.png').read_bytes(),timeout=40)
r.raise_for_status();assert 'METFORMIN' in r.json()['text'].upper();assert r.json()['confirmation_required'];print('HTTP image upload + OCR: OK')
