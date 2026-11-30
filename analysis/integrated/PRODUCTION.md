# Operating the local evidence review app

This release hardens the software for local evidence review. Clinical readiness is not established.

## Run and verify

Install the pinned requirements and Tesseract as described in README.md. From the project root:

```sh
.venv/bin/python -m unittest discover -s analysis/integrated -v
.venv/bin/python analysis/integrated/ocr_smoke.py
.venv/bin/python analysis/integrated/server.py
```

In another terminal:

```sh
.venv/bin/python analysis/integrated/smoke.py
.venv/bin/python analysis/integrated/source_smoke.py
```

Use synthetic medicine inputs for operational checks. Source checks require network access. A label-found result may use the explicitly marked bundled snapshot or stale cache. Health and readiness endpoints do not establish provider availability, label freshness, or clinical readiness.

## Process and privacy

Run one process as an unprivileged OS user. For an unattended installation, configure an OS service supervisor with automatic restart and periodic health checks. Keep the application on `127.0.0.1:8765`; public access is not configured. Keep the source read-only to the service except for `analysis/` temporary OCR files and `analysis/integrated/store/` public evidence and reviewed imports. Restrict `.env` to the service user; use environment-injected secrets in managed deployments.

OCR image files exist temporarily under `analysis` and are removed when the OCR operation exits. A process crash can leave an abandoned temporary directory; inspect and remove these under the organization's retention policy. Waitress input buffering stays in memory for accepted image requests. OS swap, crash dumps, browser downloads, and print files are outside the application's deletion guarantee. Do not enter patient identifiers.

Requests are limited to 8 MB for OCR and 32 KB for analysis. Two expensive requests can run concurrently. Additional work receives a retryable busy response. The in-memory rate limiter is per process and client address. A proxy can cause users to share one address and rate limit.

## Before exposure to other users

An internet deployment still needs an identified host, authenticated access, TLS, retention rules, backup permissions, provider usage review, dependency vulnerability scanning, load testing, and operational monitoring. Configure explicit allowed hosts and origins for that deployment. The current app intentionally accepts only local origins. No public deployment or authentication service was created.

Before clinical use, validate OCR and medicine identification against permissioned real cases, review product/formulation matching, and obtain independent clinical review. Indian brands require reviewed catalog records. Licensed interactions require credentials and reviewed ingredient identifiers. Absent findings never establish safety. Patient-specific doses, conditions, pregnancy, allergies, food, and supplements are not comprehensively assessed.

## Provider contracts

DailyMed is queried by drug name and structured SPL identity is checked before returning a reference. A single ingredient cannot match a combination solely by membership. Exact product names can match combination labels. One reference does not resolve all manufacturers, routes, or strengths.

DailyMed API: https://dailymed.nlm.nih.gov/dailymed/webservices-help/v2/spls_api.cfm

openFDA labels are exact-name checked and expose source dates and provenance. FDA states that openFDA must not be relied on for medical-care decisions: https://open.fda.gov/apis/drug/label/

Waitress limits: https://docs.pylonsproject.org/projects/waitress/en/stable/arguments.html

## Rollback

Stop the process, restore a verified source archive and its pinned dependencies, and rerun automated and local smoke checks before restart. Preserve or remove imported data according to its permissions. Keep populated `.env`, runtime stores, caches, and real evaluation cases out of release archives.
