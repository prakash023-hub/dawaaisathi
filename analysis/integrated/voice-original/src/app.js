const languageSelect = document.querySelector('#language');
const micButton = document.querySelector('#mic-button');
const micLabel = document.querySelector('#mic-label');
const micStatus = document.querySelector('#mic-status');
const transcript = document.querySelector('#transcript');
const confirmButton = document.querySelector('#confirm-button');
const reviewSection = document.querySelector('#review-section');
const confirmedList = document.querySelector('#confirmed-list');
const editButton = document.querySelector('#edit-button');
const speakButton = document.querySelector('#speak-button');
const copyButton = document.querySelector('#copy-button');
const downloadButton = document.querySelector('#download-button');
const clearButton = document.querySelector('#clear-button');
const toast = document.querySelector('#toast');

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let listening = false;
let finalTranscript = '';
let toastTimeout;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add('show');
  window.clearTimeout(toastTimeout);
  toastTimeout = window.setTimeout(() => toast.classList.remove('show'), 2400);
}

function setListening(isListening) {
  listening = isListening;
  micButton.classList.toggle('recording', isListening);
  micButton.setAttribute('aria-label', isListening ? 'Stop speaking' : 'Start speaking');
  micLabel.textContent = isListening ? 'Stop speaking' : 'Start speaking';
  if (isListening) micStatus.textContent = 'Listening. Say your medicine names, then tap Stop.';
}

function startListening() {
  if (!SpeechRecognition) {
    micStatus.textContent = 'Voice recognition is unavailable in this browser. Type here or use Wispr Flow dictation.';
    transcript.focus();
    return;
  }
  try {
    recognition = new SpeechRecognition();
    recognition.lang = languageSelect.value;
    recognition.continuous = true;
    recognition.interimResults = true;
    finalTranscript = transcript.value.trim();
    if (finalTranscript) finalTranscript += ' ';

    recognition.onstart = () => setListening(true);
    recognition.onresult = (event) => {
      let interim = '';
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const phrase = event.results[index][0].transcript;
        if (event.results[index].isFinal) finalTranscript += `${phrase.trim()} `;
        else interim += phrase;
      }
      transcript.value = `${finalTranscript}${interim}`.trimStart();
    };
    recognition.onerror = (event) => {
      const messages = {
        'not-allowed': 'Microphone permission is blocked. Allow microphone access, or type/use Wispr Flow.',
        'language-not-supported': 'This browser does not support that speech language. Try another language or type/use Wispr Flow.',
        'network': 'Speech recognition needs a network connection. You can type or use Wispr Flow instead.',
      };
      micStatus.textContent = messages[event.error] || 'Could not hear that clearly. Please try again or type the list.';
      setListening(false);
    };
    recognition.onend = () => {
      setListening(false);
      if (!micStatus.textContent.startsWith('Microphone') && !micStatus.textContent.startsWith('This browser') && !micStatus.textContent.startsWith('Speech recognition')) {
        micStatus.textContent = transcript.value.trim() ? 'Transcript ready. Review and correct it before continuing.' : 'Tap the button, speak, then tap Stop.';
      }
    };
    recognition.start();
  } catch (error) {
    micStatus.textContent = 'Could not start the microphone. Check browser permission or use Wispr Flow dictation.';
    setListening(false);
  }
}

function stopListening() {
  if (recognition && listening) recognition.stop();
  setListening(false);
}

micButton.addEventListener('click', () => {
  if (listening) stopListening();
  else startListening();
});

languageSelect.addEventListener('change', () => {
  const labels = { 'en-IN': 'English', 'ta-IN': 'Tamil', 'hi-IN': 'Hindi' };
  micStatus.textContent = `${labels[languageSelect.value]} selected. Tap the button to speak.`;
});

confirmButton.addEventListener('click', () => {
  const words = transcript.value.trim();
  if (!words) {
    showToast('Speak or type your medicine list first.');
    transcript.focus();
    return;
  }
  if (listening) stopListening();
  confirmedList.textContent = words;
  reviewSection.classList.remove('hidden');
  reviewSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
});

editButton.addEventListener('click', () => {
  reviewSection.classList.add('hidden');
  transcript.focus();
  document.querySelector('.workspace').scrollIntoView({ behavior: 'smooth', block: 'start' });
});

speakButton.addEventListener('click', () => {
  if (!('speechSynthesis' in window) || !window.SpeechSynthesisUtterance) {
    showToast('Read-aloud is unavailable in this browser.');
    return;
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(confirmedList.textContent);
  utterance.lang = languageSelect.value;
  utterance.onstart = () => { speakButton.disabled = true; speakButton.textContent = 'Speaking…'; };
  utterance.onend = () => { speakButton.disabled = false; speakButton.innerHTML = '<span aria-hidden="true">◖</span> Read this aloud'; };
  utterance.onerror = () => { speakButton.disabled = false; speakButton.innerHTML = '<span aria-hidden="true">◖</span> Read this aloud'; showToast('Read-aloud could not start on this device.'); };
  window.speechSynthesis.speak(utterance);
});

copyButton.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(confirmedList.textContent);
    showToast('Your list has been copied.');
  } catch (error) {
    showToast('Copy is unavailable. You can select and copy the list.');
  }
});

downloadButton.addEventListener('click', () => {
  const report = [
    'DawaaiSathi — pharmacist review note',
    '',
    'Patient-reported medicine list (not verified):',
    confirmedList.textContent,
    '',
    'Questions to review with a pharmacist:',
    '1. Can you confirm each medicine name and strength?',
    '2. Can you check that these instructions match my prescription?',
    '3. Is there anything else I should add to this list?',
    '',
    'This note records the user’s words. It is not medical advice.',
  ].join('\n');
  const file = new Blob([report], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(file);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'dawaaisathi-pharmacist-review.txt';
  document.body.append(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  showToast('Your review note has been downloaded.');
});

clearButton.addEventListener('click', () => {
  transcript.value = '';
  confirmedList.textContent = '';
  reviewSection.classList.add('hidden');
  window.speechSynthesis?.cancel();
  micStatus.textContent = 'List cleared. Tap the button to start again.';
  document.querySelector('.workspace').scrollIntoView({ behavior: 'smooth', block: 'start' });
});
