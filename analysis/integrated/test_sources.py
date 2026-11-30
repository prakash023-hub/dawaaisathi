import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import app
import data_tools
import sources


class SourcesTests(unittest.TestCase):
    def test_malformed_catalog_is_unavailable_not_a_crash(self):
        for records in ([{}],[{'brand':'Broken','review_due':'not-a-date'}],[None]):
            sources.atomic_json(self.root/'indian_catalog.json',{'records':records})
            self.assertEqual(sources.catalog()['status'],'invalid_catalog')
            self.assertEqual(sources.indian_mapping('Broken')['status'],'unavailable')
            self.assertEqual(sources.source_status()['indian_catalog']['record_count'],0)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=app.ROOT/'analysis')
        self.root = Path(self.temp.name)
        self.storage = patch.object(sources, 'STORE', self.root)
        self.storage.start()
        self.env = patch.dict('os.environ', {'DRUGBANK_API_KEY': ''})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.storage.stop()
        self.temp.cleanup()

    def mapping(self, brand='SyntheticBrand', ingredient='SyntheticIngredient', identifier='DB00001'):
        today = sources.now().date()
        return {'brand': brand, 'ingredients': [ingredient], 'strength': 'TEST ONLY', 'form': 'TEST ONLY',
                'route': 'TEST ONLY', 'manufacturer': 'Synthetic fixture', 'country': 'IN',
                'source_url': 'https://example.org/fixture', 'source_version': 'synthetic-v1',
                'license': 'synthetic test only', 'reviewer_id': 'test-reviewer',
                'reviewed_at': today.isoformat(), 'review_due': (today+dt.timedelta(days=30)).isoformat(),
                'review_status': 'pharmacist_reviewed', 'drugbank_ids': [identifier]}

    def install(self, records):
        data_tools.validate_catalog(records)
        sources.atomic_json(self.root/'indian_catalog.json', {'records': records, 'status': 'imported'})

    def case(self, identifier='case-one', split='test', group='group-one'):
        record = {k: v for k, v in self.mapping().items() if k in (
            'source_url', 'source_version', 'license', 'reviewer_id', 'reviewed_at', 'review_due', 'review_status')}
        return dict(record, case_id=identifier, document_group_id=group, split=split, deidentified=True,
                    permission_basis='Synthetic fixture; no patient data', text='SyntheticIngredient 5 mg',
                    expected_medicines=['SyntheticIngredient'], expected_interactions=[], language='en')

    def test_empty_sources_do_not_claim_coverage(self):
        status = sources.source_status()
        self.assertEqual(status['drugbank']['status'], 'requires_licensed_api_key')
        self.assertEqual(status['indian_catalog']['record_count'], 0)
        self.assertEqual(status['evaluation_data']['record_count'], 0)
        self.assertEqual(sources.drugbank_pair('A', 'B')['status'], 'unverified')

    def test_cache_freshness_preserves_provenance(self):
        with patch('sources.now', return_value=dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)):
            original = sources.cached('test', 'name', lambda: {'sections': {'warnings': 'Evidence'}})
            fresh = sources.cached('test', 'name', lambda: self.fail('Should use fresh cache'))
        self.assertEqual(fresh['freshness'], 'cached_under_24_hours')
        def outage():
            raise sources.requests.ConnectionError()
        with patch('sources.now', return_value=dt.datetime(2026, 1, 4, tzinfo=dt.timezone.utc)):
            stale = sources.cached('test', 'name', outage)
        self.assertEqual(stale['freshness'], 'stale_source_unavailable')
        self.assertEqual(stale['content_sha256'], original['content_sha256'])
        self.assertEqual(stale['retrieved_at'], original['retrieved_at'])

    def test_failed_lookup_not_cached_as_success(self):
        self.assertIsNone(sources.cached('test', 'unknown', lambda: None))
        self.assertFalse(list(self.root.glob('cache/*')))

    def test_rxnorm_exact_query_keeps_ambiguity(self):
        def fetch(url, params=None, headers=None):
            if url.endswith('rxcui.json'):
                self.assertEqual(params['search'], 0)
                return {'idGroup': {'rxnormId': ['1', '2']}}
            return {'properties': {'rxcui': url.split('/')[-2], 'name': 'Synthetic', 'tty': 'IN'}}
        with patch('sources.fetch_json', side_effect=fetch):
            result = sources.rxnorm('Synthetic')
        self.assertEqual(result['status'], 'ambiguous')

    def test_rxnorm_miss_never_uses_fuzzy_substitution(self):
        with patch('sources.fetch_json', return_value={'idGroup': {}}) as get:
            result = sources.rxnorm('unknown')
        self.assertEqual(get.call_count, 1)
        self.assertEqual(result['status'], 'unverified')

    def test_spl_checks_identity_and_rejects_entities(self):
        xml = (app.ROOT/'data/metformin_label.xml').read_bytes()
        self.assertIsNone(sources.parse_spl(xml, 'syntheticunknown'))
        with self.assertRaises(ValueError):
            sources.parse_spl(b'<!DOCTYPE hi><document/>', 'A')
        result = sources.parse_spl(xml, 'metformin hydrochloride')
        self.assertIsNotNone(result)
        self.assertEqual(result['label_date'], '20261109')

    def test_catalog_requires_review_and_license(self):
        record = self.mapping()
        record.pop('license')
        with self.assertRaises(ValueError):
            data_tools.validate_catalog([record])
        record = self.mapping()
        record['review_status'] = 'unreviewed'
        with self.assertRaises(ValueError):
            data_tools.validate_catalog([record])

    def test_brand_with_multiple_formulations_is_ambiguous(self):
        a, b = self.mapping(), self.mapping()
        b['strength'] = 'SECOND TEST FORMULATION'
        self.install([a, b])
        self.assertEqual(sources.indian_mapping(a['brand'])['status'], 'ambiguous')

    def test_expired_mapping_never_sent_to_provider(self):
        record = self.mapping()
        record.update(reviewed_at='2020-01-01', review_due='2020-02-01')
        self.install([record, self.mapping('Other', 'OtherIngredient', 'DB00002')])
        with patch.dict('os.environ', {'DRUGBANK_API_KEY': 'test-only'}), patch('sources.fetch_json') as get:
            result = sources.drugbank_pair('SyntheticBrand', 'Other')
        get.assert_not_called()
        self.assertEqual(result['status'], 'unverified')

    def test_provider_uses_reviewed_ids_empty_never_means_safe(self):
        self.install([self.mapping(), self.mapping('Other', 'OtherIngredient', 'DB00002')])
        with patch.dict('os.environ', {'DRUGBANK_API_KEY': 'test-only'}), patch(
                'sources.fetch_json', return_value={'interactions': [], 'total_results': 0}) as get:
            result = sources.drugbank_pair('SyntheticBrand', 'Other')
        self.assertEqual(get.call_args.args[1]['drugbank_id'], 'DB00001,DB00002')
        self.assertEqual(get.call_args.args[2]['Authorization'], 'test-only')
        self.assertEqual(result['status'], 'no_returned_alert_unverified')
        self.assertNotIn('Authorization', json.dumps(result))

    def test_provider_wrong_ids_and_failure_stay_unverified(self):
        self.install([self.mapping(), self.mapping('Other', 'OtherIngredient', 'DB00002')])
        with patch.dict('os.environ', {'DRUGBANK_API_KEY': 'test-only'}):
            with patch('sources.fetch_json', return_value={'interactions': [{'ingredient': {'drugbank_id': 'DB99999'}, 'description': 'wrong'}]}):
                self.assertEqual(sources.drugbank_pair('SyntheticBrand', 'Other')['status'], 'unverified')
            with patch('sources.fetch_json', side_effect=sources.requests.HTTPError):
                self.assertEqual(sources.drugbank_pair('SyntheticBrand', 'Other')['status'], 'unverified')

    def test_findings_preserve_severity_and_incomplete_pagination(self):
        self.install([self.mapping(), self.mapping('Other', 'OtherIngredient', 'DB00002')])
        item = {'ingredient': {'drugbank_id': 'DB00001'}, 'affected_ingredient': {'drugbank_id': 'DB00002'},
                'description': 'Synthetic fixture', 'severity': 'major', 'management': 'Synthetic guidance', 'evidence_level': 'level_1'}
        with patch.dict('os.environ', {'DRUGBANK_API_KEY': 'test-only'}), patch(
                'sources.fetch_json', return_value={'interactions': [item], 'total_results': 2}):
            result = sources.drugbank_pair('SyntheticBrand', 'Other')
        self.assertEqual(result['status'], 'interaction_reported')
        self.assertFalse(result['pagination_complete'])
        self.assertEqual(result['interactions'][0]['severity'], 'major')

    def test_evaluation_rejects_identifiers_and_split_leakage(self):
        record = self.case()
        record['text'] = 'Patient: someone'
        with self.assertRaises(ValueError):
            data_tools.validate_evaluation([record])
        record = self.case()
        record['deidentified'] = False
        with self.assertRaises(ValueError):
            data_tools.validate_evaluation([record])
        with self.assertRaises(ValueError):
            data_tools.validate_evaluation([self.case(), self.case('case-two', 'train')])

    def test_imported_evaluation_is_explicitly_parser_only(self):
        fixture = self.root/'cases.jsonl'
        fixture.write_text(json.dumps(self.case())+'\n')
        result = data_tools.import_evaluation(fixture)
        self.assertEqual(result['record_count'], 1)
        evaluated = data_tools.evaluate()
        self.assertEqual(evaluated['exact_list_accuracy'], 1)
        self.assertEqual(evaluated['interaction_accuracy'], 'not_assessed')
        self.assertEqual(evaluated['clinical_readiness'], 'not_established')

    def test_cdsco_document_index_is_regulatory_only(self):
        parser = sources.ApprovalLinks()
        parser.feed('<a href="/unrelated.pdf">Navigation</a><table><tr><td>1</td><td>Drugs approved 2026</td><td>2026-Jan-01</td><td><a href="/opencms/system/download_file_division.jsp?num_id=abc">PDF</a><a href="https://wrong.example/evil.pdf">Ignore</a></td></tr></table>')
        self.assertEqual(len(parser.links), 1)
        self.assertTrue(parser.links[0]['url'].startswith('https://cdsco.gov.in/'))
        self.assertEqual(parser.links[0]['release_date_as_published'], '2026-Jan-01')


if __name__ == '__main__':
    unittest.main()
