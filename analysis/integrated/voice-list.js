// DawaaiSathi structured voice-list workflow, adapted from the supplied MVP.
// Original medicine words stay user-reported. Only explicit medicine fields can be handed off.
if (location.protocol !== 'file:') {
const v = id => document.getElementById(id);
const fields = ['voiceName', 'voiceStrength', 'voiceInstructions'];
const labels = {voiceName: 'medicine name', voiceStrength: 'strength and formulation', voiceInstructions: 'package instructions'};
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let listening = false;
let generation = 0;
let entries = [];
let editing = null;
let noteUrl = null;
function sayStatus(text) { v('voiceStatus').textContent = text; }
function stopVoice() {
  generation += 1;
  const active = recognition;
  recognition = null;
  listening = false;
  if (active) { active.onresult = null; active.onend = null; active.onerror = null; try { active.abort(); } catch {} }
  v('voiceMic').textContent = 'Speak this field';
}
function showScriptNotice() {
  const name = v('voiceName').value.trim();
  v('voiceScriptNotice').textContent = /[^\x00-\x7F]/.test(name)
    ? 'This medicine name contains non-ASCII characters. RxNorm candidate lookup currently accepts only basic Latin letters. Keep your original words in the note; ask a pharmacist to check the spelling/transliteration. The app will not guess or translate the name.'
    : '';
}
function showFinalCheck() {
  v('draftConfirmation').hidden = !fields.some(id=>v(id).value.trim()) || Boolean(window.medisafeGuide?.isActive());
}
function invalidateDraft() {
  showFinalCheck();
  showScriptNotice();
  v('voiceConfirmed').checked = false;
  v('voiceAdd').disabled = true;
}
function refreshDraft() { v('voiceAdd').disabled = listening || Boolean(window.medisafeGuide?.isActive()) || !v('voiceName').value.trim() || !v('voiceConfirmed').checked; }
function draftText() {
  return `Medicine name: ${v('voiceName').value.trim() || 'Not supplied'}. Strength and formulation: ${v('voiceStrength').value.trim() || 'Not supplied'}. Package instructions, as reported: ${v('voiceInstructions').value.trim() || 'Not supplied'}.`;
}
function readDraft() {
  window.medisafeGuide?.stop('Switched to reading the editable fields.');
  stopVoice();
  if (!v('voiceConsent').checked) { sayStatus('Read and accept the speech-service notice before read-aloud, or review the fields on screen.'); refreshDraft(); return; }
  if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) { sayStatus('Read-aloud is unavailable. Read and correct each field on screen.'); return; }
  speechSynthesis.cancel();
  // Speak the user's own words; do not translate, identify or generate instructions.
  const utterance = new SpeechSynthesisUtterance(fields.map(id => v(id).value.trim()).filter(Boolean).join('. '));
  if (!utterance.text) { sayStatus('Add a medicine name first.'); return; }
  utterance.lang = v('voiceLanguage').value;
  utterance.onerror = () => sayStatus('Read-aloud failed. Check the written fields instead; language voices depend on your device.');
  speechSynthesis.speak(utterance);
  sayStatus('Reading your entered words. Check every field below; listening alone does not confirm it.');
  refreshDraft();
}
function startVoice() {
  window.medisafeGuide?.stop('Switched to single-field dictation.');
  if (window.medisafeHost.isBusy()) { sayStatus('Wait for the current evidence request to finish.'); return; }
  if (listening) { stopVoice(); refreshDraft(); sayStatus('Stopped. Check the transcript before confirming.'); return; }
  if (!v('voiceConsent').checked) { sayStatus('Read and accept the browser speech notice first, or type directly into a field.'); return; }
  if (!Recognition) { sayStatus('Browser recognition is unavailable. Type directly into the selected field.'); return; }
  window.speechSynthesis?.cancel();
  const field = v(v('voiceField').value);
  const language = v('voiceLanguage').value;
  const baseline = field.value.trim();
  let committed = baseline ? baseline + ' ' : '';
  const requestGeneration = ++generation;
  invalidateDraft();
  try {
    const active = new Recognition(); recognition = active;
    active.lang = language; active.continuous = true; active.interimResults = true;
    listening = true; v('voiceMic').textContent = 'Stop speaking';
    sayStatus(`Listening for ${labels[field.id]}. Stop, correct what you heard, then confirm.`);
    active.onresult = event => {
      if (requestGeneration !== generation) return;
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const words = event.results[i][0].transcript;
        if (event.results[i].isFinal) committed += words.trim() + ' '; else interim += words;
      }
      field.value = (committed + interim).trim().slice(0, field.maxLength);
      invalidateDraft();
    };
    active.onerror = event => {
      if (requestGeneration !== generation) return;
      const reasons = {'not-allowed': 'Microphone permission was denied.', network: 'The recognition service could not connect.', 'language-not-supported': 'This language is unavailable in this browser.', 'no-speech': 'No speech was detected.'};
      stopVoice(); refreshDraft();
      sayStatus((reasons[event.error] || 'Recognition stopped.') + ' Type the words, then check the text.');
    };
    active.onend = () => { if (requestGeneration !== generation) return; recognition = null; listening = false; v('voiceMic').textContent = 'Speak this field'; refreshDraft(); sayStatus('Recognition ended. Check the result; this does not establish language or medicine-recognition accuracy.'); };
    active.start();
  } catch { stopVoice(); refreshDraft(); sayStatus('Could not start recognition. Type directly into the fields instead.'); }
}
function clearDraft() {
  stopVoice(); window.speechSynthesis?.cancel(); fields.forEach(id => { v(id).value = ''; });
  editing = null; v('voiceAdd').textContent = 'Add to my list'; invalidateDraft();
}
function noteText() {
  return ['DawaaiSathi — user-reported pharmacist review note',
    'Not clinically verified. Recorded words do not establish identity, dose or safety.', '',
    ...entries.flatMap((entry, index) => [`Medicine ${index + 1}`, `Name, as reported: ${entry.name}`, `Strength/formulation, as reported: ${entry.strength || 'Not supplied — pharmacist clarification needed'}`, `Package instructions, as reported: ${entry.instructions || 'Not supplied — pharmacist clarification needed'}`, `User checked transcription: ${entry.confirmedAt} (UTC)`, '']),
    'Ask a pharmacist to verify names, strengths, formulations and all reported instructions.',
    'No instructions are approved or interpreted by this app.'].join('\n');
}
function renderEntries() {
  const root = v('voiceEntries'); root.replaceChildren();
  entries.forEach((entry, index) => {
    const card = document.createElement('article'); card.className = 'candidate-card';
    const title = document.createElement('strong'); title.textContent = `${index + 1}. ${entry.name}`;
    const strength = document.createElement('p'); strength.textContent = `Strength / formulation: ${entry.strength || 'Missing — pharmacist clarification needed'}`;
    const instructions = document.createElement('p'); instructions.textContent = `Reported package instructions: ${entry.instructions || 'Missing — pharmacist clarification needed'}`;
    const notice = document.createElement('small'); notice.textContent = 'Transcription checked by user; medicine details and instructions remain unverified.';
    const edit = document.createElement('button'); edit.type = 'button'; edit.className = 'secondary'; edit.textContent = 'Edit entry';
    edit.onclick = () => { window.medisafeGuide?.stop('Editing a saved entry.'); clearDraft(); editing = index; v('voiceName').value = entry.name; v('voiceStrength').value = entry.strength; v('voiceInstructions').value = entry.instructions; v('manualEntry').open=true; v('voiceAdd').textContent = 'Save checked changes'; sayStatus('Editing an entry. Check it again before saving; handoff and note download are paused.'); renderEntries(); showFinalCheck(); refreshDraft(); v('voiceName').focus(); };
    const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'text-button'; remove.textContent = 'Remove entry';
    remove.onclick = () => { clearDraft(); entries.splice(index, 1); renderEntries(); sayStatus('Entry removed.'); };
    card.append(title, strength, instructions, notice, edit, document.createTextNode(' '), remove); root.append(card);
  });
  const has = entries.length > 0;
  v('voiceListActions').hidden = !has;
  v('voiceTransferConsent').checked = false;
  v('voiceTransfer').disabled = true;
  v('voiceDownload').disabled = editing !== null;
  v('voiceCopy').disabled = editing !== null;
  v('voiceTransferConsent').disabled = editing !== null;
  v('voiceCount').textContent = has ? `${entries.length} checked transcription${entries.length === 1 ? '' : 's'} · medicine details still need pharmacist review` : 'No medicines added yet.';
}
v('voiceMic').onclick = startVoice;
v('voiceRead').onclick = readDraft;
fields.forEach(id => v(id).addEventListener('input', () => { stopVoice(); invalidateDraft(); }));
for (const id of ['voiceLanguage', 'voiceField']) v(id).onchange = () => { stopVoice(); refreshDraft(); sayStatus('Selection changed. Browser recognition/read-aloud support for this language is unconfirmed on this build/device. Speak into the selected field or type.'); };
v('voiceConsent').onchange = () => { if (!v('voiceConsent').checked) { stopVoice(); refreshDraft(); } };
v('voiceConfirmed').onchange = refreshDraft;
v('voiceAdd').onclick = () => {
  if (listening || window.medisafeGuide?.isActive() || !v('voiceConfirmed').checked || !v('voiceName').value.trim()) return;
  if (entries.length >= 12 && editing === null) { sayStatus('Review at most 12 medicines per list.'); return; }
  const entry = {name: v('voiceName').value.trim(), strength: v('voiceStrength').value.trim(), instructions: v('voiceInstructions').value.trim(), confirmedAt: new Date().toISOString()};
  if (editing === null) entries.push(entry); else entries[editing] = entry;
  clearDraft(); renderEntries(); sayStatus('Added to your list. Start another voice entry, type another medicine, or download your list.'); v('manualEntry').open=false; v('guideStart').focus();
};
v('voiceResetDraft').onclick = () => { clearDraft(); renderEntries(); sayStatus('Draft cleared. Existing checked entries are retained.'); };
v('voiceClear').onclick = () => { clearDraft(); entries = []; v('voiceConsent').checked = false; renderEntries(); sayStatus('Voice list and draft cleared from this page. Existing downloads and the separate review workspace are unchanged.'); };
v('voiceCopy').onclick = async () => { if (editing !== null) return; try { await navigator.clipboard.writeText(noteText()); sayStatus('Pharmacist note copied. You decide where to share it.'); } catch { sayStatus('Copy unavailable. Download the note instead.'); } };
v('voiceDownload').onclick = () => {
  if (!entries.length || editing !== null) return;
  if (noteUrl) URL.revokeObjectURL(noteUrl);
  noteUrl = URL.createObjectURL(new Blob([noteText()], {type: 'text/plain;charset=utf-8'}));
  const link = document.createElement('a'); link.href = noteUrl; link.download = 'dawaaisathi-pharmacist-note.txt'; link.click();
  sayStatus('Note download requested. It contains user-reported instructions, not approved medical advice.');
};
v('voiceTransferConsent').onchange = () => { v('voiceTransfer').disabled = !v('voiceTransferConsent').checked || editing !== null; };
v('voiceTransfer').onclick = () => {
  if (window.medisafeGuide?.isActive()) { sayStatus('Complete or stop the guided conversation before handing off the checked list.'); return; }
  if (!entries.length || editing !== null || !v('voiceTransferConsent').checked) return;
  if (fields.some(id => v(id).value.trim())) { sayStatus('Save or clear the current draft before handing off the list.'); return; }
  // Only fields individually checked by the user. Never include directions/audio.
  const fragments = entries.map(entry => [entry.name, entry.strength].filter(Boolean).join(' '));
  try { window.medisafeHost.importVoiceEntries(fragments); sayStatus('Checked name and strength fields were copied. The separate instructions field stayed in the note. Check for any misplaced directions before lookup. No lookup or AI ran automatically.'); }
  catch (error) { sayStatus(error.message); }
};
window.addEventListener('pagehide', () => { stopVoice(); window.speechSynthesis?.cancel(); if (noteUrl) URL.revokeObjectURL(noteUrl); });
window.medisafeVoice = {
  showFinalCheck,
  stopCapture:stopVoice,
  setGuidedField:(id,value)=>{
    if(!fields.includes(id)||typeof value!=='string'||value.length>v(id).maxLength)throw new Error('Invalid guided field. Correct it manually.');
    if(window.medisafeHost.isBusy())throw new Error('Wait for the current review request.');
    stopVoice();v(id).value=value;invalidateDraft();
  },
  workflowState:()=>({
    checkedEntries: entries.length,
    missingStrength: entries.filter(entry=>!entry.strength).length,
    missingInstructions: entries.filter(entry=>!entry.instructions).length,
    nonLatinNames: entries.filter(entry=>/[^\x00-\x7F]/.test(entry.name)).length,
    draftPresent: fields.some(id=>v(id).value.trim()),
    editing: editing !== null,
    listening:listening || Boolean(window.medisafeGuide?.isListening()),
    speechConsent: v('voiceConsent').checked,
    listMatchesWorkspace: entries.length > 0 && entries.map(entry=>[entry.name,entry.strength].filter(Boolean).join(' ')).join('\n') === v('text').value.trim()
  })
};
renderEntries();
}
