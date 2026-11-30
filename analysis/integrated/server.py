"""Bounded WSGI boundary. Bind locally; expose only behind an authenticated TLS proxy."""
import hashlib
import base64
import json
import logging
import os
import shutil
import subprocess
import threading
import time
from collections import OrderedDict, deque
from http import HTTPStatus
from pathlib import Path

import app
import ambiguity

HOME = Path(__file__).resolve().parent
MAX_BODY = 8 * 1024 * 1024
SLOTS = threading.BoundedSemaphore(2)
RATE_LOCK = threading.Lock()
RECENT = OrderedDict()
ALLOWED_HOSTS = {'localhost:8765', '127.0.0.1:8765'}
LOG = logging.getLogger('medisafe')


def limited(client):
    now = time.monotonic()
    with RATE_LOCK:
        hits = RECENT.pop(client, deque())
        while hits and hits[0] <= now - 60:
            hits.popleft()
        allowed = len(hits) < 20
        if allowed:
            hits.append(now)
        RECENT[client] = hits
        if len(RECENT) > 1024:
            RECENT.popitem(last=False)
        return not allowed


def response(start, status, body, kind='application/json', extra=()):
    data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
    # Hash the actual inline script, so arbitrary inline scripts remain blocked.
    script = (HOME / 'index.html').read_text(encoding='utf-8').split('<script>', 1)[1].split('</script>', 1)[0]
    fingerprint = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    headers = [('Content-Type', kind + '; charset=utf-8'), ('Content-Length', str(len(data))),
               ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
               ('Referrer-Policy', 'no-referrer'), ('X-Frame-Options', 'DENY'),
               ('Permissions-Policy', 'camera=(self), microphone=(self), geolocation=(), language-model=(self)'),
               ('Content-Security-Policy', "default-src 'self'; script-src 'sha256-" + fingerprint +
                "' 'self' https://www.gstatic.com https://www.google.com/recaptcha/; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:; "
                "connect-src 'self' https://www.gstatic.com https://firebaseappcheck.googleapis.com "
                "https://content-firebaseappcheck.googleapis.com "
                "https://firebasevertexai.googleapis.com https://firebaseai.googleapis.com "
                "https://www.google.com/recaptcha/; frame-src https://www.google.com/recaptcha/; "
                "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")]
    start(f'{status} {HTTPStatus(status).phrase}', headers + list(extra))
    return [data]


def application(env, start):
    def send(status, body, **kwargs):
        return response(start, status, body, **kwargs)
    if env.get('HTTP_HOST', '') not in ALLOWED_HOSTS:
        return send(400, {'error': 'Unrecognized host.'})
    method, path = env.get('REQUEST_METHOD'), env.get('PATH_INFO')
    if method == 'GET':
        if path == '/':
            return send(200, (HOME / 'index.html').read_text(encoding='utf-8').encode('utf-8'), kind='text/html')
        if path == '/assets/medisafe-logo.png':
            return send(200, (HOME / 'assets/medisafe-logo.png').read_bytes(), kind='image/png')
        if path in ('/ambiguity.js', '/voice-list.js', '/guided-voice.js', '/firebase-config.js'):
            filename = HOME / path[1:]
            if filename.is_file():
                return send(200, filename.read_bytes(), kind='text/javascript')
            return send(404, {'error': 'Firebase configuration has not been added.'})
        if path == '/health':
            return send(200, {'status': 'ok', 'version': '1.1.0'})
        if path == '/ready':
            ready = shutil.which('tesseract') is not None and (app.ROOT/'data/metformin_label.xml').is_file()
            return send(200 if ready else 503, {'status': 'ready' if ready else 'degraded',
                        'ocr_available': shutil.which('tesseract') is not None,
                        'clinical_readiness': 'not_established'})
        if path == '/api/sources':
            return send(200, app.sources.source_status())
        return send(404, {'error': 'Not found.'})
    if method != 'POST':
        return send(405, {'error': 'Method not allowed.'}, extra=[('Allow', 'GET, POST')])
    if path not in ('/api/ocr', '/api/analyze', '/api/ambiguity/candidates'):
        return send(404, {'error': 'Not found.'})
    origin = env.get('HTTP_ORIGIN')
    if (origin and origin not in ('http://127.0.0.1:8765', 'http://localhost:8765')) or env.get('HTTP_SEC_FETCH_SITE') == 'cross-site':
        return send(403, {'error': 'Origin rejected.'})
    if limited(env.get('REMOTE_ADDR', 'unknown')):
        return send(429, {'error': 'Too many requests. Wait one minute and retry.'}, extra=[('Retry-After', '60')])
    try:
        size = int(env.get('CONTENT_LENGTH') or 0)
    except ValueError:
        return send(400, {'error': 'Invalid request length.'})
    limit = MAX_BODY if path == '/api/ocr' else 32768
    if size < 1 or size > limit:
        return send(413, {'error': 'Request too large or empty.'})
    if path != '/api/ocr' and env.get('CONTENT_TYPE', '').split(';')[0].strip() != 'application/json':
        return send(415, {'error': 'Use application/json.'})
    if not SLOTS.acquire(blocking=False):
        return send(503, {'error': 'The app is busy. Retry shortly.'}, extra=[('Retry-After', '5')])
    try:
        body = env['wsgi.input'].read(size)
        if len(body) != size:
            return send(400, {'error': 'Incomplete request.'})
        if path == '/api/ocr':
            return send(200, app.ocr(body))
        data = json.loads(body)
        if path == '/api/ambiguity/candidates':
            if not isinstance(data, dict):
                raise ValueError('Invalid input.')
            return send(200, ambiguity.candidates(data.get('text'), data.get('fictional_no_identifiers')))
        if not isinstance(data, dict) or data.get('confirmed') is not True:
            raise ValueError('Confirm the medicine list before analysis.')
        if not isinstance(data.get('translation', False), bool):
            raise ValueError('Translation consent must be true or false.')
        reviews = data.get('ambiguity_reviews', [])
        if reviews:
            matches = ambiguity.confirmed_matches(data.get('text'), reviews)
            return send(200, app.analyze(data.get('text'), data.get('language', 'en'),
                                       data.get('translation', False), confirmed_matches=matches))
        if not isinstance(reviews, list):
            raise ValueError('Invalid ambiguity reviews.')
        return send(200, app.analyze(data.get('text'), data.get('language', 'en'), data.get('translation', False)))
    except app.InputError as error:
        return send(400, {'error': str(error)})
    except (ValueError, TypeError):
        return send(400, {'error': 'Invalid input. Confirm 1–12 medicine names, check combinations, and choose a supported language.'})
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return send(503, {'error': 'OCR unavailable. Enter medicine names manually.'})
    except Exception as error:
        # Exception messages can contain prescription text or credentials. Log only the class.
        LOG.error('Request failed: %s', type(error).__name__)
        return send(500, {'error': 'Analysis unavailable. Safety has not been established.'})
    finally:
        SLOTS.release()


def main():
    from waitress import serve
    logging.basicConfig(level=logging.WARNING)
    print('DawaaiSathi: http://127.0.0.1:8765', flush=True)
    serve(application, host='0.0.0.0' if os.environ.get('MEDISAFE_CONTAINER') == '1' else '127.0.0.1', port=8765, threads=4, connection_limit=32,
          channel_timeout=45, max_request_header_size=16384, max_request_body_size=MAX_BODY,
          inbuf_overflow=MAX_BODY + 1, outbuf_overflow=16 * 1024 * 1024,
          expose_tracebacks=False, clear_untrusted_proxy_headers=True)


if __name__ == '__main__':
    main()
