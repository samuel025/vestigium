# The demo video (2:45)

Built by script, so it can be re-made whenever the app changes.

| File | What it does |
|---|---|
| `narration.txt` | The voice-over, written as one continuous take |
| `tts.py` | Microsoft neural voice (Andrew by default, set `VOICE=` to change; via `edge-tts`), one request so the delivery flows; saves word timings to `words.json` |
| `director.js` | Overlay injected into the real pages: spotlight, labels, gliding cursor, captions, cards |
| `record.py` | Drives the real app in Chrome, with every cursor move, scroll and spotlight timed to the words; captures 1080p frames |
| `assemble.py` | Frames + voice + a soft ambient pad -> `vestigium-demo.mp4` (1080p30, -16 LUFS) |

```bash
cd video
uv run --with edge-tts python tts.py "-2%"                  # narration.mp3 + words.json
uv run --with playwright python record.py preview           # stills at every cue, to check framing
uv run --with playwright python record.py record            # the real-time take (~3 min)
python assemble.py                                          # -> vestigium-demo.mp4
```
