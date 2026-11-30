// Fixed conversational state machine. No LLM, drug inference or medical advice.
if (location.protocol !== 'file:') {
const g = id => document.getElementById(id);
const steps = [
  {field:'voiceName', question:'What medicine name is written on the package? Say only the name.', label:'medicine name', optional:false},
  {field:'voiceStrength', question:'What strength and formulation are written? Repeat the package words, or say unknown.', label:'reported strength and formulation', optional:true},
  {field:'voiceInstructions', question:'What instructions are written on the package? Repeat only those words, or say unknown. I will record them, not approve them.', label:'reported package instructions', optional:true}
];
const yes = new Set(['yes','confirm','correct','ஆம்','ஆமாம்','हाँ','हां','അതെ']);
const no = new Set(['no','change','இல்லை','नहीं','ഇല്ല']);
const unknown = new Set(['unknown','skip','தெரியாது','पता नहीं','അറിയില്ല']);
let index = 0;
let phase = 'idle';
let candidate = '';
let capture = null;
let token = 0;
let speaking = false;
let listening = false;
function normalize(text) { return text.trim().toLowerCase().replace(/[.!?।]+$/u,'').trim(); }
function status(text) { g('guideStatus').textContent=text; }
function render() {
  const active = phase === 'answer' || phase === 'confirm';
  g('guideControls').hidden=!active;
  g('guideUseAnswer').hidden=phase!=='confirm';
  g('guideChangeAnswer').hidden=phase!=='confirm';
  g('guideSkip').hidden=phase!=='answer' || !steps[index]?.optional;
  g('guideListen').disabled=!active || speaking;
  g('guideSend').disabled=!active || speaking || listening;
  g('guideSkip').disabled=speaking || listening;
  g('guideUseAnswer').disabled=speaking || listening;
  g('guideChangeAnswer').disabled=speaking || listening;
  g('guideStart').disabled=active;
  g('guideStart').hidden=active;
  g('guideListen').textContent=listening?'Stop listening':'Answer by voice';
  g('guideStep').textContent=active?`Question ${index+1} of ${steps.length} · ${phase==='confirm'?'check what I heard':'your answer'}`:phase==='done'?'Conversation complete · final check required':'Guided medicine entry';
}
function stopCapture() {
  token+=1;
  const active=capture;capture=null;listening=false;
  if(active){active.onresult=null;active.onend=null;active.onerror=null;try{active.abort();}catch{}}
}
function stop(reason='Guide stopped. Your entered words remain in the fields below.') {
  stopCapture();window.speechSynthesis?.cancel();speaking=false;phase='idle';
  status(reason);render();window.medisafeVoice?.showFinalCheck();
}
function speak(text, language='en-IN') {
  stopCapture();window.speechSynthesis?.cancel();speaking=false;
  g('guidePrompt').textContent=text;
  if (!g('voiceConsent').checked) { status('Read and accept the speech-service notice to hear prompts. The written prompt remains available.'); render();return; }
  if(!window.speechSynthesis || !window.SpeechSynthesisUtterance){status('Read-aloud unavailable. Use the written questions and editable fields.');render();return;}
  const generation=token;
  const utterance=new SpeechSynthesisUtterance(text);utterance.lang=language;
  speaking=true;render();
  utterance.onend=()=>{if(generation!==token)return;speaking=false;render();status(phase==='done'?'Conversation complete. Check all fields, then use the final transcription checkbox and Add to my list.':'Your turn. Choose Answer by voice or type your answer. The microphone is not automatically activated.');};
  utterance.onerror=()=>{if(generation!==token)return;speaking=false;render();status('Could not speak this prompt. Read the question on screen and type or speak your answer.');};
  window.speechSynthesis.speak(utterance);
}
function ask() {
  phase='answer';candidate='';g('guideAnswer').value='';g('guideHeard').textContent='';
  speak(steps[index].question);render();
}
function receive(text) {
  if(!['answer','confirm'].includes(phase))return;
  text=text.trim();
  if(!text){status('No answer captured. Try again or type it.');render();return;}
  if(phase==='confirm'){
    const command=normalize(text);
    if(yes.has(command)){accept();return;}
    if(no.has(command)){ask();return;}
    status('I did not recognize an exact confirmation. Say yes or no, or use the confirmation buttons. No field was confirmed.');return;
  }
  if(steps[index].optional && unknown.has(normalize(text)))text='';
  if(!steps[index].optional && unknown.has(normalize(text))){status('The medicine name is unknown. Stop and ask a pharmacist; no medicine will be guessed.');stop('Medicine name needs pharmacist clarification. Nothing was saved automatically.');return;}
  if(text.length>g(steps[index].field).maxLength){status('That answer is too long. Shorten it yourself; the guide will not truncate the medicine words.');return;}
  candidate=text;phase='confirm';g('guideAnswer').value='';
  g('guideHeard').textContent=`I heard for ${steps[index].label}: ${candidate || 'unknown — pharmacist clarification needed'}`;
  speak(`I heard: ${candidate || 'unknown'}. Is that what you meant? Say yes or no on your next voice turn, or use the buttons.`,'en-IN');render();
}
function accept() {
  if(phase!=='confirm'||speaking||listening)return;
  try{window.medisafeVoice.setGuidedField(steps[index].field,candidate);}catch(error){status(error.message);return;}
  index+=1;
  if(index<steps.length){ask();return;}
  phase='done';candidate='';g('manualEntry').open=true;window.medisafeVoice.showFinalCheck();g('guideAnswer').value='';
  speak('Your draft is ready. Check every field below, correct any errors, then select the transcription confirmation and Add to my list. Nothing has been saved or medically approved.');
  status('Conversation complete. Final transcription checkbox and Add to my list are still required.');render();g('voiceName').focus();
}
function listen() {
  if(listening){stopCapture();status('Listening stopped. Partial audio was not accepted. Try again or type.');render();return;}
  if(!['answer','confirm'].includes(phase)||speaking)return;
  if(!g('voiceConsent').checked){status('Speech-service consent is required before using the microphone.');return;}
  if(window.medisafeHost.isBusy()){status('Wait for the current evidence request.');return;}
  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!Recognition){status('Recognition unavailable. Type an answer and choose Send answer.');return;}
  window.medisafeVoice.stopCapture();
  const generation=++token;
  let heard='';
  try{
    const active=new Recognition();capture=active;active.lang=g('voiceLanguage').value;
    active.continuous=false;active.interimResults=false;listening=true;render();status('Listening for this turn only. Speak your answer.');
    active.onresult=event=>{if(generation!==token)return;for(let i=event.resultIndex;i<event.results.length;i++)if(event.results[i].isFinal)heard+=event.results[i][0].transcript+' ';};
    active.onerror=()=>{if(generation!==token)return;stopCapture();render();status('Recognition failed or permission was denied. Type an answer instead; no successful speech result is assumed.');};
    active.onend=()=>{if(generation!==token)return;capture=null;listening=false;render();receive(heard);};
    active.start();
  }catch{stopCapture();render();status('Could not start recognition. Use the typed answer fallback.');}
}
g('guideStart').onclick=()=>{
  if(window.medisafeHost.isBusy()){status('Wait for the current request.');return;}
  if(['voiceName','voiceStrength','voiceInstructions'].some(id=>g(id).value.trim())){status('Your draft already contains words. Finish it or explicitly clear the draft before starting a new conversation.');return;}
  if(!g('voiceConsent').checked){status('Read the speech-provider notice and select consent to start the spoken guide. You can still type directly into the normal fields.');return;}
  window.medisafeVoice.stopCapture();index=0;ask();
};
g('guideListen').onclick=listen;
g('guideSend').onclick=()=>receive(g('guideAnswer').value);
g('guideUseAnswer').onclick=accept;
g('guideChangeAnswer').onclick=ask;
g('guideSkip').onclick=()=>{if(phase!=='answer'||!steps[index]?.optional||speaking||listening)return;candidate='';phase='confirm';accept();};
g('guideStop').onclick=()=>stop();
g('guideRepeat').onclick=()=>{if(phase==='answer')speak(steps[index].question);else if(phase==='confirm')speak(`I heard ${candidate||'unknown'}. Is that correct?`,'en-IN');};
g('voiceField').addEventListener('change',()=>{if(phase!=='idle')stop('Switched field selection. Guide stopped; existing draft words are retained.');});
for(const id of ['voiceName','voiceStrength','voiceInstructions'])g(id).addEventListener('input',()=>{if(phase!=='idle')stop('Fields edited directly. Guide stopped; check and save the draft normally.');});
g('voiceLanguage').addEventListener('change',()=>{if(phase!=='idle')stop('Language changed. Guide stopped; preserve or clear the draft before restarting.');});
g('voiceConsent').addEventListener('change',()=>{if(!g('voiceConsent').checked)stop('Speech consent withdrawn. Guide stopped.');});
for(const id of ['voiceResetDraft','voiceClear','voiceAdd'])g(id).addEventListener('click',()=>{if(phase!=='idle')stop('Guide stopped. Use the checked-entry controls below.');});
window.medisafeGuide={stop,isListening:()=>listening,isActive:()=>phase==='answer'||phase==='confirm'};
window.addEventListener('pagehide',()=>stopCapture());render();
}
