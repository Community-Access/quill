"""Original, offline rehearsal material for Capture's monitor.

Construct on the playback worker. Supply its shared frame clock to render()
and apply the same gain, pan and transport fades as other monitor inputs.
This module only returns PCM in memory. It opens no devices or recording routes.
"""

from __future__ import annotations

import base64
import math
import random
import struct
import sys
import zlib
from array import array
from functools import lru_cache

SAMPLE_RATE = 48_000
SAMPLE_CHOICES = (("music", "Music sample"), ("speech", "Speech sample"))
_FRAME = struct.Struct("<hh")
_FADE = SAMPLE_RATE // 100
_SYNTH_RATE = 12_000


class SampleLoop:
    """Stateless stereo signed 16-bit little-endian sample on a 48 kHz clock."""

    def __init__(self, kind: str) -> None:
        self._pcm = _material(kind)
        self.frames = len(self._pcm) // _FRAME.size

    def render(self, start: int, frames: int, *, loop: bool = True) -> bytes:
        """Read exactly frames, repeating at the seam or ending in silence."""
        if start < 0 or frames < 0:
            raise ValueError("Frame positions and counts must be non-negative.")
        if loop:
            offset = (start % self.frames) * _FRAME.size
            size = frames * _FRAME.size
            first = self._pcm[offset : offset + size]
            whole, tail = divmod(size - len(first), len(self._pcm))
            return first + self._pcm * whole + self._pcm[:tail]

        stop = min(start + frames, self.frames)
        block = bytearray(self._pcm[start * _FRAME.size : stop * _FRAME.size])
        # Fade only the natural end, even if a block stops part way through
        # the fade. Repeated playback keeps the continuous musical tail.
        for index in range(max(start, self.frames - _FADE), stop):
            offset = (index - start) * _FRAME.size
            sample, _ = _FRAME.unpack_from(block, offset)
            value = round(sample * (self.frames - index - 1) / _FADE)
            _FRAME.pack_into(block, offset, value, value)
        return bytes(block).ljust(frames * _FRAME.size, b"\0")


@lru_cache(maxsize=3)
def _material(kind: str) -> bytes:
    if kind == "music":
        return _stereo(_music(), _SYNTH_RATE, 6400)
    if kind == "speech":
        return _stereo(_speech(), 8000, 8000)
    if kind == "test":
        chime = [0.0] * (5 * _SYNTH_RATE // 4)
        _add(chime, 0, _note(440.0, 0.40), 1.0)
        _add(chime, _SYNTH_RATE * 9 // 20, _note(660.0, 0.75), 0.9)
        return _stereo(chime, _SYNTH_RATE, 4200)
    raise ValueError("Unknown rehearsal sample.")


def _stereo(samples: list[float], rate: int, peak: int) -> bytes:
    """Interpolate across the wrap, leaving room for the mixer's +6 dB."""
    scale = peak / max(map(abs, samples))
    stride = SAMPLE_RATE // rate
    pcm = array("h", [0]) * (2 * stride * len(samples))
    following = samples[1:] + samples[:1]
    for phase in range(stride):
        weight = phase / stride
        mono = array(
            "h",
            (
                round((a + (b - a) * weight) * scale)
                for a, b in zip(samples, following, strict=True)
            ),
        )
        pcm[2 * phase :: 2 * stride] = mono
        pcm[2 * phase + 1 :: 2 * stride] = mono
    if sys.byteorder == "big":
        pcm.byteswap()
    return pcm.tobytes()


def _note(frequency: float, duration: float) -> list[float]:
    """A soft attack, warm second harmonic and smooth release."""
    count = round(duration * _SYNTH_RATE)
    step = math.tau * frequency / _SYNTH_RATE
    attack = _SYNTH_RATE // 80
    return [
        min(1.0, i / attack)
        * (1 - i / count) ** 2
        * (math.sin(step * i) + 0.18 * math.sin(2 * step * i))
        for i in range(count)
    ]


def _add(track: list[float], start: int, sound: list[float], level: float) -> None:
    # Wrap decays into the first bar rather than cutting the last chord off.
    for i, value in enumerate(sound, start):
        track[i % len(track)] += value * level


def _music() -> list[float]:
    """Eight bars in D major at 80 bpm, with bass, keys and brushed offbeats."""
    # Bass, then three upper voices, in MIDI note numbers.
    score = (
        (38, 66, 69, 73),
        (35, 62, 66, 69),
        (31, 59, 62, 69),
        (33, 61, 64, 66),
        (40, 67, 71, 74),
        (42, 66, 69, 73),
        (31, 62, 66, 71),
        (33, 61, 64, 67),
    )
    beat = 3 * _SYNTH_RATE // 4
    bar = beat * 4
    track = [0.0] * (bar * len(score))
    notes = {
        midi: _note(440 * 2 ** ((midi - 69) / 12), 1.65 if midi < 48 else 1.35)
        for midi in {pitch for chord in score for pitch in chord}
    }
    noise = random.Random(4163)
    length = _SYNTH_RATE // 7
    brush = [noise.uniform(-1, 1) * math.sin(math.pi * i / length) ** 2 for i in range(length)]
    for index, (bass, low, mid, high) in enumerate(score):
        downbeat = index * bar
        _add(track, downbeat, notes[bass], 0.78)
        _add(track, downbeat + 2 * beat, notes[bass], 0.52)
        for eighth, pitch in ((0, low), (2, mid), (3, high), (5, mid), (7, low)):
            _add(track, downbeat + eighth * beat // 2, notes[pitch], 0.38)
        for eighth in (1, 3, 5, 7):
            _add(track, downbeat + eighth * beat // 2, brush, 0.055)
    return track


def _speech() -> list[float]:
    """Decode the bundled G.711 μ-law phrase with a quiet pause at the seam."""
    raw = zlib.decompress(base64.b64decode(_SPEECH))
    pause = [0.0] * 800
    voice = pause.copy()
    for byte in raw:
        code = byte ^ 0xFF
        magnitude = (((code & 15) * 8 + 132) << ((code >> 4) & 7)) - 132
        voice.append(float(-magnitude if code & 128 else magnitude))
    return voice + pause


# Original phrase synthesized once locally using FFmpeg's Flite filter.
# Regenerate with the following command, then zlib.compress(data, 9) and Base64:
# ffmpeg -f lavfi -i "flite=text='Speech sample. A clear blue sky.':voice=slt" -ar 8000 -f mulaw -
# Embedded so packaged and portable builds need no TTS voice, codec or separate data path.
_SPEECH = b"""
eNptvPdDVMu2Lvr7O2evaECgm5xzEERAzBHQtcySzEqOHWf4F967d5+911pKztCR0ECTkahIMKOomBPQxM5zzr6jZoO69n0l
IKFm1ahRo0aNb9Q3y2L5vjDog4FisZAkaf0d+p9ki2XtNwyJ6n0r7J8JAj5wAsdxAr5FzZAMaou2oP/Y6jRNU9YC37FPss/B
Y/AcfGW7tD6FPkmGhkco9BB8s1YfNY/hOIaJMQxDP5AEKxXDsHVAMlZM8qvUBPyI+rGwHWE4gX4JUrENm1HbSBqKYdA3lJky
m00mk9lshP/hBwqNDnUoFosxEfyD8SE5UXfoYTNFm9B44MNC0ySS0GJhNbEmJDyGranEKqO1WLu1as+qZTRii+WrrgnyW7FY
P6yTQbJqtha2FmqWRmIjwZHoZvOahumvU8POCygMxLEWJBRSHmmdGIZmP5CGUR8EOy34145YIb7O4dfCToqFWRf5q4Gsj4Cw
zi2+1obFKikoDQlrXhPUqgaLtUerlCCe9R+2JiYrwbpp0l/NzsLqjrTa6Fr3azIwa/ZJf9W4dXyWbx2hrtj/iDU9rFmnee3z
q5VaH1l/iH0C/6oWcm0l0H8rVvmY9fn6/llrf2yP1mkzGY0GazEaYfooiu2QtR6xWMQWdsIwtkfGKidNfZOSlZO1cXJdUnbC
v7MRcm2NMGuLi9UT+TcT+7pA0RJYmxzzug4sX1tm7fo7LaxN+t8mxmrT5LozQWuY+qpa6puCmPXpWtcg8zf9IWO0Wi9OWPuE
CcPwrzZBfB0W24+F+W590cyacX4nk/VjbbmtKeB70/2qDGLt3/raW3+GZFe3VSYSX1sgJPJbxLqzI2kQGv0OaQnDYdrEyKJh
AEjFJI36oRnWq4CMBGEhcNQeww5QJMIxMTgshqCReRAwBNZDWcxogISFxqEitM0QGPyIU+CZrGsWZ0BahjTTJIWZMRokpy04
Y4Ef19ebmYTfwi/EZhEjJiieUUARYpPAjCNfCPXMOEUTJtpiJuFXFGkmjCKLCTOglvWEicIMBGHGoRWjhcbMIDllpE0mGodG
GbERJ2gxdEzQGKjFVKAXGkl8VainaFxMiwkRgwtMIoIxgBUwYhFtwYQUITTzVzHxSp7eghmFMCKST+GMmWdgxJSYxsQWWPwi
kxjZi8lAQiMWjMJFuoJlEU2JQGkUDBIzUaQIHLWAosSMiKJ4WgthFGhzQbk4g+sLTDAURsdYKD2o3SSkhHohbqB14hUCM+cb
cnCKR4EuaIpk4HnaSAsZUmhG6sOMIpoULYsYGtfl6U0CC6bHmVX+aq4Ww40CM0OLSZzChVqxyYQb8oxCgUmo5VlMPBPoGqOF
hEFgFjACAYELGYrCcT1JwSM4RolgBWNCg8gshFmkQccmkVlAEzQh0JG0kTHglBlkITCSMWM6+LuJxEkDITBRFoEB2jKb8mF8
ZqEZ55lERsxAC/SCFaHQmA9TzQj0FsKiF9EFugKLAdeRBrA1IwwQuiNNuBH+BqZkAtsR0yILjptgUsCCSJhQWltgJoRChkbj
JZDhiMUCTCwyg7AGSmDALHiBLk8rNDL4EmYwk3rhqkVksBgIsRFjzAYMrAYTmfVC2khRRqFJIBbnEwTDp3EDjzKCgWA6ArZI
zMJu3TwznzbAXy1mjKExIaMvYPhmi1iXR4sIsE2eSUDwGdyQCTIJwQQZDExOR4r1vJXsJdxgFmmNIj2fABMwFZh5OJ1D5WB8
IlecRWeLefkkj+EToBXKQhNmAjcwjM6ox+dpDb20QpsWaQNu4BN5GFFgxkVGMGYTYbKYDITOQBqREYgMBTr4XEXaFVtg8Ykp
WIIUacSMJAoQzBaKNqN4hrQufpzErMscBRVsWIF8DhtFWL+s7x/rOwBy6ODMhV+L1bX/bZNb2/qJ9UL+xx5DrW+fpr/toewu
iiKt77eqdU/9t4a+87ZsBLQekX3zz+s7oNn6sbYfWL+nkD9idxsLkhKMiIGVCCZMEaSZb7Lw6QIyx5LPE+YxfLB7LWEy6hdN
Or2eFmkwscGsLdAtLix8+mx4r/msW3iz8uHTFw25sphuJPP42RnpvAuia5ni7PmcrIWM7Mw0cXJ2ZvoiLLuF+VX93Fvzypul
xQXNW+zN8uJK/nL6lbQLSQmJiclnz1+6xM9jPi98fvXuxcz0q2cPpx8+ePLwycyLV5q5BTF4sjx9Bp17XXD10rWU5PMJFxLP
J1+/tKj59ODRxOjondG741NPv+RcSoo/Gnvg0IEDBw4eOnwk/tTJVP67qfHevjaVSqFsVLR29D7PPRS9LTjA3z8gOHTbjv2H
LxDvJ8dv9/d2q1qUEll9nUTa2HH/9HZ/LxcnBwdHV0+/sJ0Jk/0dTU0KuVwqq6mrLq0sKa2qkncsb/NxtLfZtHHjZluum99O
srdBVltdVVlVWVNRUVVcXlpSVSXreLLdx9nOZuOvGzZutnP0DDt2t0VeV11VUVFeUVpSerOo8EZJabX6bpg7Z/MvP/34488b
bLnekTq1vK6yvKKsvKq8rKTk5s2bfxUVVzRPbHOx2/jTD//44cdfbBy8Ym6r6ioqSkuhodrSkoo/b974140bRZKOGDfbX374
r//nv/77hw227tvH5dUlRUVFxSXlZVXFZUV/Ff7x582bVU3zvg6bfvrHf/3Xf//jp01cn929spqS4uKikpKSyqKyoj8L//jj
5s0K5USQo83P//hvVGmzvc+BAWlVSXERVCqrLK4o/qvojz8Lb1QqBoNdoL9//DdU2sjxiBptqikrge5KymB4ZTeKbv5RWFgi
79rjYb/xR1TpRxBq62JjfTl0V1xaUgny3yy6+WdhYbG07Xdv7mYYHlT6dYuj3++35FXlJcUlxaVlZcXlRTeL/ywsKqpvnPF3
2fIrNPXDD7/YcP329cuqS4vZ/qpKyytulhT+VVxc1tC504u76ecf/vGPH37asMXJb9+Asg5mA2qVlBWVFN0o/quwpFiqnvJ3
td/4y0+gzg22Tj57J1rrqytKy8rLq6qqKytB70XF5RXyjoIAd/tNv/74448/bdjMcQ+KG2iSVMFfS0GywuIbMDWFxSWSlndb
PblbNv7688+/brThOHlF7H/dqVZIJDVVlVCx8GbhDahVq+yKD/Ny5Gyx2bzZZos918XLb9uus4+H1E2yuqqyksLCm9BccRkY
1nRMiLeLI5fD4XAdnN28fIMiYuJ193rblFKYclYnFTXyltGEHUE+Hi7OTo5Ozq4eXr6BYVEHzry93dOiADOsLINSUVUrbeq4
m3MoKiTA18vTHYqnp7evf/C2HYeTng13qhSy+tqa6pqaOolMqeocfJx9dE9UeEiAv58vFD//wJDwqF1Hkj9PDnapVY1KhVwB
S0jV1tk7Mvkm+2zcgd0x0VGRkZFR0Tt27T0Uf/I879P0g/HR28PDQ8Mjd+6O33vy4t2SEFb3udOnTpw4cfLU6bOJyZeuZQvN
i7Mf3r6aeQll5vXbD5/nFnUmXFCQnZ2VmZmVlZ0t4IsZ0mjU6Ve1Oq3BYDZCpAX7CoFiMOQGwe+ZGRNlMJh0Bj18GI0A8EhC
LOLzC3ILsvNzCvL4fCFs1ZTBtKxbXdQuald0eoPJzFAYiYtFmACHfyTaJnGDxUzD7gSelzAD9kMt02bYaSEa0WM0g0M8gRMM
BrEcipJMIj1BGQSLBQYCpzGqADZHAUQuFrEBM4j1Ii1svgQEDjq+CTbnXF0+SYpJaMMoWuEvCVZJRi9eLlgWmhmRSaDnU6RY
l6NJ12TpxTx9jpnOns800CIjQWizZrNXLQVz6fMC4VLGXBZthL3Owjfk6XmEMWc5ayFLj4tMQgNPR+LLORqe1pA7m/45/dP1
z9l6Y85slsmUs5S5kkMJSD4jpLPm0k2rGZpc09L1D1mUTrDCW7FgWgrTZM3nGcHlC+euzJx/e202m1648ibl9cUvBfAnTYF4
Pmsld0GIzWd8uDqTPJ0wnfQh3URmzkNFi1G8IhbNX3513fT5wnTyqyyz5vKba/h8ypsLX66bLGlzmUt5S5nzqV+yeIupy9nE
l8svz7/hLc/lfOZTHy48OzOV/IlJ02SQy1c15syVTGMBnTF37VMu/1Xi1NmX11Z5mksfsOuv01ZW0t+LU5+fe55i/pg0c3WB
J55PmT7+8Nzi3JX3OcxCXo7m4iqRZ877kDJzZXk+Sz+X+PTse136XC5pyvp84cWpB2emU96lfb48m5tHY1oT/13SVOKnxatv
clJnLny88jR+LH46dTHn7cW52SsLMycfX8IZQ/Lzcwuai6+Snye9u7KcDgFV3puEJ6dfZOouPfnt6TX8bcrLK/OEmDZT12d+
v3/sTebV98kvEp4kf/hy9v7pjwUZs5kCTY5pPuXRiamM1CcJ2s+Xrz469nz+xNiJlxCck+kfU7HZrIKZk48SF16fe3p5Ufgm
YebyZ17Wq6sfLz49+fLqQtoX8bX3SW+TPvA0SQ/PTl/48ub3eyefJTw5M31ZL/qUOJ2RPnN5/kPii6zMLymvEj6m6nJy5vSC
1UUztmxO1xRkC3OW0uc06e8zFr+ki+gM/kry3HLmnIYWv+FlzZz7Ik55mTK/Shu/aFdyP1wT8y3Z+lRNpgHi5QVmlc5e5K2S
OZ/4OR8zRYt52rzM+VxzvlCTuqTPnyOWClZz+PpcvTlrPuNzthYXGlONvJwsWpxm4q3wdBBL4kYRuSoSwLLAISReIcwmRoMv
GEVLtHAhZ8VYoDOLVwt0VBbN5PCz8/OycrKysnjpufwsrKAAQnZqxaJZ1c8yC4s6vXFeu2zQrGB6SiekSAwX0rlUlpifS/BF
PLwA4k8RxI08hjCSRr3ZrDcZaRoQgpky6gk9I4bAnAQhKIA8OC2CGJmEtY4wJ0nzDUJajFY1guw0xLC02WLEGQAtFgiiKRPD
mBgUcolxFBVBLTEJ4SGGWyA2gjAeGgVvYdEDqgNIAD4BYxgRI7JYAMiBi8DB55BiGjwFBe0AiINgnQ0ncTMb9GEYTbIAEWQj
2XwS+BQGXJIIIA4GXUBIhkCkESI8wD4U/JmEmA03AXaEjiiIWSFapw2AiIyMkBKDmIACTYDOLLQIYWbcIoDmVgEdQucotIP2
jKQF+hOSCCiAvkgTjdArBJnwR4zWAlIBEWjoCzAO6h/gJHRlwUzIWaJYVMRiTpIRak0WhJCtsABqGjA9PAnPMSYCwlETyQJh
EF8Eo9JiZiFK5IkwixgqE4DMaBoBPhwzkybAnQgxETBMoQlfBbzNZuMwaA9mwgQeHiYAY4QkPAuIFYJ0mDaI5UGBOsoMEJk0
Gywm3ATgFxwzSQsBBOAAA0lKROEIeFMYgZCmmQY1wDgpBk0BoAAD4EIcUANgEgFAIzFNop0Gph4XG8W4QARTBu0DeMNQktBC
4Wbw8xhtgXHpxUaKADAtMlFCDWMUEVqeiaAA7IgsIr5RgFGAc40GwOZiDCQlAA6TgG31JKmBb4XiXMIiBqMzABAmwGhwAqAI
jFYMMJYCVRjEOrAwASXUiSidWEuA8RoBzwqMGAb7Hkwb7BcEjuWCboWr0Ee+JVdA5VoIs5a/QApXQJiVZR4hBjBGAgJd0S8u
gvXjQl6WMK9ASAIYpim+QMgHTGgSLumpOXJ+mV7M0hsz50W4hrfIGOZ5KyKTgT8v0qyY5sVfllY/GudWF74YF5a1gFSz+XT+
65czDx49uDf1+Nmr16sC/sWUlNOnT5w8evTkiVMnLyampF6hsNXFj89mJicnh4fb21sUzSp17/2zcTHh4eGhYdu2bdu+LSoq
6sj+46JnY8NdXe3qDnVHW2dnq1pVV1dTWS/rOxvh6eLEdXBy8fDy8/cL3hpxIP3VrRaVQiqpr6uTSKSKhqaWrqYaWU25XJUb
7s3l2NlxHd3cvP08ff0Dw6PSxsYgxq+vq62qrqmsrZUoJO01VZJSSctUgDfHlmNr7+zi5unu6e4VEBprGGzrUiqapXXV1ZUV
tTUSRaNKVVteWVrVIfB15NjYcx3c3SEGc+G6+gQdTentHG5qb5bUl5eXllZV1kklsqaSovLC6uGdXg52HEcHV3cnrp29rb2r
d1Tay76h4fY2aU05CktBjHpZvazkZnmx7GmoI9fe3hGiNa6djY2Nvav/oXPDw3f72pU1ZUU3bxaWVFTWVtfXSItvVpbJU3yd
HOy4ENtx7G02btrCcQ2ME77pv9fVLCstgTixEMV2NbW1MtnNqur6e5EOTg72LqA7W5uNG23sXAKiRZ9n7g23SiqLbty4WVRS
VV1VU1tX21FZLK3vSfbgOnO5UNt2iw2AEpeA7bpHj16MNMurim6ylWtrISCUNKhLaqRNL6KcnFxBx64Qtm7aZMv12RqbtvTx
Qa+itrQQKheX19ZV19bJpIO1JVLpyFFvjquTs5ubox3AIht7t8CDl5ZnHg2r68uKoWmIbWvroWm5clRaJpFNJPk5wIy4uTgD
iNq0xd49dGf6+xePh5slFVZ11NTDXEplbV2lVdKO/BhnBxc3d2cX7pZNALgcvCPiry18uDfQUFsKtYsAANSBQuqVyn5FRY3k
7pmtbo5OIAioGvCZnYNXyL5j5x/fViM8BI0XlVZUVlbV1EvbpOVV0tvnwzwcHV1cHDh2qHE7B8/gPZcXJwfVilp2ZopKyiFI
rpXIVW2gGrVmj787BN3QNtKJjZ2jV8heemKgo0FSWVII+i4sLoO266TyNkVNrezW2XAfZwcoHNs1rOjiF3FkfrSzob6y+OZf
f/zxx5/oEeiiDrpQdj0+sc3X3ZFju3nThl9/QbARgcuIY+NtshoYKdT/97/hCRhBeUV1nbRB3b+yP8zHhWu7ecPPACARhATt
uAcemFDVlRX++a9//q//F8r/97/++a8/bhSVVktbx37b5u3Msdn4y48/AJYE9LNxC9fNf+eLNimI8+e//+ef//t///N//vXH
X6BTUKRSPWI6EObrBnrcAAAV6v/0KzJHv+i5DllVyc2//v2v//nnP9kHbhSWlIPFdD+L3+7v4QSj3QgD+OVXsF57B3e/7WeH
Vax+1kYA1QHG1Eobu+6fjg7ydnWw3wIjhrJpM9R38w2Pfdgury0vhgf+BBWx9ZFADR130veG+3uyk2XDQik7joOLV8D2uOnu
Jlh2gMsKATIXFhYhmFQvb+mZvHZge7Cfl7uLowMXCvgXdy+/4Ii9Z18Od7YoZRIwnGoosEIkMkVTW9fQQ/y3fVHhwf6+Pl5e
np5e3j5+ASEROw6eXbo/1N3egoCQTCaTyxWNza0dPUNjLwTnYvfFREWEbw2FsjVs2/bonfuP/J7Cfzc1OToy1N/X09Pd3d3T
09vXP3R7dOLR80/0lcSTR2MPHdi3d8+evXv3HTgUe/RkwuUc3fsXUw8nx8dG79y5ffv26N2xifuPn7+eozIvJ505fiw+LvbI
kSOxcfHHfj+dkHK9wDj79uX0k0cP7k9OjEOZmLj34NHU9Mv3c8b81AuJZ0/+fuxoPJSjx34/eSbx/LUcZvHz25fPn009efTo
IZRHj588ffb85ZsPsys0L+v65fPJiQnnzp49l5CYlHLxalq2kNEtzH3++P79u3fvP3z8PDu/sKI30QQmFn1LewnRh1AkXk+A
rZ9sMNas1He5KfZHiwWd3qHzEKG1EQHbjFgMkZAFYJfZZDDq9YDnDEbT2pkFe5JhMhkNAPR08IGKHooBwB97ykLR68ca1pMx
9rBp7VSM+I8DgfVjgLWTBPbgi/om5NqJBcme2xBr52zs4NbGunaKI1o/fGPPttAX/Os5nDXzh1sPbzACHTUKIa4QCkT5Il6u
uEAgzsX5fJJHC8SEiMSyKUEGw8sXZUJgmD+3IpyjcgQLeRkr6ZmZCZnJZxJOnTmRkJKSco24dFGTkHH9op48r3uf83J2dnbu
3VLW9VVegjhVbH47o382PyPWfjk/l56SQ85enJ29tvzhk/j9PIbn8IyZ1z9dNn4i594uXRLnpGRf5xsuL2aKP118N1ewmP3R
mPb2VfaCBqOzRaasfN0noU6jWaWWRFlZOddmr0JItfTi8YeF2YW0668+GV58WMgjM/DLV7ELppSrAiY7J+fz9eQXSekzZz8Z
TNP8uY/vZyenvrx99eyDZvG5Lu8tn2/MwtIvXzqfmHDm1MWTJ5KSTycmpF6/dMWiIV5OP3/89PbAg6FboxNj48+mp5+/4edl
n/vtxMm4I/EHDx/Yf+TI4WNnz6bQ2o8zH+9NTN4eudXT3tLc2Khq7Rp8cjF2Z2T41pDgoJDQ0G0RUbt3/56c/OjB2GB/Dyy3
ns7ODrVa3SyRScFr9+fsDfHxdHV2dfXw9g0I2xa569DRc1/G+zub5TKILOqlMmVLK6zPNnmTVNbSmRERgLyLPdfRw9t/69aY
nbsT894NdzQppOAnqqphH2ho7eweUUjl4F66Dm31sIed1Nbeyct/e8zBE4d+S0nS3O1qltdVVVaAU5cpVD1DPQ/76hV1NbLG
nK3eHJvNGzeDC/UKity9d//R+NMzo51KCZvsKkUet6Wn5+5QvVJWp+w86Otqu3HjBth3vYJ3JSd8OHvmbPz8oyGltLq0pBi5
z3pFa8/I7dHG5gZ5W/+xQA+u7ZbNW+y4Ll7+odu274jZlzh7u11ZX1NZWlpeXoG2pKaW9naZXKZo6T4R6g27jC2EUM6ePv4h
wdsidhw+8/hWu7y+prwMJCmvroeAS62QyCTy5qFYlLmyswWlODi7e/r4BUfuPjfRq4LKVRXlsJXWom1d1Y5co6rjwb4wHzeU
v4LKoHK/wPAdh0WTva0NUhClsqKyuob1tM1QWdlyKzUmwNOFy7G3h+pOru7efsHbd5+b6W9TSGoqykpLSlGoI5E1Nsil0EfH
x90Bnk7g+m1tkShuMEE74jV32hultZXlZaVlZZUwPzIlO1e1iju7/d1gJqEuxxGCBy+fwO2HVu92NkHlUpQNrKiqq5fD3Cuk
ldX13Ts8YdOysdliy3F09/bx9QuKOnenXYm2lKKiopJSkELR3N59u6tVUitRx3jY2Wy2sWX3HghWff3DYsdAWbUVJUVo56ms
AZHbuiEOboTHrvtzt8BGBWI4ufv5+0PTez53NErrqmCzKipCsy5rau3uu9etltbJera6bLGBWeRwndx9AwOh6e0X+5rlbNNs
y/XSBlVX39goBI6Shlgve9gDkbFCZdiyfEMOjLUppHWVKC+KKssa1V0jg8/udDRUSxt3udttQrlHRzfv4PCwAF//rWcHVXKU
fyxGEUitVK5S9wwMTrWraqqkw74cFGrZc508/MIign29/aOftcolddVlKA9cXgOm3dJx6/b9uy2yijpVlKPNhk2oaVfvkLBQ
Xy/v0LM9SphwVupyNIXN6t47Iy9G2xUVElUodxMEHhxHZ3ff0OhQf0+voBOd8vo6VBvCJ3YOW9v7ex+0NdRUNtxztduwcYs9
RM4Qu/t5u7l6bXuplknrasutGoGwUqZq6e2aaGuuqVI8cLcHQTgOjk4unr6+Xq6unuHL7QqoDm0XF5dBlF0na2juVI+qGmoq
FMMeHBgjx8nR0dnNx9vDxdkz5HwXWGZ9VSmbN6+srpMoGlrVfS3K6kr5iCdnE9R2dIRY1NsL1Q4+PdDSIIPaoMDS8krWVJvV
3c2KqkrJgA8XTITjwEXHCJ7uzs7uwXEDbU1yaRWbtC6DxsH8VC1djYrqStmgtbYjEtzDA8Jij8DYO+1NSklNGSz2kpJytNyV
LS3dnY2y8nr5Xne7zVtsuQ5Q3cMTqrv5RM71qBpAcJjLYlg1NXVyZZO6rV/VCCio288Jaq+L4unq5hUcN9nR2iCrQbWR5ICB
GtQtvR0qmExZPFgVVOdyHZ09vLw83Dz8old725oV0mqrm4LAStGs7uwc7FHLqmtl530BHmyxhxWJFoOvr2/onle9aiR6OSxg
FKjKmtRdfbdGO8CualpiPCF0A8/DcfDwD9sWEhQanTzWBa1LqmG9lyFbUbb2Do1PTPWp62uqlYl+EN1utkEu1jskcseOXfGa
kS61Cq1MWMWl4KjkLV0jE1Oa4S5JbU3DSqCjPYoMt9g5uPuHR0TviGdGuztU4CEq2Elig8i+yfu8qbut0vr63jhvBxAHpeQd
PQPComOOJD4c6mTHWoGcRHllnay5s39ianGsVyGpa7gX4e5gZ8u6CScvv6Dw7XuPv7jd3dYkgyWH5qmsshaWXM/Qk7HbsFik
XWf8XThsfeRo/QLDth9IfDTY2QrSI3GgflWtrKG1q39soFshl7Y+iQBHa29nZ2fPAffm6eUHLiv7brdKjlb0Wn2pvLmttwe2
GHnjw32+bg7IeYK7ABcHG1bozmMvRtqVEjRT6/UVKvWt/lvqpuZ2Iho8s4P1aMGJrR++K+HFINSvYUcLPhFchrKlo394oFPV
1nUp2tfDBaAOhM2Ozq6o/tYdx7R3OhtB/DKoDnYGKESuah+euDfeNzx+PCrQ19vDzdnJCWq7A44PjTp05t2dzibwX9VVlZWs
e25o7RgcW3ljfKK5ciAyPDiQPW/w8w8ICAwOi9x56GTWq3EUaDc1KBRydOLQ2t7ZNzQ5ce/u2FPq9yN7du2I2r4tPCwsbCsb
a8fsOXQ0Ufjy/uhgb1dHe1tbm1rd3tHZfWtw+Pbt8Sezmcmnfos9uHdnzI7oKCjRO3buPRh77NR5wcdn98dGRwb7b/X3Dw6N
jNyBcHvi/pOZWTLzekriqd/j4yD8OMwG3L+dSbqWLjJ/fvV86smDh5P3J+8/ePhk6vnLly+mX37QFWRnZGVcP5907hyEz2fP
nUtMTDp/OS1LSOiXNHOfP3x4//HT/Nz8588fZ+c+vnv19t3svGZuXivKSk/LSIWoOyk55fyFi1dSs3J5fCFG6RbmZz99ePv6
1atXr9++m3n54tW72UUTyc++diE5KSkhMQHi8+TzV1Izebh5ZWn+CwrQP3748nn2y5xGs6yZn18wYbnZmVnpmampqWkZGZmZ
Odl8AYbTlHZlcWlxcWFxYWFxeUWnM5opC4mJIQgX8AQCiMRRCI+L2TNnsZgQYyg5x9AmEwXBt1YLD5jgGZORYkjcIiYxXIQC
XLHZSBpNRpIhCYuAV5CXn52bx8/no8SmyUibtLollIlaNKxCrI4yY3weivjZk3YCQycrBCnGhQAIIEoW4jhDWMwG7erS4pJm
QTOvWVhY1hkMRgqidrGAz8/L5eXmQwN8kVAAkTlGIp4DZaZMlNlspAwms4E2U2YaQnwaxywofLcQGEVSFMkyFC049AHhu0As
EKOUImM20wA2tEaDFsCE0YQStThiBwoJkAbRlRDdkKUC0SwtkgUUDE2ZECAxU0aKNtM0WwcRieALol+RX3GPlRIHj+DrvDlE
NjQjeSmKQVwfRC1CTALQP986B+wkEChnjBCJmV4/uGdJAiaK5TJSLCPQss4uRFiDxHFyjSVGfKWJWaw8SoZc+8FCr/H2WHYA
Yi8xDCs7TIaVZGDlP6xx6FhuAstQWCciIr4A+ZVD9l2x4qxvxC3qb/Sv7/hb39H4WGaXhflKrftPqsTfqKlWmiD5PanSOtz/
eIhkLN+Rxb5xGL9W/UajY/5W9Vvt/6T54fh3fXxj2H5l1/7tga9MxO9qfyfHeu1v1E+25jpu/DboNRIdZaV9IT6oEVaZwWil
F8KnAf0C7IEhKcZMUkax3kQRDFmwqsNNJDkr/GTKZ/gZ2enMatbsx4mZmeef3/E/L4p017OTTp49lXglgV54+c7w8unTDysv
Xj41fEp9uZq1dD47OfH4Fd653u674y+fvzx6Mul06qm8nKSzR/YeOhB/6NiF5+NPnwxOjNx7NfplbPrR+KOX9/SapMVzA323
+t5gqb/t3Xc4Lj4+Nu7onn0H4xLTNM8fPLn3ZHzi6dTTu/cejL9cuJJ3NSNj6ukAoKeXuQUH9kQfPn7w4IHdO6Nidu89HJeS
cCY7RTDzanx4uAd55aE7I0MjQ4OjTUqFQtXa8+XUgR3bwkNDQwMDAwP8g7fCxh53+sPd0R51S6OioUHZBj6/u+9Wd6NULlW0
3T4S5ufh6uzo7ALbEDrzDt2++yg11oNQBSAWiPwhrpM3trQ1tra0dt/O3rMV9jlHFB6xECQgLObgubd3u9saZRDvVldVVSPw
pGxub21rV3d0D05dORiJUkquLs4u0IOHl49fUFjU/lNLIA4CKrU1NTW1tfUSiVSuaGhu7RqYJI7t3h4S4Ovt5ekBxdMLRArc
GrkrPmtquKutSSkHoIqKVCqTKxtb2ruH780lx+/bEbktLDQ4KDAwKCg4FIDrjt0H489lfXk6OTo80NfT3dXV2dnZ1dXd0wva
Gnsw/ZFOTTx1LPbwwf379u7du2//gUNH4o6dTLiUZfw88+zxAzZRNDFx7+GTZzPvZnXibHb/QSU55cKVa2mZOQUikjKsLoLv
nYMyjzzw0sqqHvYK2sontiD+mUGv02rRlgCGyJ6845g1SyJGqRzWRVqNluUxr/uOtSTNWnKG+Eo3XfMY3/kMi5W8/D0BCltn
q37jO9PfeOjWYqWKfrfo1z6+ozCzvFNsnXXO7kJ/b+t7xvD/H4fbmkFaI2D9h4f6+gTrZb45sm+jZL4xir9zTTixTon9Jpw1
j7XOSlvzzPAk6NVo1JksZq2RPdFjzBQhpPV6Qz6fLyRhc7FQy+K8HMOKOCvXoJmdm8++tPh5geEtr2i/UEv5Wboc8vq1rGx+
5rw2NfkSnxDmkG9efdF8eU+LcrD5T6+0WVnUh9msC9c+LRdQ5HJupom8eiU763qmhZ8uzBVm5YoyzZYVDakxL+Hk+/dG8crH
V19WhLOvDalZc4sZicmZDH353DXdQl7ytTTL7OwCzRhXZ6nrGbpX77HV+dcfTXiOPitNkJl7/WoWf3aO0hOLWt5KLoxsQb8A
5ragJQtyxSTEQjxRWkZWjsms5fMN5Bwvy2ReFJsXBHN63XKueBF2L50hB53P8bD8+dlFjWZuwSTimTLytMIFnVlMfZkryM7J
zM5IvSTIJvHlBWyWWqZW6TxjJkMRi5pV0qDTrYqFOXoTQWXj/PzMjOy07NQCBsvKEWSasrJTc/WELltk0DDZIh6Zuzqvn6ch
dlrI1YlNNENpl400Rq2umHlZArFJnJuP65YWF8S4fsEowvi0eMVimP0Mmp1fnhPTGZkFWdnp16+nXUlLg7AsI+1qRlq2QKQX
zWs+z869n333dubVy/uTsDYn7t+fmv5osKRlnE9JTjh3+szpk6d+O3n6XFLi5cv44uzHz68+PH/x7MmT+xNDPSjW7ewZfX18
T2RYKHiIrduidu47fOxshuHt8wd3h3u7wTkgn9g3PDDS1SCtrpc0dT7YE+Tu5MB1dHL3DtgauXN//LHkqzMTfe3N4LTq6url
gOi7bw8/HlDJqiWyrnd7fJztbW3tuI6ewdsPHTl7/ZIu/dV4f6sSBfPVgAFV3b2jE+NPm2UVlRLl4yM+3C0bAR9zXQOiDxw7
cvR4/Nnk6e7mesBppaUV1RKlumd44vHD6WZpZZWsWR/lZrsJHQ84eG07fDQ1Jf/8b8mzQ21KRIZCMESq6hy++2maNyCrLa2V
dsT5czZv+GXDJjsnv8j9cSfPHD9x9OpkT6O0GqHj0vIaWXPX0L3V59eHZfVlddLW3wOg+s+/brR19InYf/xiAcTn/PHeZhmL
GUvKq6WN6t470091KllNlUw2Fu1pZ4MOH+ydvQO37YRt7ET6/YFWxRqmK62uV6i77z/VXFADplMqRvf5OdpvhqHacd18g6P3
HT57/ctEnxoALAJFLCJVAcR5+qG9VSFRynuOh7qBZtjDH1fvkJhY8bPRPnUbSulAdfboR6HuHdedGRzpVTQ2tT05EOBiv3nD
r79stOG4+O3K6GtVwvZQV1dVyQLe0mqJvPPex6M7nlOvAOC3TcQGuXNsNoH0thy3gKjrgEabm2FHqatmISM6NWnpeX5xz9NL
r1TtbQ29aTt9HUDzv/y6ydbBKyJpqKVBIVXIpNK6qirUfGWNtLXzTdLhJxNTCqVa1b8nyNUqjC3XY1vsw662FlVbs6pBUluJ
+IDFZbX1HWOL+yL2vYztVHS0qE5H+HDR0c9GOwePiKsPu1s6erp6B9qViKlXWFhcWi1XD187cTC+5XZTpaxDtc/H0XbDzyAL
x8V3z5k3Q2PPJ58+6muWVZUU3vzrRlFJtVL9+Hzs0Zi+5l5JdeeYwMdhy6ZfUOrII2jvqRfTl/hJcZ/utEurim/evHGjuLxW
2TNGnownj3RI22XVXfH7Pe1tNm+A6i5+IbvijhyI27c/4WF/Q3V58c0bhUUlVdLm7qHnqWOfsmqkvdV1u8ICORs3bdqwxcHV
d3tkdExUeOS+2GdqWU1JUSE6BQQja+8bHX888WWhVjLQWB/j7uGwaZOtHcfNJzA8KCA4KGDbIeNQA8o0ofpl1RJYTz237w3w
OiqVg4oOX0cY7CZbewcvv+CQAD//kLCYle4mSZUV2ZdX18pauroHpr48Xv5dVtN1V5HszHHYsnEL18nDP2x7sH9gSEjkydF2
eW1FCbLK8qo6aVNHT8+dmclHqbLKlscqs7MtxxYWlKevf0hEkJd30Nbw0z0qRW15WSlaUigN09nTP/bs8/0zt6pqhgdbI+23
2Nts3OLiExC6IybUxz88MoZsl6OMU0lZaVlVvayhvb9/aOL9WH5vZeXws7YY280c241bPIP8gw/HhvgERW6PnmtTyGpQmras
sk6mVA89AmQsfvdiTlZSl3e3y3fDJnjAPmh3xI6U2CDf4MioQ8PgPcrYlFOttKG1Z2Ju9v3CqeTU842ldQknRwM2/mrP2WwX
kH/+9PSDI9sidh04dbsZ5WBLy8AwG9sHnl5NEGmTf5+7crempG37/njHXzY5unC9jjw4HRMRGhAQfkDfq6yHdVjGZjIaOm5P
5ycnnz9x5HTc/dqS5n3p711+2cDhbOFuf0qcu3pmZ2T07ripdnl9FcprlVVJGtpuzZw4lnDmyKHEY1OS8qbzj1+7b9psb2fD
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
tFzQiA==
"""
