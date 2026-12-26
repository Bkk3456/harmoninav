"""WAV synthesis (NumPy) and MIDI export (mido) from voice-led chords (objective O5)."""
import io, wave
import numpy as np
import mido
from .features import voice_sequence

def synth_wav(chords, bpm=80, beats=2, sr=22050):
    dur = 60 / bpm * beats
    t = np.arange(int(sr * dur)) / sr
    env = np.minimum(1, t / 0.015) * np.exp(-0.35 * t) * np.minimum(1, (dur - t) / 0.05)
    chunks = []
    for voicing in voice_sequence(chords):
        y = np.zeros_like(t)
        for m in voicing:
            f = 440 * 2 ** ((m - 69) / 12)
            y += sum((0.55 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) for k in range(4))
        chunks.append(y * env)
    audio = np.concatenate(chunks)
    audio = (audio / np.max(np.abs(audio)) * 0.8 * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(audio.tobytes())
    return buf.getvalue()

def to_midi_bytes(chords, bpm=80, beats=2):
    mid = mido.MidiFile(ticks_per_beat=480)
    tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    ticks = 480 * beats
    for ms in voice_sequence(chords):
        for m in ms:
            tr.append(mido.Message("note_on", note=m, velocity=80, time=0))
        for i, m in enumerate(ms):
            tr.append(mido.Message("note_off", note=m, velocity=0, time=ticks if i == 0 else 0))
    buf = io.BytesIO(); mid.save(file=buf)
    return buf.getvalue()