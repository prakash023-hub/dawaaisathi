import unittest
from unittest.mock import patch,Mock
import app
import threading

class Tests(unittest.TestCase):
    def test_formulations_and_original_strengths_survive(self):
        self.assertEqual(app.medicines('Metformin 500 mg XR\nMetformin 500 mg immediate release'),
                         ['Metformin XR','Metformin immediate release'])
        with patch('app.label',side_effect=lambda n:{'name':n,'sections':{}}):
            result=app.analyze('Metformin 500 mg XR\nMetformin 750 mg XR')
        self.assertEqual(result['medicines'][0]['supplied_entries'],
                         ['Metformin 500 mg XR','Metformin 750 mg XR'])
        self.assertEqual(result['medicines'][0]['name'],'Metformin XR')

    def test_fresh_fda_beats_stale_dailymed(self):
        stale={'name':'A','sections':{},'source':'DailyMed','freshness':'stale_source_unavailable','retrieved_at':'2020-01-01T00:00:00+00:00'}
        fresh=dict(stale,source='openFDA',freshness='live')
        evidence={'dailymed':stale,'openfda':fresh,'rxnorm':{},'indian_mapping':{}}
        with patch('sources.enrich',return_value=evidence):
            self.assertEqual(app.label('A')['source'],'openFDA')
        self.assertEqual(app.reference_label(dict(stale,freshness='live'),fresh)['source'],'DailyMed')

    def test_pair_budget_preserves_every_pair_and_bounds_workers(self):
        release=threading.Event()
        lock=threading.Lock()
        active=0
        maximum=0
        def slow(*args):
            nonlocal active,maximum
            with lock:
                active+=1;maximum=max(maximum,active)
            try:
                release.wait(2)
                return {'interactions':[]}
            finally:
                with lock:active-=1
        try:
            with patch('app.label',side_effect=lambda n:{'name':n,'sections':{}}),patch('sources.drugbank_pair',side_effect=slow),patch('app.PAIR_TIMEOUT',0.05):
                result=app.analyze(','.join('Fixture'+chr(65+i) for i in range(12)))
            self.assertEqual(len(result['pairs']),66)
            self.assertTrue(all(p['provider_check']['status']=='unverified' for p in result['pairs']))
            self.assertTrue(all('time budget' in p['provider_check']['reason'] for p in result['pairs']))
            self.assertLessEqual(maximum,4)
        finally:
            release.set()

    def test_extract_retains_unknown_and_deduplicates(self):
        self.assertEqual(app.medicines('Tab. Metformin 500 mg\nMysteryDrug 10 mg, metformin'),['Metformin','MysteryDrug'])
    def test_invalid_input(self):
        for text in ('',None,'<script>',','.join('drug'+chr(65+i) for i in range(13))):
            with self.assertRaises(ValueError):app.medicines(text)
    def test_combination_after_strength_is_not_silently_discarded(self):
        with self.assertRaises(ValueError):app.medicines('MedicineA 5 mg + MedicineB 10 mg')
        self.assertEqual(app.medicines('MedicineA + MedicineB 5 mg'),['MedicineA + MedicineB'])
    def test_unknown_never_safe(self):
        with patch('app.label',return_value={'name':'unknown','status':'unverified','sections':{}}):
            r=app.analyze('unknown')
        self.assertFalse(r['safe']);self.assertEqual(r['status'],'verification_incomplete')
    def test_pairs_always_accounted_for(self):
        with patch('app.label',side_effect=lambda n:{'name':n,'sections':{}}):r=app.analyze('A,B,C')
        self.assertEqual(len(r['pairs']),3)
        self.assertTrue(all(p['status']=='unverified' for p in r['pairs']))
    def test_outage_preserves_unknown_and_local_provenance(self):
        with patch('app.requests.get',side_effect=app.requests.ConnectionError):
            self.assertEqual(app.label('invented')['status'],'unverified')
            m=app.label('metformin')
        self.assertIn('dailymed',m['url']);self.assertEqual(m['label_date'],'20261109');self.assertTrue(m['sections'])
    def test_translation_failure_keeps_original(self):
        with patch('app.label',return_value={'sections':{'warnings':'Original'}}),patch('app.translate',side_effect=app.requests.ConnectionError):
            r=app.analyze('A','ml',True)
        self.assertEqual(r['medicines'][0]['sections']['warnings'],'Original')
        self.assertEqual(r['medicines'][0]['translation_status'],'unavailable_original_shown')
    def test_interaction_mentions_are_evidence_not_clearance(self):
        def lookup(n):
            return {'name':n,'sections':{'drug_interactions':'Avoid aspirin with this medicine.'},'url':'https://example.org'}
        with patch('app.label',side_effect=lookup):r=app.analyze('warfarin, aspirin')
        self.assertTrue(r['pairs'][0]['label_mentions'])
        self.assertEqual(r['pairs'][0]['status'],'unverified')
        self.assertFalse(r['safe'])
    def test_four_languages(self):
        for language in app.LANGUAGES:
            with patch('app.label',return_value={'sections':{'warnings':'Original'}}),patch('app.translate',return_value='Translated'):
                r=app.analyze('A',language,True)
            self.assertEqual(r['notice'],app.NOTICE[language]);self.assertFalse(r['safe'])
    def test_reject_non_image(self):
        with self.assertRaises(ValueError):app.ocr(b'not an image')
    def test_exact_identity_rejects_wrong_product(self):
        response=Mock();response.json.return_value={'results':[{'openfda':{'generic_name':['other']}}]}
        with patch('app.requests.get',return_value=response):self.assertEqual(app.label('test')['status'],'unverified')

if __name__=='__main__': unittest.main()
