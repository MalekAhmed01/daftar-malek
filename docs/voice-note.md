# Voice to text for the daily sheet (#287)

**Status: not built.** Kept here so it is not forgotten.

## What is wanted
Press, speak, and the words are written into the sheet's line about the day. No audio is stored. No payment.

## Proposed
- A microphone button in the sheet records in the browser (with the browser's own noise suppression and gain control).
- A Supabase Edge Function sends the audio to Groq's Whisper on its free plan and returns the text. The key is a function secret, never in the page or the repository.
- The text lands in the line's box, where it can be corrected. The audio is dropped.

## To settle before building
- **The voice leaves the user's devices.** It goes to Groq, which speaks about their day. This needs the owner's clear yes. Groq says it keeps no inference data by default,
  may log it for up to 30 days for errors or abuse, and offers Zero Data Retention to all accounts: turn it on. Its page on data says nothing about training
  (<https://console.groq.com/docs/your-data>, read 2026-12-30).
- Free plan limits were not confirmed from an official source; check them in the account's Limits page. Other users of the app would share them.
- Accuracy on colloquial Arabic is untested: try a real sample first.
- It needs a connection.

## Other ways looked at
- Keeping the recording: rejected, storage is limited.
- Whisper in the phone's browser: large download; no evidence it runs well on an iPhone.
- The browser's speech recognition: free and stores nothing, but reports say it can hang silently on iOS.
- The keyboard's own microphone: works today with no code; the line's box holds only 160 characters.
