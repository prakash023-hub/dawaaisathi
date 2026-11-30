# Manual checks — current combined build

**Status: NOT RUN / not confirmed by the entrant for this revision.** This is a
procedure, not a results report. Earlier agent notes and saved artifacts are not
new verification. Only change a status after the entrant supplies actual evidence.
Do not add or run automated tests without a separate request.

Record for each check: UTC date/time, OS/browser version, requested language,
requested mode/consent, actual outcome/error, actual SDK source if present, artifact
filename and reviewer. No patient details, passwords, config values or debug tokens.
Save genuine screenshots to `analysis/integrated/submission/screenshots/` or keep them
privately until redacted. No screenshot files have been fabricated or captured here.

## 0. Preparation and privacy boundaries

1. Use fictional medicine words and a clean workspace. Keep consent unchecked.
2. Start the server using the root README. Open http://127.0.0.1:8765/ in supported
   desktop Chrome. Do not open the HTML with `file://`.
3. Follow current official Firebase/Chrome instructions for device support, storage,
   flags (if required), model download and restart. Do not assume a specific Nano
   version. Never disable App Check, CSP, TLS checks or browser security warnings.
4. Copy the safe Firebase config example locally; complete it with Web configuration
   and App Check setup. Click One-time AI setup only after candidate discovery.
5. If the browser creates a debug token, register it privately in your Firebase
   Console, then retry. Do not put the token in a file, screenshot or submission.
6. Capture `00-start-screen.png`: open voice/text section, fictional-data notice and
   separate reviewer workspace. Capture no browser tabs with personal information.

Official setup reference: https://firebase.google.com/docs/ai-logic/hybrid/web/get-started

## 1. Fresh-clone or fresh-extraction setup, without secrets

1. Use a new folder from the allowlisted source ZIP or authorized public checkout;
   do not copy `.venv`, `.env`, `store/`, live config or browser tokens into it.
2. Follow the root README macOS or Windows native commands exactly. Record actual
   installation errors. Confirm Tesseract is available using `tesseract --version`.
3. Alternatively install Docker Desktop/Compose and run `docker compose up --build`
   from the root. Stop any old project listener on port 8765 first. Do not expose
   the host port publicly. Image download/install needs network.
4. With NO Firebase config, open the main screen. Type a fictional entry, explicitly
   check transcription, add it and download a note. This is the secret-free path.
5. Search a fictional uncertain name, then choose One-time AI setup. Without config,
   expect an actionable missing-config error; no model success should be claimed.
6. Configure Firebase separately using the README. For Docker use the documented
   `docker compose cp` step, then reload. Confirm the files were not committed or
   baked into the image. Do not publish an image containing personal config.
7. Capture `01-clean-start-no-keys.png` and `02-missing-config-message.png`.
8. Record native and Docker outcomes separately. A successful screen says nothing
   about microphone, AI inference, label freshness or clinical readiness.

## 2. Microphone recognition and correction

1. Open the voice section. Choose a language and the medicine-name field.
2. With speech consent OFF, click Speak this field. Expect a consent notice and no
   recognition start. This is not proof the browser has no other active microphone.
3. Read the remote speech-service notice; select consent only for fictional audio.
   Click Speak this field and allow microphone access yourself if prompted.
4. Speak a short fictional example, stop and compare the transcript with what you
   actually said. Record errors exactly. Correct the name manually; don't hide errors.
5. Repeat into strength/formulation and package-instructions fields. Never use a
   demo dose as advice. Read the separate fields; no inferred ingredient or schedule.
6. Change language only between attempts. Record recognition and read-aloud results
   independently for English, Tamil, Hindi and Malayalam; untried is NOT supported.
7. Confirm the Add checked medicine action requires the transcription checkbox.
8. Capture `03-mic-transcript-before-correction.png` and
   `04-mic-transcript-after-correction.png`. Capture actual text, not a mocked result.
9. If unsupported/denied/no speech/network error, record the actual message and use
   typed fallback; do not say voice worked. No audio is saved by the application.

## 3. Read-aloud and non-Latin medicine-name handling

1. With fictional fields filled and speech consent OFF, choose Read my words back.
   Expect the speech-provider consent message. Do not record a successful voice.
2. With consent ON, choose the language and Read my words back. Listen and compare
   against the entered words. The app repeats text, not translated medical advice.
3. Record whether audio actually played, pronunciation errors and missing device
   voices. On-screen “reading” text alone does not prove audible success.
4. Enter a fictional Tamil/Hindi/Malayalam-script name. Expect the notice that the
   current lookup accepts basic Latin letters; original words remain in the note.
   No automatic transliteration, guessed ingredient or inferred medicine should appear.
5. Capture `05-readback-fields.png` and `06-nonlatin-notice.png`. Confirm read-aloud
   using an actual screen/audio recording or entrant observation, not the still alone.

## 4. Optional handoff and note

1. Add one checked fictional entry with a distinctive package-instructions sentence.
   Leave a field unknown once to observe its clarification notice.
2. Download the pharmacist note; open the actual file. It must retain reported words
   and mark missing details/unverified status. This is not a reference report.
3. Expand step 2. Keep handoff consent OFF and observe the disabled transfer action.
4. Check every name/strength field for misplaced directions or identifying details;
   select handoff consent. Copy to an empty review workspace. Expect only those
   fields, not the separate instructions field/audio. No automatic model request.
5. Confirm the main reviewer checkbox stays unchecked. Repeat the handoff with an
   occupied workspace; expect refusal, preserving existing work.
6. Capture `07-note-and-handoff.png`; keep an actual downloaded fictional note.
7. Edits after handoff do not synchronize the separate note/workspace. Explicitly
   clear/review/re-handoff when needed. Do not imply one updates the other.

## 5. On-device candidate review, confirmation and evidence export

1. In the main workspace use a checked fictional uncertain fragment (for example
   `metfornin`, with no invented strength). Preserve any actually supplied details.
2. Open Review possible matches. Inspect the fragment; select the no-identifiers
   declaration; Search medicine matches. Record every supplied candidate ID/name.
3. Inspect the visible full prompt. Keep cloud consent OFF. Choose One-time AI setup.
   Complete App Check privately if needed. Click Review with on-device AI (user action
   initializes the device model). Record model-download delay instead of hiding it.
4. Actual source must be ON_DEVICE / on_device from the SDK response. A selected
   ONLY_ON_DEVICE mode or successful setup is insufficient evidence. Missing source
   or failed initialization must stop the automated flow; record the actual error.
5. Record the actual suggestion or UNRESOLVED. Do not force a medicine choice. If
   unresolved, no candidate confirmation/export success should be claimed.
6. If a supported supplied candidate is returned, perform a simulated fictional
   reviewer check; select the candidate checkbox and confirm action. Then separately
   check the full medicine list and request evidence. These are not authenticated
   pharmacist credentials or clinical validation.
7. Inspect source links, dates and freshness. Call a bundled snapshot a snapshot;
   do not claim a live lookup. Download JSON and open the actual saved file.
8. Verify original fragment, supplied candidates, rationale, `on_device`, consent
   false, review timestamps and `safe: false`. Record filename and actual outcome.
9. Capture `08-on-device-response.png`, `09-two-human-gates.png`,
   `10-evidence-source-freshness.png`, and `11-on-device-export.png`.

## 6. Consented cloud execution, including an unresolved outcome

1. Start a separate fictional candidate session in a browser/device where on-device
   inference is naturally unavailable, if possible. Do not disable safety protections
   or alter model code merely to manufacture a route.
2. Inspect full prompt. Explicitly select cloud consent after checking all fields.
   Click Review with AI. PREFER_ON_DEVICE can still use the device; consent does not
   force a cloud route. An ON_DEVICE response does NOT verify cloud execution.
3. Only actual IN_CLOUD / in_cloud proves this request used cloud inference. Record
   source, candidate IDs, actual result and consent. Do not infer a route from logs
   that lack the SDK response. Record any App Check/CSP/model/config error as failure.
4. If UNRESOLVED, confirm no candidate is accepted and no candidate-based label
   lookup is launched automatically. Keep it as genuine safe-stop evidence; this
   does not verify the selected-candidate branch.
5. Capture `12-cloud-consent-and-prompt.png` and `13-cloud-response.png`.
6. Run the same unsupported-device path with consent OFF: it must fail closed,
   not make a cloud inference request. Capture `14-no-consent-fail-closed.png`.
   Do not confuse necessary App Check/setup network traffic with prompt inference.

## 7. Cloud execution where a candidate IS selected, plus export

1. Perform section 6 with a fictional fragment whose actually supplied candidate
   records support one identity. Use only observed source records; never modify
   candidates, schema, response text or inferenceSource to manufacture success.
2. If the model returns UNRESOLVED, record that and leave this check NOT COMPLETED.
   Do not strip strength/formulation or guess a medicine merely to obtain a selection.
3. Require actual IN_CLOUD and a candidate ID in the displayed supplied list.
4. Explicitly perform the candidate and full-list confirmation steps, retrieve
   reference evidence and download actual JSON. Check `in_cloud`, consent true,
   candidate membership/original text, source status and `safe: false`.
5. Capture `15-cloud-selected-candidate.png` and `16-cloud-export.png`.
6. This remains unverified until an actual selected-candidate run and file are
   supplied by the entrant. An unresolved cloud demonstration is insufficient.

## 8. Evidence register and recording

For each section append: NOT RUN / PASS / FAIL / BLOCKED; UTC timestamp;
exact browser/device/language; actual result; screenshot/file paths; entrant name.
Current register: all sections NOT RUN or not entrant-confirmed for this revision.
No screenshots exist merely because filenames are listed. Do not publish tokens,
real names/prescriptions or fabricated screenshots. Use two separate video scripts
against this same app. Confirm measured video duration <=3:00 before publication.

## 9. Rule-based workflow self-check

Open Workflow self-check from the dashboard. With an empty workspace, choose Check
current workflow: expect zero checked entries, missing setup/route/report and no
safety verdict. Type an unconfirmed fictional draft: the prior snapshot must be
marked historical; rerun and expect an unsaved-draft finding. Add/check a list,
perform explicit handoff and rerun. Verify page-state counts only; actual route
must remain absent until a real SDK response. Download the JSON and inspect that
medicine words, package text, prompts, credentials and model explanations are absent.
A snapshot never proves saved evidence downloads, real speech, Firebase success,
clinical safety, license rights or submission eligibility. Capture genuine
`17-workflow-self-check.png` if the entrant performs and confirms this check.

## 10. Guided conversational voice entry (unverified)

Use empty draft fields and fictional data. With speech consent off, choose Start
guided conversation; expect the consent message and no speech/microphone start.
With consent on, start the guide. Confirm you actually hear the first English
question; a visible prompt is not audible evidence. Choose Answer by voice, speak
one name, and wait for read-back. Check what was heard; answer yes/no on a new voice
turn, or use Yes/use this answer and No/answer again. No answer may be silently
accepted. Repeat for strength and package instructions; unknown/skip must preserve
missing detail rather than generate a value. All three fields remain editable.
The final transcription checkbox and Add checked medicine must still be required;
a completed conversation alone must not save an entry or start candidate lookup.
Try correction, stop, permission denial, unsupported language, long answers, and
language/field switches. Old recognition callbacks must not overwrite new answers.
Check that read-back and recognition do not listen to one another. Repeat on actual
supported hardware. Preserve actual failure outcomes and verify both review gates
remain unchanged. Capture `18-guided-question.png`, `19-guided-readback.png`, and
`20-guided-final-confirmation.png` only from a real run. Current status: NOT RUN for
spoken conversation; the consent-off message was inspected by the agent in Chrome.

## Current repair inspection (agent-observed, not entrant clinical validation)

A fictional typed entry was added, Edit entry opened its checkbox and Save checked
changes without extra typing, explicit reconfirmation saved it, and note download
controls unlocked. The visible AI shortcut opened the existing Firebase workspace.
No microphone/read-aloud, Docker/OCR-container or Firebase/model request was run in
this repair inspection. The Docker ownership and English TTS fixes are source
changes requiring their respective actual-device/container checks.

## Latest requested verification

See submission/CURRENT-VERIFICATION.txt for actual agent-observed current-build
checks and source hashes. Device/cloud routes were observed in real SDK responses.
The microphone, audible read-back, Docker execution and cloud-selected-candidate
export remain unverified. Procedures above are not automatically marked PASS.
