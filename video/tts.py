import asyncio, json, sys, edge_tts
import os
VOICE = os.environ.get("VOICE", "en-US-AndrewMultilingualNeural")
RATE = sys.argv[1] if len(sys.argv) > 1 else "+0%"
async def main():
    text = open("narration.txt").read().strip()
    c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    words, audio = [], bytearray()
    async for ch in c.stream():
        if ch["type"] == "audio": audio += ch["data"]
        elif ch["type"] == "WordBoundary": words.append(dict(t=ch["text"], start=ch["offset"]/1e7, dur=ch["duration"]/1e7))
    open("narration.mp3", "wb").write(audio)
    json.dump(words, open("words.json", "w"))
    print(len(words), "words; last ends at", round(words[-1]["start"]+words[-1]["dur"], 1), "s")
asyncio.run(main())
