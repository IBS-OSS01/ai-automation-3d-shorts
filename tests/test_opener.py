"""Title page: length, no lost story frames, sound in step with the picture, chapters moved back.
Run: python tests/test_opener.py"""
import os
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent.opener import Opener, jingle, shift  # noqa: E402


def tl(lead):
    return {"fps": 24, "title": "A robot that learns #Shorts", "segs": [{"t0": lead}]}


for lead in (0.0, 0.1, 0.3, 1.0, 5.0):
    op = Opener(tl(lead))
    assert op.topic == "A robot that learns"
    assert 2.0 <= op.frames / 24 <= 3.0
    assert op.solo + op.overlap == op.frames and op.solo >= 0
    drawn = range(-op.solo, 300)
    story = [f for f in drawn if not op.alone(f)]
    assert story[0] >= 0 and story[-1] == 299  # never asks for a frame before the story starts
    assert op.frames / 24 <= op.shift + lead + 1e-6 or lead < 0.1  # the page is gone before the first word
    d = tempfile.mkdtemp()
    p = os.path.join(d, "mix.wav")
    x = np.zeros(24000 * 5, np.int16)
    x[24000 * 4] = 30000  # a click 4 s into the story
    with wave.open(p, "w") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(24000), w.writeframes(x.tobytes())
    with wave.open(op.audio(p)) as w:
        y = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    assert abs(len(y) / 24000 - (5 + op.shift)) < 0.001
    tail = np.abs(y[24000 * 3:].astype(int))
    if lead <= 1:
        assert abs((24000 * 3 + tail.argmax()) / 24000 - (4 + op.shift)) < 0.001
assert abs(shift(tl(1.0)) - Opener(tl(1.0)).shift) < 1e-9
j = jingle()
assert np.abs(j).max() <= 0.61 and len(j) / 24000 <= 2.6
from longform import chapters_text  # noqa: E402
t = tl(1.0)
t["segs"] = [{"t0": 1.0, "point": {"chapter": 1, "chapter_start": True, "chapter_title": "Intro"}},
             {"t0": 60.0, "point": {"chapter": 2, "chapter_start": True, "chapter_title": "Step 1"}}]
assert chapters_text(t).splitlines() == ["0:00 Intro", "1:01 Step 1"], chapters_text(t)
print("opener tests passed")
