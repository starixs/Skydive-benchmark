import ctypes as C
from pathlib import Path as P

import espeakng_loader as loader
import numpy as np

lib = C.CDLL(loader.get_library_path())
lib.espeak_Initialize.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_int]
rate = lib.espeak_Initialize(2, 0, str(P(loader.get_data_path()).parent).encode(), 0x8000)
if rate < 8000:
    raise RuntimeError("espeak-ng initialization failed")
lib.espeak_SetVoiceByName.argtypes = [C.c_char_p]
cbtype = C.CFUNCTYPE(C.c_int, C.POINTER(C.c_short), C.c_int, C.c_void_p)
chunks = []


@cbtype
def receive(wav, n, event):
    if wav and n:
        chunks.append(C.string_at(wav, 2 * n))
    return 0


lib.espeak_SetSynthCallback.argtypes = [cbtype]
lib.espeak_SetSynthCallback(receive)
lib.espeak_Synth.argtypes = [
    C.c_char_p,
    C.c_size_t,
    C.c_uint,
    C.c_int,
    C.c_uint,
    C.c_uint,
    C.c_void_p,
    C.c_void_p,
]


def say(msg, tempo=185, voice="cmn"):
    chunks.clear()
    data = msg.encode("utf8")
    if lib.espeak_SetVoiceByName(voice.encode("ascii")):
        raise ValueError(voice)
    lib.espeak_SetParameter(1, tempo, 0)
    if lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None):
        raise ValueError("synth error")
    lib.espeak_Synchronize()
    a = np.frombuffer(b"".join(chunks), dtype=np.int16)
    return np.interp(np.arange(0, len(a), rate / 16000), np.arange(len(a)), a).astype("<i2")
