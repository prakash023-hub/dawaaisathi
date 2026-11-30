# DawaaiSathi

One prototype: speak or type medicine information, correct and check the words,
optionally hand off checked name/strength fields for bounded Firebase candidate
review, confirm a supported candidate, and retrieve reference evidence. A separate
downloadable pharmacist note records the user's words; the evidence JSON records
candidate review. Neither approves medicine identity, doses or combinations.

Use fictional medicine information only. This prototype is not clinically validated.
Prior checks observed on-device Firebase review and a consented cloud UNRESOLVED
response; microphone capture has also failed on the entrant's device. Use typed
entry if recognition returns no words. No measured accuracy, user adoption or
specific on-device model version is claimed. This is not a fully offline app.
See [verification evidence](analysis/integrated/submission/CURRENT-VERIFICATION.txt)
and [manual checks](analysis/integrated/MANUAL-CHECKS.md).

## Get the source

Public repository: https://github.com/prakash023-hub/dawaaisathi

Install Git, then run these commands once in Terminal or PowerShell:

```sh
git clone https://github.com/prakash023-hub/dawaaisathi.git
cd dawaaisathi
```

If you downloaded a ZIP instead, extract it and open a terminal in the folder
containing this README, Dockerfile and compose.yaml. Choose one setup method below.

## Docker Compose (main screen without secrets)

Install Docker Desktop with Compose, then from this project folder run:

```sh
docker compose up --build
```

Open http://127.0.0.1:8765/ in desktop Chrome. Stop with Ctrl+C; clean up the service
with `docker compose down`. The host port is published only on loopback. If another
local server occupies port 8765, stop that project server first. Compose configuration
validation passed in a prior check; image build and container execution remain unverified. Initial package/image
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

1. The voice/text section opens first. For a dependable fallback, open **Type instead /
   edit details**. For the spoken guide, select a recognition language, read and accept
   the speech-provider notice, then choose **Talk to DawaaiSathi**. After the prompt
   finishes, choose **Answer by voice** for each turn. Check each captured answer.
   Prompts are English; selectable recognition languages are not verified language
   support. Browser speech/read-aloud is device-dependent. Typing needs no microphone consent.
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
More settings contains legacy report-language/translation and optional source controls.
Legacy translation uses an external unofficial endpoint; it is outside the recommended Hybrid
demo and remains subject to provider/clinical review.

## Optional Firebase setup

Copy `analysis/integrated/firebase-config.example.js` to `firebase-config.js` in the
same folder; fill Firebase Web app configuration, the applicable App Check settings
and a supported cloud model. Keep localAppCheckDebug enabled only for local development.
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
structured conversational input. The public repository's initial upload is commit
768b52b03d3aa1240e6497dc4a6a179f13b47ace, dated 2026-11-30 18:09:34 UTC.
That upload date does not establish when each feature was built. Actual eligible-period
contribution dates and the summary of changes still require the entrant's dated records.

Browser recognition and read-aloud may use remote services. Only candidate-model
inference defaults to on-device. No diagnosis, dose approval, interaction-safety
verdict, clinical validation or measured accuracy is established. Browser-reported
SDK source is not server attestation. Verification applies to the source hashes in the recorded check;
it does not establish that every later edit, browser or fresh installation works.

The app uses Web Speech API, not a Wispr API. Wispr Flow was not used, per entrant
confirmation. This release is focused on BuildHybridAI, not a claim of eligibility
for any other competition. The repository now contains the [Apache License 2.0](LICENSE).
Adding that file does not verify the provenance or licensing authority for all code;
the earlier ownership/permission uncertainty remains unresolved. The entrant must
confirm the necessary rights before making submission ownership declarations.
Bundled DailyMed label data, dependencies and other third-party materials retain
their own terms; the source license does not relicense them. A root NOTICE was not
present at this review. Retain any required upstream notices and attributions.
See [licensing status](LICENSE-INSTRUCTIONS.txt).

## Submission materials

[Devpost text](analysis/integrated/submission/DEVPOST-FINAL.txt) remains a draft
pending build dates, rights confirmation and the final YouTube URL.
[Hybrid video script](analysis/integrated/submission/HYBRID-VIDEO-SCRIPT.txt) targets
three minutes or less. The entrant supplied a 2:42 local recording; sampled frames
show ON_DEVICE review, confirmation and label evidence. Full narration, a cloud run
in that video and a public YouTube upload have not been verified. No video URL is
invented here. Provide judge testing instructions and complete the Devpost form.
[Manual checks](analysis/integrated/MANUAL-CHECKS.md) are procedures, not pass results.

## Latest requested verification record

See analysis/integrated/submission/CURRENT-VERIFICATION.txt (or submission/ from
the integrated folder) for source hashes and actual agent-observed results: 39
existing tests passed, native synthetic OCR passed, guided typed-answer flow,
actual on_device confirmation/report/export, and actual consented in_cloud
UNRESOLVED were observed. This does not verify microphone/audio, Docker execution,
cloud-selected-candidate export, clinical accuracy, licensing or submission readiness.
A strength/formulation-specific case returned no compatible candidates.

## Speech troubleshooting

Voice capture uses the browser Web Speech API; Firebase handles candidate review,
not microphone transcription. Browser speech services may process audio remotely.
If no words are returned, check the site's microphone permission, the browser's OS
microphone permission, the selected sound input and recognition language. Wait for
the listening indicator before speaking. Recognition availability does not guarantee
that the browser's speech service works. Continue with typed entry when needed.

The local troubleshooting changes to guided-voice.js were not present in the public
repository at this documentation review. This documentation update does not deploy
those code changes or claim that speech capture has been fixed.
