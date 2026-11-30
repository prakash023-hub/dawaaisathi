# DawaaiSathi: Medicine List and Evidence Review

Current submission status: source/display changes only. No microphone, Firebase,
Chrome flag, cloud, read-aloud, fresh-checkout or Docker run is verified for this
revision. Follow MANUAL-CHECKS.md and obtain entrant-confirmed evidence. Historical
agent-recorded observations below must not be used as current submission claims.
The entrant confirmed no Wispr Flow use and no authority to license either complete
project. Rights approval and any required Wispr use are unresolved blockers.
The root README has macOS, Windows and Docker run instructions.

The BuildHybridAI extension adds opt-in prescription ambiguity review to the existing
PharmaLabel-AI local application. The existing OCR, reviewer confirmation, exact
identity lookups, label retrieval, translations, evidence display and export remain
the main workflow.

## Combined voice-list workflow

Open the DawaaiSathi section at the top of the same local app. Select a field and
language, accept the speech-provider notice, then speak or type one medicine's
name, reported strength/formulation and package instructions. Read back or inspect
the fields, correct them, explicitly confirm the transcription, and add the entry.
Unknown fields remain flagged. Download the pharmacist note or use the optional
handoff: only checked names and strengths copy to an empty MediSafe workspace.
Instructions/audio are excluded; no AI or lookup starts automatically.

Speech recognition/read-aloud may use external browser/voice services; Firebase
on-device inference does not make speech local. Native speech-language availability
varies. Use fictional input only. Tamil/Hindi/Malayalam voice settings do not
translate field labels or guarantee accurate medicine transcription. RxNorm review
currently requires pharmacist-checked Latin-script medicine names. The supplied
MVP used browser recognition, not a Wispr SDK; Wispr Flow can dictate into fields.
The original source is retained in `voice-original/` for provenance; run the combined
app with this README's Python entry point. See `submission/COMBINED-APP.txt` for
source, privacy, cross-event eligibility and remaining verification boundaries.

## Historical agent-recorded observations (not entrant-confirmed for this revision)

The current reviewed build returned actual `ON_DEVICE` / `on_device` in desktop
Chrome for fictional `metfornin`. Simulated reviewer confirmations produced a
bundled-snapshot evidence report; its actual downloaded JSON was read and checked.
A separate consent-enabled in-app browser returned actual `IN_CLOUD` / `in_cloud`
and UNRESOLVED due to insufficient formulation evidence. It offered no candidate
confirmation. Cloud execution and abstention are verified for this case; a cloud
selected-candidate export and broader accuracy remain unverified. The routes gave
different decisions, so this is not an accuracy or agreement claim.
See `submission/VERIFIED-DEMO.txt`. Earlier verification descriptions below refer
to their earlier build/check, not the current overall status.

## Guided review interface

The workspace shows three stages and a next-action message. Start fictional demo
loads one unconfirmed example. Image upload is available in an expandable section.
Review possible matches copies a single entry into the review field; multiple lines
still require choosing one fragment manually. The reviewer must inspect it and
check the no-identifiers declaration before discovery. No consent or confirmation
is automatically selected. The guide does not mark a medicine clinically safe.

Manual Chrome inspection verified the new demo button, next-action message,
single-entry transfer and unchecked confirmation gates. JavaScript syntax checks
passed. Firebase inference was not rerun for this interface-only change.

## Branded demo interface

On macOS, run `zsh analysis/integrated/launch.command` from the project root, or
open that launcher in Terminal. It resolves the project directory automatically.
If the server is already running, use its existing browser page instead.

Submission materials are in `submission/`: a Devpost draft, timed demo script,
release checklist and ten fictional review cases. All worksheet cases are marked
NOT_RUN. They are a manual review plan, not an accuracy benchmark or clinical
ground truth. Have a qualified reviewer define expected identities before using
them to assess recognition. Count rejected/no-candidate/model-unresolved outcomes
separately; never report only successful cases. No new tests were run to prepare
these materials.

Open http://127.0.0.1:8765/ while the local server is running; opening `index.html`
directly cannot run the backend. The direct-file view displays launch instructions.
The header uses the generated MediSafe logo in `assets/medisafe-logo.png`; its
generation prompt is included alongside it. The fictional-example button inserts
`metfornin` without confirming it or running the model. Uploaded images have a
browser-local preview, cleared when the input changes or the workspace is cleared.
The existing upload action still sends the image only to the local OCR server.

A manual browser check of this interface loaded the example without confirmation,
uploaded the synthetic OCR fixture, and returned `METFORMIN` with the preview
visible. This visual check did not rerun Firebase inference or verify cloud fallback.

## Ambiguity review and Firebase setup

Implementation status: a user-requested manual browser check verified candidate
discovery, SDK loading, App Check debug-token verification, and structured on-device
ranking in desktop Chrome. The fictional fragment `metfornin` yielded the supplied
candidate `rxnorm:6809` (metformin). The SDK returned `on_device`, displayed with its
enum name `ON_DEVICE`. A later manual check used simulated reviewer clicks on this
fictional example, reconfirmed the full medicine list, retrieved the marked bundled
metformin label, and verified the downloaded JSON retained the original fragment,
candidate list, AI rationale, browser-reported route, consent and confirmation
receipt time. Cloud fallback remained unchecked. This demonstration does not
establish medicine-recognition accuracy or clinical readiness. Cloud inference and
broader input coverage remain unverified. No automated test files were added or
test suite run for this feature.

### Architecture

`index.html` uses the existing local Waitress server. `app.py` still performs local
Tesseract OCR and the normal report analysis; `sources.py` retains its existing exact
RxNorm and label retrieval behavior. The optional `ambiguity.js` module calls
`POST /api/ambiguity/candidates`, implemented in `ambiguity.py`. This separate route
uses the existing RxNorm helper and reviewed catalog, with an opt-in RxNorm
approximate-term query when needed, returning at most five candidates. It retrieves
terminology only. The original fragment, including strength and formulation, is
retained. Candidates missing or conflicting with recognized supplied strengths and
formulation qualifiers are excluded conservatively. This can leave no candidates,
including when the provider has only an ingredient record. Candidate scores are
discovery hints, never confidence or safety scores.

The backend holds at most 128 candidate lists in memory. A list is valid for 15
minutes; expired lists are evicted on the next candidate-discovery request, and
all lists disappear when the process exits.
The browser sends only a reviewer-isolated fictional medicine fragment and the
minimal supplied candidate fields to Firebase. Model output is restricted to one
supplied ID or `UNRESOLVED` and a short explanation. Application code validates the
JSON, explanation length, ID membership and actual response `inferenceSource`.
Unresolved, malformed and failed responses stop at “Needs pharmacist clarification”.

A separate pharmacist checkbox and button accept a suggestion. The full medicine
list must then be reconfirmed using the existing confirmation gate. `/api/analyze`
validates the unexpired server-issued list, candidate ID, explicit confirmation,
bounded model rationale, browser-reported route and matching cloud consent before
retrieving candidate label evidence. The report and JSON export retain the original
supplied entry and confirmed candidate identity in `ambiguity_review`. This includes
`ai_review`, `candidates_considered`, `candidate_list_created_at` and
`confirmation_received_at`. The SDK route is reported by the browser; server checks
validate its structure and consent consistency, not cryptographic execution proof.
The workspace lists accepted matches with removal controls. Editing the medicine
list, re-reviewing the same fragment or changing its cloud-consent option invalidates
the affected confirmations and requires full-list confirmation again. Review expiry
uses the original candidate-list deadline, not the time the suggestion was accepted.
The reviewer can explicitly decline a suggestion using Needs pharmacist clarification.
Existing lookup behavior may retrieve an ingredient reference; it still does not establish
that a strength, route or formulation is correct. Changed or multiple original
formulations and duplicate resolved lookup names require separate review.

### Configure Firebase locally

1. Create a Firebase project and register a Web app. In Firebase AI Logic's guided
   setup, enable the Gemini Developer API backend and the required services.
2. Copy the safe configuration template next to the app:

   ```sh
   cp analysis/integrated/firebase-config.example.js analysis/integrated/firebase-config.js
   ```

3. Fill in the Firebase **Web app** configuration and the public reCAPTCHA Enterprise
   site key from your App Check registration. The configured cloud model must be
   available to your project. The example selects `gemini-3.5-flash-lite`, the current
   documented Web hybrid default. Never insert a Gemini API secret, service-account
   key or App Check debug token into this file. `firebase-config.js` is git-ignored
   and excluded from the release packager. Only this exact public browser config
   path and the ambiguity module are served; environment files remain inaccessible.
4. Leave `localAppCheckDebug = true` for this loopback-only demo. In the app, click
   **One-time AI setup**. The SDK generates an App Check debug token in the
   browser console. Register it privately under Firebase App Check → Apps → your
   Web app → Manage debug tokens. Initial loading may fail before registration;
   click Connect Firebase again afterward. Keep App Check enforcement enabled for AI Logic.
   The generated token stays in the browser, not in project files or screenshots.
5. Use desktop Chrome 139+ on compatible hardware. Enable
   `chrome://flags/#prompt-api-for-gemini-nano-multimodal-input`, restart Chrome,
   and check Chrome's current Prompt API hardware and storage requirements. The
   initial device-model download may take several minutes. SDK/model downloads
   and App Check need network access even when prompt inference is device-only.

The feature imports official Firebase CDN ES modules pinned to **13.4.0** after
One-time AI setup is pressed. Firebase documents Web hybrid support from **12.5.0**,
so the pinned version meets the documented minimum. This is documentation-based
compatibility, not proof of execution on this device. No frontend build step is
introduced. The SDK URLs and Firebase/App Check network origins have explicit CSP
allowances; device- and project-specific behavior still requires browser verification.

### Run the fictional demo

```sh
.venv/bin/python -B analysis/integrated/app.py
```

Open `http://localhost:8765` in the configured Chrome browser. Upload a **fictional**
PNG/JPEG and correct its local OCR transcription. Use **Review possible matches**
for one uncertain medicine, or use the same action on an unresolved result card.
Copy only that medicine fragment, keeping strength and formulation. Confirm the
fictional/no-identifiers declaration and click **Find supplied candidates**. The
candidate fragment must match one supplied entry in the main medicine list exactly.

Inspect the candidate list and expand **Full prompt sent to the model**. After
connecting Firebase, click **Review with on-device AI**. The click directly initializes
the device model before any prompt request. With cloud consent unchecked, the SDK
uses `ONLY_ON_DEVICE` and fails closed if unavailable. With explicit consent checked,
the SDK uses `PREFER_ON_DEVICE` and may fall back to the configured cloud model.
The consent describes the exact displayed fragment and candidate fields that may
leave the device. The UI validates `result.response.inferenceSource` against the
SDK's exported `InferenceSource` enum and displays its name (`ON_DEVICE` or
`IN_CLOUD`) together with the actual raw value (`on_device` or `in_cloud`). Missing
or unrecognized values reject the result. The requested mode never determines the
displayed route.

For a supported suggestion, compare the original fragment and candidate, check the
pharmacist confirmation, and click **Confirm candidate for label lookup**. Reconfirm
the full list and analyze using the existing button. If the output is unresolved,
stop and clarify the prescription with the pharmacist. Candidate absence, provider
outages and model errors can all leave the review unresolved. The app supplies no
fabricated candidates to make a demo succeed.

### Privacy and remaining validation

The image and full OCR document have no path into the Firebase ranking module.
Only a separately entered medication fragment is accepted, with length/format and
common-identifier checks. This is a fictional-case workflow with reviewer attestation,
not an automated de-identification guarantee: arbitrary names cannot reliably be
distinguished from medicine text. Real patient information must not be entered.
The reviewed local catalog must itself contain only permissioned product data.
Cloud consent is reset when the fragment or candidate list changes. Input changes
invalidate accepted reviews. Model explanation accuracy remains unvalidated and
always requires professional review.

Before claiming hackathon readiness, use an actual configured Firebase project and
supported Chrome device to verify App Check registration, SDK/CSP compatibility,
model initialization from a click, structured output on both routes, actual route
display, consent behavior, rejection of unknown IDs, confirmation before label
retrieval, and preservation of strength/formulation through report export.

Official references:

- [Firebase Web hybrid setup](https://firebase.google.com/docs/ai-logic/hybrid/web/get-started)
- [Hybrid modes and response inferenceSource](https://firebase.google.com/docs/ai-logic/hybrid/web/configuration-options)
- [Hybrid structured output](https://firebase.google.com/docs/ai-logic/hybrid/web/generate-structured-output)
- [Firebase JS release notes](https://firebase.google.com/support/release-notes/js)
- [App Check debug provider](https://firebase.google.com/docs/app-check/web/debug-provider)
- [RxNorm approximate candidate discovery](https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.getApproximateMatch.html)

From the project root:

```sh
.venv/bin/python analysis/integrated/app.py
```

Open http://127.0.0.1:8765. Requires Python 3.10+, the pinned packages in `requirements.txt`, and Tesseract on PATH. Both `app.py` and `server.py` start the bounded Waitress WSGI server.

## Install on a new computer

From the project root (the directory containing `data` and `analysis`):

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r analysis/integrated/requirements.txt
```

Install Tesseract with your OS package manager (`brew install tesseract` on macOS or `sudo apt install tesseract-ocr` on Ubuntu). Verify with `tesseract --version`, then run the app using the command above. Keep the terminal open while using the app. Stop it with Ctrl+C. The root `main.py` is the original XML extraction demonstration; the unified app entry point is `analysis/integrated/app.py`.

## Hardened local release

The server binds to loopback, checks Host and Origin, rejects cross-site writes, enforces content types and request sizes, limits expensive work to two simultaneous requests, and limits each client address to 20 POST requests per minute. Limits are per process and reset on restart. A content security policy permits the actual UI script by hash and blocks frames. Prescription bodies and exception messages are not logged. The browser locks input during requests and clears obsolete reports when inputs or language options change.

Reports can be downloaded as evidence JSON or printed to PDF. Downloads include medicine names and source evidence; users control their storage. Very large labels retain English evidence when the translation budget is exceeded.

`/health` checks server liveness. `/ready` checks the Tesseract executable and bundled label presence; it does not verify external providers or clinical readiness. Run `source_smoke.py` explicitly to check public providers. See `PRODUCTION.md` for deployment boundaries.

## Reliability fixes

Original medicine entries, including strengths, are retained in reports and JSON downloads. Release markers such as XR and immediate release remain in lookup names; the app does not silently substitute a plain ingredient name when the formulation has no exact match. Doses remain unassessed.

Live evidence is preferred to a fresh cache, which is preferred to a stale fallback. Both provider records remain available for inspection. The interaction phase uses a shared four-worker pool with a 45-second wait budget; unfinished checks are explicitly unverified. Already-running provider calls finish under their own network timeouts, and queued unfinished work is cancelled. This is not a deadline for label retrieval or translation.

Unreadable images receive image-specific recovery instructions. Catalog records are validated when loaded; an invalid catalog is marked unavailable and is not used for medicine mappings.

## Coverage still requiring operator inputs

The local demo works without a paid service. Clinical readiness is not established.

- DrugBank interaction queries require a licensed Clinical API key in `analysis/integrated/.env` plus reviewed ingredient identifiers. Copy `.env.example` and supply your own key. Missing configuration is shown explicitly.
- Indian brands require a permissioned, pharmacist-reviewed catalog. Use `templates/indian_catalog.json` as the schema reference and `data_tools.py import-catalog PATH` to import actual reviewed records. The template is not production evidence.
- Evaluation requires permissioned, de-identified, reviewed cases. Use `templates/evaluation_case.json` as the schema reference, save actual cases as JSONL, then use `data_tools.py import-evaluation PATH` and `data_tools.py evaluate --split test`. This evaluates the medicine-name parser only; OCR accuracy and clinical validation require separate studies.
- CDSCO indexing supplies regulatory document references, not complete brand coverage or product approval verification.

Run `.venv/bin/python analysis/integrated/data_tools.py status` to inspect the actual configuration. Imported data and public-source cache live under `analysis/integrated/store`. Preserve their permissions and licensing restrictions. Do not distribute populated `.env`, caches, or evaluation data in a source archive.

## Integrated behavior

- PharmaLabel-AI: uses the existing SPL XML as a provenance-bearing offline metformin snapshot, including its actual effective date and DailyMed set identifier. Original source files remain intact.
- Prescription Analyzer: local Tesseract OCR, editable transcription, explicit confirmation, and a shared analysis API for both input methods. Unknown names are retained. No fuzzy identity substitution.
- RxGuard: live openFDA label details, replacing its unsourced sample dosage tables and unsafe no-alert-equals-safe logic.
- Detailed label sections remain available in English. Malayalam, Hindi and Tamil reports include localized review notices and optional machine-translated label details. Translation requires the external-service checkbox; original evidence stays visible. Translation errors are explicitly identified.
- Source links and label effective dates appear per medicine. Dates unavailable from the source are shown as unavailable. A matching label is not verification of the actual dispensed formulation.
- Every supplied medicine pair is explicitly unverified. This implementation does not contain a validated clinical interaction engine. It displays the full label interaction sections for professional review and never returns a safe verdict. Missing sections are not proof of absence of risk.

## Data handling

Local-only listener. Uploaded images are temporarily stored under analysis and removed after OCR; no prescription bodies are logged or saved by the application. A process crash can leave temporary files; see the operating notes. Medicine names are sent to DailyMed, RxNorm, and openFDA. Opt-in translation sends label passages to Google's public translation endpoint, which has no availability guarantee. Do not enter patient identifiers. Text extraction removes strengths for lookup; doses and patient-specific suitability are not assessed.

## Verification

```sh
.venv/bin/python -m unittest discover -s analysis/integrated -v
.venv/bin/python analysis/integrated/ocr_smoke.py
.venv/bin/python analysis/integrated/smoke.py
```

The smoke test needs the running server and network access. OCR uses a generated synthetic image without patient data. Unit tests cover unknown medicines, outages, exact identity validation, pair coverage, all four language paths, translation failures, combination-product rejection, host/origin checks, media types, request size, rate limiting, busy responses, and error redaction. The UI requires confirmation for both input paths; the server independently enforces it.

openFDA usage and limitations: https://open.fda.gov/apis/drug/label/


## Guided voice conversation

Start guided conversation asks fixed questions for medicine name, reported strength
and package instructions. It repeats each answer and waits for a yes/no voice turn
or on-screen correction. Unknown strength/instructions remain blank and flagged;
unknown medicine identity is not guessed. Guide questions are English; recognition
and read-back request the selected speech language, without promising support.
Each microphone turn requires Answer by voice. Speech-provider consent applies.
The guide fills only the existing draft, never saves or performs lookup automatically.
Final transcription confirmation and both candidate-review gates remain explicit.
This is a scripted conversational controller, not a medical LLM or Wispr API.
Live recognition/read-back is unverified for this revision; use MANUAL-CHECKS.md.

## Simple interface

The app now uses one public name, DawaaiSathi. Start the voice guide or open Type
instead, check the editable draft, explicitly confirm it, then Add to my list and
download the pharmacist note. Finishing the voice conversation never saves or
confirms a medicine automatically. Optional pharmacist review/label evidence is
collapsed; an explicit name/strength handoff opens it. Existing Firebase consent,
actual-route reporting and both reviewer confirmation gates remain.
The separate dashboard and workflow self-check UI have been removed. This is an
interface simplification over the existing engine, not new clinical functionality.
Historical submission documents may mention the former combined working name.
Live speech and the updated review flow still require current-device checks.
