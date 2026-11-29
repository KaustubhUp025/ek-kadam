# Ek Kadam (one step)

A voice-first homework co-pilot for autistic children doing Indian school homework.
It helps a child start, stay with and finish **their own** answer. It never supplies the answer.

Built for the Scaler × Wispr Flow hackathon, "India Runs on Voice", theme: Inclusive education.

> **Status: work in progress.** The rules engine, card format and API are in place.
> The screens, Docker setup and AI service are being added.

## How a turn works

1. The child taps **Start** and speaks, using Wispr Flow's hands-free shortcut if available.
2. While they speak, a five-state controller decides what to do: keep waiting, offer picture
   choices (echoed speech), bring them back to the question (drift), open one hint
   (asking for the answer), or capture the attempt.
3. The child copies their own words into their notebook.
