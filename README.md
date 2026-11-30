# DawaaiSathi

One prototype: speak or type medicine information, correct and check the words,
optionally hand off checked name/strength fields for bounded Firebase candidate
review, confirm a supported candidate, and retrieve reference evidence. A separate
downloadable pharmacist note records the user's words; the evidence JSON records
candidate review. Neither approves medicine identity, doses or combinations.

This build is not clinically validated. Current-device execution checks are pending;
see [MANUAL-CHECKS.md](analysis/integrated/MANUAL-CHECKS.md). No accuracy/user figures
or specific on-device model version are claimed. This is not a fully offline app.

## Docker Compose (main screen without secrets)

Install Docker Desktop with Compose, then from this project folder run:

```sh
docker compose up --build
```

Open http://127.0.0.1:8765/ in desktop Chrome. Stop with Ctrl+C; clean up the service
with `docker compose down`. The host port is published only on loopback. If another
local server occupies port 8765, stop that project server first. Compose and the
image build have not been executed/verified for this revision. Initial package/image
downloads need network. Tesseract is installed in the image. No key is needed to open
the main screen or use typed list/note controls; Firebase review needs setup below.
The server listens on all container interfaces only when MEDISAFE_CONTAINER=1;
normal native launch stays on loopback. Do not publish the port on a public interface.

## macOS native setup

Install Python 3.10+ and Tesseract (`brew install tesseract` if using Homebrew).
From the project root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r analysis/integrated/requirements.txt
.venv/bin/python -B analysis/integrated/app.py
```

Open http://127.0.0.1:8765/ and keep Terminal open. Stop with Ctrl+C.
Alternatively, after installation run `zsh analysis/integrated/launch.command`.

## Windows native setup (PowerShell)

Install Python 3.10+ and a trusted Windows Tesseract distribution. Add its executable
directory to PATH and confirm `tesseract --version`. From the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r analysis/integrated/requirements.txt
.\.venv\Scripts\python.exe -B analysis/integrated/app.py
```

No PowerShell activation-policy change is necessary when invoking Python directly.
Open http://127.0.0.1:8765/ in supported desktop Chrome. Windows setup is unverified;
the macOS `.command` launcher is not a Windows launcher.

## First use

1. The voice/text section opens first. Select one field and language, read the
   speech-provider notice, then speak or type. Browser speech/read-aloud support is
   device-dependent and unconfirmed; typing needs no microphone consent.
2. Correct the name, reported strength/formulation and package words. Read back only
   with speech-service consent. Explicitly confirm transcription and add the entry.
   Missing details stay flagged. Download the user-reported pharmacist note.
3. Optional step 2 copies checked name/strength fields into an empty review workspace.
   Audio and the separate instructions field are excluded. Check other fields for
   misplaced directions/identifiers. No lookup/model call starts automatically.
4. Review an uncertain name against supplied candidates. Inspect the full prompt.
   Choose One-time AI setup, then on-device review by default. Cloud needs explicit
   consent. Only an actual SDK response establishes ON_DEVICE or IN_CLOUD.
5. For a supported candidate, confirm it and reconfirm the full medicine list before
   requesting evidence. Inspect source/date/freshness and export JSON. UNRESOLVED
   requires pharmacist clarification; do not force or invent a match.

Latin-script terminology coverage is limited. Non-ASCII names are retained in the
note with a clarification notice; the app does not transliterate or guess them.
Advanced contains legacy report-language/translation and optional source controls.
Legacy translation uses an external unofficial endpoint; it is not part of either
recommended demo and remains subject to provider/clinical review.

## Optional Firebase setup

Copy `analysis/integrated/firebase-config.example.js` to `firebase-config.js` in the
same folder; fill Firebase Web app configuration, App Check site key and cloud model.
Enable Firebase AI Logic and App Check in your own project. Register a generated
browser debug token privately, never in source files. Current Chrome/hardware/model
requirements and successful execution need actual-device checks. Setup/model
and terminology/label requests still need network even with local-only inference.
See [detailed setup](analysis/integrated/README.md).

For Docker, browser config is excluded from the image. After filling it locally,
copy only that browser configuration into the running container:

```sh
docker compose cp analysis/integrated/firebase-config.js app:/app/analysis/integrated/firebase-config.js
```

Reload the app after config changes. Do not copy `.env`, service accounts or debug
tokens. A successful main-screen launch is not proof Firebase inference works.

## Provenance and limitations

Pre-existing work: PharmaLabel-AI OCR/reference/report workflow and the supplied
DawaaiSathi speech/note MVP. The latter is preserved in voice-original/. Extensions
add bounded Firebase candidate review, consent/route/provenance UI and a connected
structured conversational input. Actual eligible-period contribution dates still
require the entrant's records; Git history cannot establish them here.

Browser recognition and read-aloud may use remote services. Only candidate-model
inference defaults to on-device. No diagnosis, dose approval, interaction-safety
verdict, clinical validation or measured accuracy is established. Browser-reported
SDK source is not server attestation. The current speech, Firebase and Docker paths
need the manual checks; previous builds are not current-build verification.

The app uses Web Speech API, not a Wispr API. Wispr Flow was not used, per entrant
confirmation. This release is focused on BuildHybridAI, not a claim of eligibility
for any other competition. No copyright/license authority for the entire project
has been confirmed. No active source LICENSE is installed. Review rights before
publishing or submission; the included license instructions are not a license grant.
Third-party label/data terms remain separate. See LICENSE-INSTRUCTIONS.txt.

## Submission materials

analysis/integrated/submission/DEVPOST-FINAL.txt is a draft pending real build dates,
rights and public links. HYBRID-VIDEO-SCRIPT.txt targets <=3:00. MANUAL-CHECKS.md gives
real-device procedures, not results. No fabricated screenshots or pass claims are
included. The full working archive retains internal notes separately.

## Latest requested verification record

See analysis/integrated/submission/CURRENT-VERIFICATION.txt (or submission/ from
the integrated folder) for source hashes and actual agent-observed results: 39
existing tests passed, native synthetic OCR passed, guided typed-answer flow,
actual on_device confirmation/report/export, and actual consented in_cloud
UNRESOLVED were observed. This does not verify microphone/audio, Docker execution,
cloud-selected-candidate export, clinical accuracy, licensing or submission readiness.
A strength/formulation-specific case returned no compatible candidates.
