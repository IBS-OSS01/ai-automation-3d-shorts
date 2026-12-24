"""Build one sample Short from a script JSON.

    python make_sample.py sample_script.json out.mp4 [--tts piper|edge]
"""
import asyncio
import json
import os
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from agent import engine as E  # noqa: E402

SR = 24000
GAP = 0.35


def tts(text_, path, mode):
    tmp = path + ".raw"
    if mode == "edge":
        import time

        import edge_tts
        voices = ["en-US-AndrewNeural"] * 4 + ["en-US-BrianNeural", "en-US-GuyNeural"]
        for i, v in enumerate(voices):  # the Edge voice service sometimes drops a request; retry
            try:
                asyncio.run(edge_tts.Communicate(text_, v, rate=os.environ.get("VOICE_RATE", "+6%")).save(tmp + ".mp3"))
                if os.path.getsize(tmp + ".mp3") > 1000:
                    break
            except Exception as e:
                print(f"  voice try {i + 1} failed: {e.__class__.__name__}")
            time.sleep(5 * (i + 1))
        else:
            raise RuntimeError("Edge voice failed 6 times")
        src = tmp + ".mp3"
    else:
        model = os.environ.get("PIPER_MODEL", "/tmp/piper/en-us-ryan-high.onnx")
        subprocess.run([sys.executable, "-m", "piper", "-m", model, "-f", tmp + ".wav", "--length_scale", "0.92"],
                       input=text_.encode(), check=True, capture_output=True)
        src = tmp + ".wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ac", "1", "-ar", str(SR), path], check=True)
    return path


def read(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def music(total, seed=3, chords=None, beat=0.5):
    """Soft synth pad + light beat, generated so there are no licensing worries."""
    t = np.arange(int(total * SR)) / SR
    chords = chords or [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 329.63)]
    out = np.zeros_like(t)
    bar = 2.0
    for k, ch in enumerate(chords * int(total / (bar * 4) + 2)):
        s0 = k * bar
        if s0 > total:
            break
        m = (t >= s0) & (t < s0 + bar + 0.3)
        tt = t[m] - s0
        envl = np.minimum(1, tt / 0.3) * np.exp(-tt * 0.4)
        for f in ch:
            out[m] += 0.05 * envl * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt))
    for b in np.arange(0, total, beat):
        m = (t >= b) & (t < b + 0.12)
        tt = t[m] - b
        out[m] += 0.12 * np.sin(2 * np.pi * (90 - 300 * tt) * tt) * np.exp(-tt * 40)
        if int(b / beat) % 2 == 1:
            rng = np.random.default_rng(int(b * 100))
            mh = (t >= b) & (t < b + 0.04)
            out[mh] += 0.03 * rng.standard_normal(mh.sum()) * np.exp(-(t[mh] - b) * 90)
    return out


def whoosh(n):
    rng = np.random.default_rng(1)
    x = rng.standard_normal(n)
    x = np.convolve(x, np.ones(30) / 30, mode="same")
    envl = np.sin(np.linspace(0, np.pi, n)) ** 2
    return 0.25 * x * envl


def build(script, out_path, mode="piper"):
    work = os.path.splitext(out_path)[0] + "_work"
    os.makedirs(work, exist_ok=True)
    lines = [("hook", script["hook"], None)] + [("point", p["say"], p) for p in script["points"]] + \
            [("cta", script["cta"], None)]
    t = 0.6
    segs, clips = [], []
    for i, (kind, line, p) in enumerate(lines):
        wp = tts(line, os.path.join(work, f"v{i}.wav"), mode)
        env, dur = E.wav_env(wp)
        segs.append(dict(kind=kind, t0=t, t1=t + dur, env=env, words=E.word_times(line, t, dur), point=p))
        clips.append((t, read(wp)))
        t += dur + GAP
    total = t + 1.4
    for a, b in zip(segs, segs[1:]):
        a["t_next"] = b["t0"]
    # mix audio
    mix = music(total)
    for t0, x in clips:
        i0 = int(t0 * SR)
        mix[i0:i0 + len(x)] += x * 1.0
        # duck music under voice
    duck = np.ones_like(mix)
    for s in segs:
        duck[int(s["t0"] * SR):int(s["t1"] * SR)] = 0.45
    duck = np.convolve(duck, np.ones(2400) / 2400, mode="same")
    voice = np.zeros_like(mix)
    for t0, x in clips:
        i0 = int(t0 * SR)
        voice[i0:i0 + len(x)] += x
    mus = (mix - voice) * duck
    for s in segs:
        if s["kind"] == "point":
            i0 = max(0, int((s["t0"] - 0.35) * SR))
            w = whoosh(int(0.5 * SR))
            mus[i0:i0 + len(w)] += w[: len(mus) - i0]
    final = voice + mus
    final = final / max(1.0, np.abs(final).max() * 1.05)
    ap = os.path.join(work, "mix.wav")
    with wave.open(ap, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((final * 32767).astype(np.int16).tobytes())
    short = E.Short(script, segs, total)
    E.render(short, out_path, ap)
    return out_path, total


if __name__ == "__main__":
    mode = "edge" if "--tts" in sys.argv and sys.argv[sys.argv.index("--tts") + 1] == "edge" else "piper"
    with open(sys.argv[1], encoding="utf-8") as f:
        sc = json.load(f)
    print(build(sc, sys.argv[2], mode))
