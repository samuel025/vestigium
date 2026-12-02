"""Frames (CDP screencast) + Ava's narration + a soft ambient pad -> vestigium-demo.mp4"""
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(f"{HERE}/timeline.json")); t0, LEAD, END, ts = tl["t0"], tl["lead"], tl["end"], tl["ts"]
TOTAL = LEAD + END + 3.2
n = len(ts); rel = [max(0.0, t - t0) for t in ts]
# the last frame at or before t0 stands in for time 0; frames after TOTAL are dropped
keep = [i for i in range(n) if rel[i] < TOTAL]
first = max([i for i in keep if ts[i] <= t0] or [keep[0]])
keep = [i for i in keep if i >= first]
with open(f"{HERE}/list.txt", "w") as f:
    for k, i in enumerate(keep):
        nxt = rel[keep[k + 1]] if k + 1 < len(keep) else TOTAL
        cur = 0.0 if k == 0 else rel[i]
        f.write(f"file 'frames/{i:06d}.jpg'\nduration {max(0.001, nxt - cur):.4f}\n")
    f.write(f"file 'frames/{keep[-1]:06d}.jpg'\n")
print(len(keep), "frames kept; total", round(TOTAL, 1), "s")

# a soft A-major pad: low sines, slow tremolo, warm low-pass, a little room echo, very quiet under the voice
pad = ("aevalsrc='0.55*sin(2*PI*110*t)+0.38*sin(2*PI*164.81*t)+0.30*sin(2*PI*220*t)+0.20*sin(2*PI*277.18*t)+0.14*sin(2*PI*329.63*t)':"
       f"d={TOTAL + 2}:s=44100,tremolo=f=0.11:d=0.35,lowpass=f=1100,aecho=0.8:0.88:90|170:0.35|0.25,loudnorm=I=-37:LRA=5:TP=-6,"
       f"afade=t=in:st=0:d=3,afade=t=out:st={TOTAL - 4:.1f}:d=4")
fc = (f"[0:v]fps=30,format=yuv420p,fade=t=out:st={TOTAL - 1.1:.2f}:d=1.1[v];"
      f"[1:a]aresample=44100,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:LRA=6:TP=-1.5,adelay={int(LEAD * 1000)}|{int(LEAD * 1000)}[voice];"
      f"[2:a]anull[pad];[voice][pad]amix=inputs=2:normalize=0:duration=longest,atrim=0:{TOTAL:.2f},afade=t=out:st={TOTAL - 1.1:.2f}:d=1.1[a]")
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stats", "-f", "concat", "-safe", "0", "-i", f"{HERE}/list.txt", "-i", f"{HERE}/narration.mp3",
       "-f", "lavfi", "-i", pad, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
       "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{TOTAL:.2f}", f"{HERE}/vestigium-demo.mp4"]
subprocess.run(cmd, cwd=HERE, check=True)
print("done ->", f"{HERE}/vestigium-demo.mp4")
