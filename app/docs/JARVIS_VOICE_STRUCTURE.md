# Jarvis-style voice assistant: structure (plan only, nothing running)
Status: design only. No microphone, no calls, no telephony route, nothing implemented.
Pipeline: wake word/push-to-talk (browser) -> speech-to-text -> intent router (CEO rules) -> role task queue -> answer text -> text-to-speech -> browser audio.
Rules: the assistant always says it is an AI; it never calls or messages anyone as the owner without an approval card; no recording stored without consent; voice replies come from real task status only.
Components and honest status: browser mic capture (Web Speech API, not built), STT/TTS (provider not chosen, free browser engines only after terms check), router (exists: bridge/ceo.py keyword rules), queue/worker (exists, tested), status source (exists: tasks.json, roster_state.json).
First buildable step: a browser page with push-to-talk that sends text to the task queue and reads back the status line. Needs no keys.
