#!/usr/bin/env python3
"""Build one explainer video from a JSON script.

Usage:
  python3 make_video.py VIDEO_JSON OUT_DIR [--stills]

Pipeline: append the AITourChina.com call to action -> Kokoro TTS per scene ->
timeline + captions + narration track -> Playwright frame render -> ffmpeg ->
compress the final MP4 to fit the Google Drive connector's upload limit.

--stills renders one PNG per scene (contact sheet: OUT_DIR/<slug>_sheet.png)
without encoding the video, for a fast layout check.
"""
import json, os, re, subprocess, sys, shutil
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
MODEL_DIR = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache" / "kokoro"))
VOICE = os.environ.get("KOKORO_VOICE", "am_michael")
MAX_BYTES = int(os.environ.get("MAX_VIDEO_BYTES", 2_900_000))  # Drive connector limit is ~3.1 MB
PRE, POST = 0.5, 0.7

CTA_TEXT = ("If you want to learn more about the AI and robotics scene here in China, "
            "please go to AITourChina.com.")

# Written form -> how Kokoro should say it. Applied to narration when a scene has no "speak".
SAY = [
    ("AITourChina.com", "AI Tour China dot com"),
    ("UBTech", "U B Tech"), ("UBTECH", "U B Tech"), ("XPeng", "X Peng"), ("NIO", "Nee-oh"),
    ("BYD", "B Y D"), ("SMIC", "S M I C"), ("CATL", "C A T L"), ("SCMP", "S C M P"),
    ("DeepSeek", "Deep Seek"), ("HBM", "H B M"), ("GPU", "G P U"), ("GPUs", "G P Us"),
    ("NPU", "N P U"), ("EV", "E V"), ("EVs", "E Vs"), ("LLM", "L L M"),
    ("FP8", "F P 8"), ("FP4", "F P 4"), ("FP16", "F P 16"), ("TOPS", "tops"),
    ("US$", "US dollars "), ("RMB", "R M B"), ("km/h", "kilometers per hour"),
    # Chinese names and places Kokoro tends to mangle (phonetic spellings)
    ("Xing4.1", "Shing 4.1"), ("Xing4.0", "Shing 4.0"), ("Qwen", "Chwen"), ("Xi Jinping", "Shee Jin-ping"), ("Li Qiang", "Lee Chyahng"), ("Xing", "Shing"),
    ("Xingchen", "Shing-chen"), ("Shenzhou", "Shen-joe"), ("Tiangong", "Tyen-gong"), ("Jiuquan", "Jyo-chwen"),
    ("Xichang", "Shee-chahng"), ("Taiyuan", "Tie-yuen"), ("Wenchang", "Wen-chahng"), ("Zhenwu", "Jen-woo"),
    ("Bailian", "Bai-lyen"), ("Hua Hong", "Hwah Hong"), ("Yangwang", "Yahng-wahng"), ("Dingyao", "Ding-yow"),
    ("Zeekr", "Zeeker"), ("Xiaomi", "Shao-mee"), ("Zhipu", "Jee-poo"), ("Hangzhou", "Hahng-joe"),
    ("Shenzhen", "Shen-jen"), ("Guangzhou", "Gwahng-joe"), ("Chongqing", "Chong-ching"),
    ("Hefei", "Huh-fay"), ("Suzhou", "Soo-joe"), ("Tsinghua", "Ching-hwah"),
    ("Doubao", "Doe-bao"), ("Moonshot", "Moonshot"), ("SK Hynix", "S K Hynix"), ("ISSCC", "I S S C C"),
    ("LTPO", "L T P O"), ("OTA", "O T A"), ("IONIQ", "Ionic"), ("LiDAR", "lidar"), ("eVTOL", "e-V-tol"),
]
WORD_EDGE = r"(?<![A-Za-z0-9]){}(?![A-Za-z0-9])"


def speakable(text):
    out = text
    for a, b in SAY:
        out = re.sub(WORD_EDGE.format(re.escape(a)), b, out)
    out = re.sub(r"\$(\d[\d,\.]*)\s*(billion|million|trillion)", r"\1 \2 dollars", out)
    out = re.sub(r"\$(\d[\d,\.]*)", r"\1 dollars", out)
    out = re.sub(r"¥\s?(\d[\d,\.]*)\s*(billion|million|trillion)?", lambda m: f"{m.group(1)} {m.group(2) or ''} yuan", out)
    out = re.sub(r"(\d)%", r"\1 percent", out)
    return out.replace("**", "")


def ensure_model():
    need = [("kokoro-v1.0.onnx", 300_000_000), ("voices-v1.0.bin", 25_000_000)]
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, size in need:
        p = MODEL_DIR / name
        if not p.exists() or p.stat().st_size < size:
            url = f"https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/{name}"
            print("downloading", url, flush=True)
            subprocess.check_call(["curl", "-sSfL", "-o", str(p), url])


def tts(scenes, workdir):
    import soundfile as sf
    from kokoro_onnx import Kokoro
    ensure_model()
    k = Kokoro(str(MODEL_DIR / "kokoro-v1.0.onnx"), str(MODEL_DIR / "voices-v1.0.bin"))
    durs = []
    for i, s in enumerate(scenes):
        a, sr = k.create(s["speak"], voice=VOICE, speed=float(os.environ.get("KOKORO_SPEED", 1.0)), lang="en-us")
        sf.write(workdir / f"s{i}.wav", a, sr)
        durs.append(len(a) / sr)
    return durs


def captions(text, dur):
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", text.replace("**", "")) if x.strip()]
    # split very long sentences at commas so captions stay at most two lines
    parts = []
    for s in sents:
        if len(s) > 120 and "," in s:
            chunks, cur = [], ""
            for piece in s.split(","):
                cand = (cur + "," + piece) if cur else piece
                if len(cand) > 95 and cur:
                    chunks.append(cur + ","); cur = piece.strip()
                else:
                    cur = cand
            chunks.append(cur)
            parts += [c.strip() for c in chunks if c.strip()]
        else:
            parts.append(s)
    tot = sum(len(p) for p in parts) or 1
    t, caps = PRE, []
    for p in parts:
        d = dur * len(p) / tot
        caps.append({"t0": t, "t1": t + d, "text": p}); t += d
    return caps


def main():
    vpath, out = Path(sys.argv[1]), Path(sys.argv[2])
    stills = "--stills" in sys.argv
    video = json.loads(vpath.read_text())
    slug = video.get("slug") or re.sub(r"[^a-z0-9]+", "-", video["title"].lower()).strip("-")[:60]
    out.mkdir(parents=True, exist_ok=True)
    work = out / f".work_{slug}"; work.mkdir(exist_ok=True)

    scenes = [s for s in video["scenes"] if s.get("type") != "cta"]
    srcs = video.get("sources")
    scenes.append({"type": "cta", "narration": CTA_TEXT,
                   "sources": " · ".join(srcs) if isinstance(srcs, list) else srcs})
    for s in scenes:
        s["speak"] = s.get("speak") or speakable(s["narration"])
    video["scenes"] = scenes

    durs = tts(scenes, work)
    t, tl = 0.0, []
    for s, d in zip(scenes, durs):
        tl.append({"start": t, "end": t + PRE + d + POST, "caps": [] if s["type"] == "cta" else captions(s["narration"], d)}); t += PRE + d + POST
    print(f"{slug}: {len(scenes)} scenes, {t:.1f}s", flush=True)
    timeline = {"scenes": tl}
    (work / "video.json").write_text(json.dumps(video))
    (work / "timeline.json").write_text(json.dumps(timeline))

    # narration track
    inputs = sum([["-i", str(work / f"s{i}.wav")] for i in range(len(scenes))], [])
    filt = ";".join(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,adelay={int(PRE*1000)}:all=1,apad=pad_dur={POST}[x{i}]" for i in range(len(scenes)))
    filt += ";" + "".join(f"[x{i}]" for i in range(len(scenes))) + f"concat=n={len(scenes)}:v=0:a=1[o]"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", filt, "-map", "[o]", str(work / "narration.wav")])

    render = ["node", str(SKILL / "scripts" / "render.js"), str(SKILL / "template" / "video.html"),
              str(work / "video.json"), str(work / "timeline.json"), str(work / "narration.wav")]
    if stills:
        times = ",".join(f"{max(s['start']+0.5, s['end']-1.0):.2f}" for s in tl)
        subprocess.check_call(render + [str(work / "still"), "--stills", times])
        n = len(tl); cols = 4 if n > 4 else n; rows = (n + cols - 1) // cols
        ins = sum([["-i", str(work / f"still_{i}.png")] for i in range(n)], [])
        layout = "|".join(f"{(i%cols)*1280}_{(i//cols)*720}" for i in range(n))
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex",
                               f"xstack=inputs={n}:layout={layout}:fill=black,scale={cols*320}:-1", str(out / f"{slug}_sheet.png")] if n > 1 else
                              ["ffmpeg", "-y", "-loglevel", "error", *ins, "-vf", "scale=640:-1", str(out / f"{slug}_sheet.png")])
        print("sheet:", out / f"{slug}_sheet.png"); return

    master = work / "master.mp4"
    subprocess.check_call(render + [str(master)])
    final = out / f"{slug}.mp4"
    for crf, scale in [(26, None), (29, None), (32, None), (35, None), (32, "960:540"), (36, "960:540")]:
        vf = ["-vf", f"scale={scale}"] if scale else []
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(master), *vf, "-c:v", "libx264", "-preset", "slow",
                               "-tune", "stillimage", "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-ac", "1",
                               "-movflags", "+faststart", str(final)])
        size = final.stat().st_size
        print(f"crf {crf} {scale or '1280x720'}: {size/1e6:.2f} MB", flush=True)
        if size <= MAX_BYTES:
            break
    else:
        sys.exit(f"ERROR: {final} is still over {MAX_BYTES} bytes")
    shutil.copy(master, out / f"{slug}_full.mp4") if os.environ.get("KEEP_MASTER") else None
    print("final:", final, f"{size/1e6:.2f} MB", f"{t:.1f}s")


if __name__ == "__main__":
    main()
