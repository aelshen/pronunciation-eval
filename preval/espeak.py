"""Synchronous file synthesis using the eSpeak NG library already bundled with Misaki."""
import ctypes as c

import espeakng_loader
import numpy as np
import soundfile as sf


class ESpeak:
    """One instance per process. The native library keeps a process-wide voice and callback."""

    def __init__(self, voice="en-us"):
        lib = self.lib = espeakng_loader.load_library()
        if not lib:
            raise RuntimeError("Install espeakng-loader from requirements.txt")
        lib.espeak_Initialize.argtypes = [c.c_int, c.c_int, c.c_char_p, c.c_int]
        lib.espeak_SetVoiceByName.argtypes = [c.c_char_p]
        lib.espeak_Synth.argtypes = [c.c_char_p, c.c_size_t, c.c_uint, c.c_int, c.c_uint,
                                    c.c_uint, c.c_void_p, c.c_void_p]
        # AUDIO_OUTPUT_SYNCHRONOUS sends PCM to the callback without playing it.
        self.rate = lib.espeak_Initialize(2, 0, espeakng_loader.get_data_path().encode(), 0)
        if self.rate <= 0 or lib.espeak_SetVoiceByName(voice.encode()):
            raise RuntimeError("Cannot initialize eSpeak NG US English")
        callback = c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.c_void_p)
        lib.espeak_SetSynthCallback.argtypes = [callback]
        lib.espeak_SetSynthCallback.restype = None
        self.receive = callback(self._receive)
        lib.espeak_SetSynthCallback(self.receive)

    def _receive(self, samples, count, events):
        if samples and count:
            self.buffer.append(c.string_at(samples, count * 2))
        return 0

    def synth(self, text, out):
        self.buffer = []
        data = text.encode("utf-8")
        if self.lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None) or not self.buffer:
            raise RuntimeError("eSpeak NG did not return audio")
        sf.write(out, np.frombuffer(b"".join(self.buffer), dtype=np.int16), self.rate)
        return {}
