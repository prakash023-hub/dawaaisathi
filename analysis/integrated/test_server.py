import io
import json
import unittest
from unittest.mock import patch

import app
import server
import sources


class ServerTests(unittest.TestCase):
    def test_unreadable_image_has_image_specific_error(self):
        from unittest.mock import Mock
        with patch('app.subprocess.run',return_value=Mock(returncode=1)):
            result=self.call('/api/ocr',body=b'\x89PNG\r\n\x1a\nbad')
        self.assertEqual(result['status'],400)
        message=json.loads(result['body'])['error']
        self.assertIn('clearer image',message)
        self.assertNotIn('choose a supported language',message)

    def setUp(self):
        server.RECENT.clear()

    def call(self, path='/api/analyze', body=b'{"text":"A","confirmed":true}', **changes):
        env = {'REQUEST_METHOD': 'POST', 'PATH_INFO': path, 'HTTP_HOST': '127.0.0.1:8765',
               'CONTENT_TYPE': 'application/json', 'CONTENT_LENGTH': str(len(body)),
               'REMOTE_ADDR': 'test', 'wsgi.input': io.BytesIO(body)}
        env.update(changes)
        captured = {}
        def start(status, headers):
            captured.update(status=int(status.split()[0]), headers=dict(headers))
        captured['body'] = b''.join(server.application(env, start))
        return captured

    def test_host_and_origin_rejected_before_analysis(self):
        with patch('app.analyze') as analyze:
            self.assertEqual(self.call(HTTP_HOST='evil.example')['status'], 400)
            self.assertEqual(self.call(HTTP_ORIGIN='https://evil.example')['status'], 403)
            self.assertEqual(self.call(HTTP_SEC_FETCH_SITE='cross-site')['status'], 403)
        analyze.assert_not_called()

    def test_confirmation_and_media_type_enforced(self):
        with patch('app.analyze') as analyze:
            self.assertEqual(self.call(body=b'{"confirmed":false}')['status'], 400)
            self.assertEqual(self.call(CONTENT_TYPE='text/plain')['status'], 415)
            self.assertEqual(self.call(body=b'[]')['status'], 400)
            self.assertEqual(self.call(body=b'{"confirmed":true,"translation":"false"}')['status'], 400)
        analyze.assert_not_called()

    def test_size_and_short_reads_rejected(self):
        self.assertEqual(self.call(CONTENT_LENGTH='32769')['status'], 413)
        self.assertEqual(self.call(CONTENT_LENGTH='invalid')['status'], 400)
        self.assertEqual(self.call(CONTENT_LENGTH='100')['status'], 400)

    def test_busy_rejected_and_slots_released_after_errors(self):
        server.SLOTS.acquire(); server.SLOTS.acquire()
        try:
            self.assertEqual(self.call()['status'], 503)
        finally:
            server.SLOTS.release(); server.SLOTS.release()
        with patch('app.analyze', side_effect=RuntimeError('secret patient text')):
            result = self.call()
        self.assertEqual(result['status'], 500)
        self.assertNotIn(b'secret', result['body'])
        with patch('app.analyze', return_value={'status': 'fixture'}):
            self.assertEqual(self.call()['status'], 200)

    def test_rate_limit_has_retry_header(self):
        with patch('app.analyze', return_value={}):
            for _ in range(20):
                self.assertEqual(self.call()['status'], 200)
            result = self.call()
        self.assertEqual(result['status'], 429)
        self.assertEqual(result['headers']['Retry-After'], '60')

    def test_headers_csp_and_health(self):
        result = self.call('/health', REQUEST_METHOD='GET')
        self.assertEqual(result['status'], 200)
        self.assertEqual(result['headers']['Cache-Control'], 'no-store')
        self.assertIn("script-src 'sha256-", result['headers']['Content-Security-Policy'])
        self.assertEqual(result['headers']['X-Frame-Options'], 'DENY')
        self.assertEqual(self.call('/.env', REQUEST_METHOD='GET')['status'], 404)
        with patch('server.shutil.which', return_value=None):
            self.assertEqual(self.call('/ready', REQUEST_METHOD='GET')['status'], 503)

    def test_combination_spl_not_selected_by_one_ingredient(self):
        fixture = b'''<document xmlns="urn:hl7-org:v3"><setId root="00000000-0000-0000-0000-000000000000"/>
          <manufacturedProduct><name>FixtureCombo</name>
          <ingredient classCode="ACTIB"><ingredientSubstance><name>FixtureA</name></ingredientSubstance></ingredient>
          <ingredient classCode="ACTIB"><ingredientSubstance><name>FixtureB</name></ingredientSubstance></ingredient>
          </manufacturedProduct><section><title>Warnings</title><text>Synthetic test only</text></section></document>'''
        self.assertIsNone(sources.parse_spl(fixture, 'FixtureA'))
        self.assertIsNotNone(sources.parse_spl(fixture, 'FixtureCombo'))

    def test_long_translation_preserves_original_without_external_call(self):
        record = {'sections': {'warnings': 'x' * 60001}}
        with patch('app.translate') as translate:
            app.translate_sections(record, 'ml', True)
        translate.assert_not_called()
        self.assertEqual(record['translation_status'], 'label_too_long_original_shown')
        self.assertEqual(len(record['sections']['warnings']), 60001)


if __name__ == '__main__':
    unittest.main()
