# DawaaiSathi

DawaaiSathi helps older adults and caregivers prepare a patient-reported medicine list to review with a pharmacist. The user speaks, checks the transcript, corrects anything the browser heard incorrectly, and gets a copyable or downloadable review note.

This hackathon prototype does not identify active ingredients, assess medicine combinations, diagnose, or recommend doses or schedules.

## Run with Docker Compose

```sh
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080). The app has no API keys or backend dependencies. Stop the service with `Ctrl+C`.

## Voice input

The microphone uses the browser's Web Speech API when available. Speech language availability varies by browser and device. If recognition is unavailable, use the editable text area or Wispr Flow dictation. The transcript must be reviewed before continuing. Browser speech recognition may send audio to a remote recognition service; use fictional demo input, not real patient details.

## Safety and privacy

- The app repeats the user's own words and does not infer medicine names, ingredients, strengths, or instructions.
- The pharmacist review card contains generic verification questions only.
- The app does not send or save the list to an application server. It remains in the page until you clear it or close/reload the page.
- This is a hackathon prototype, not a medical device or source of medical advice.

## Demo flow

1. Choose a speaking language and tap **Start speaking**.
2. Speak a fictional medicine list; allow microphone access if prompted.
3. Correct the transcript and select **Review my list**.
4. Read it aloud, copy it, or download a pharmacist review note.
5. Clear the list before the next demo.

Use Wispr Flow to dictate build instructions while developing. End users can also use Wispr Flow dictation in the editable input if browser speech recognition is unavailable.
