#!/usr/bin/env python3
"""
Synthesize a refined, minimal ambient modern-tech stereo BGM synchronized to
the WorldMirror 3 promotional video (79.0s, 108 BPM, 48 kHz stereo WAV).

Design goals:
- Warm, unobtrusive Apple Keynote / DeepMind research film aesthetic
- Soft Rhodes/felt-piano arpeggios + lush low-passed stereo pad + gentle sub-bass
- Subtle muted pulse entering on the 3D flythrough opening (3.5s) and lifting
  cleanly into the 2,000f scaling finale (64.0s), resolving on Cmaj9 at 74.5s
"""
import numpy as np
from scipy.signal import butter, filtfilt
import wave


SR = 48000
DURATION = 110.9


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def lowpass(sig, cutoff_hz, order=3):
    b, a = butter(order, min(cutoff_hz / (0.5 * SR), 0.95), btype="low")
    return filtfilt(b, a, sig)


def highpass(sig, cutoff_hz, order=2):
    b, a = butter(order, max(cutoff_hz / (0.5 * SR), 0.001), btype="high")
    return filtfilt(b, a, sig)


def add_event(buf_l, buf_r, start_s, sig_l, sig_r=None):
    if sig_r is None:
        sig_r = sig_l
    i0 = int(round(start_s * SR))
    if i0 >= len(buf_l) or i0 + len(sig_l) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    n = min(len(sig_l) - s0, len(buf_l) - d0)
    if n > 0:
        buf_l[d0:d0 + n] += sig_l[s0:s0 + n]
        buf_r[d0:d0 + n] += sig_r[s0:s0 + n]


def synth_felt_note(midi, dur=2.2, vel=1.0, pan=0.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)
    # Warm Rhodes / felt-piano harmonic spectrum (soft upper harmonics)
    sig = (
        1.00 * np.sin(2 * np.pi * f * t) * np.exp(-t * 1.45)
        + 0.34 * np.sin(2 * np.pi * 2 * f * t + 0.2) * np.exp(-t * 2.6)
        + 0.11 * np.sin(2 * np.pi * 3 * f * t + 0.6) * np.exp(-t * 4.5)
        + 0.03 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 7.5)
    )
    # Subtle soft hammer attack (12ms)
    att = np.minimum(1.0, t / 0.012)
    rel = np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.08))
    env = (att ** 1.5) * rel
    sig = sig * env * vel * 0.11
    gl = np.cos((pan + 1.0) * np.pi * 0.25)
    gr = np.sin((pan + 1.0) * np.pi * 0.25)
    return sig * gl, sig * gr


def synth_pad_chord(midis, dur=4.5, vel=1.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    l = np.zeros(n, dtype=np.float64)
    r = np.zeros(n, dtype=np.float64)
    for idx, m in enumerate(midis):
        f = midi_to_hz(m)
        # Gentle stereo detune for airy width
        fl = f * (1.0 - 0.0018 * ((idx % 2) * 2 - 1))
        fr = f * (1.0 + 0.0018 * ((idx % 2) * 2 - 1))
        phase = idx * 0.9
        wl = np.sin(2 * np.pi * fl * t + phase) + 0.28 * np.sin(4 * np.pi * fl * t + phase) + 0.09 * np.sin(6 * np.pi * fl * t)
        wr = np.sin(2 * np.pi * fr * t + phase + 0.3) + 0.28 * np.sin(4 * np.pi * fr * t + phase) + 0.09 * np.sin(6 * np.pi * fr * t)
        l += wl
        r += wr
    # Smooth swell envelope
    att = np.minimum(1.0, t / 0.75)
    rel = np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.95))
    env = (0.5 - 0.5 * np.cos(np.pi * att)) * (0.5 - 0.5 * np.cos(np.pi * rel))
    scale = vel * 0.055 / max(1, len(midis))
    return l * env * scale, r * env * scale


def synth_sub_bass(midi, dur=4.2, vel=1.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = midi_to_hz(midi)
    sig = 0.85 * np.sin(2 * np.pi * f * t) + 0.15 * np.sin(4 * np.pi * f * t)
    att = np.minimum(1.0, t / 0.12)
    rel = np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.35))
    env = att * rel * np.exp(-t * 0.25)
    out = sig * env * vel * 0.14
    return out, out


def synth_soft_kick(vel=1.0):
    dur = 0.24
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    # Smooth deep muted electronic kick (105 Hz -> 46 Hz)
    f_inst = 46.0 + 62.0 * np.exp(-t * 32.0)
    phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
    env = np.minimum(1.0, t / 0.005) * np.exp(-t * 15.0)
    out = np.sin(phase) * env * vel * 0.20
    return out, out


def synth_soft_tick(vel=1.0, pan=0.0, rng=None):
    dur = 0.065
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.standard_normal(n)
    noise = highpass(lowpass(noise, 7200.0, 2), 3400.0, 2)
    env = np.minimum(1.0, t / 0.003) * np.exp(-t * 58.0)
    sig = noise * env * vel * 0.055
    gl = np.cos((pan + 1.0) * np.pi * 0.25)
    gr = np.sin((pan + 1.0) * np.pi * 0.25)
    return sig * gl, sig * gr


def synth_transition_whoosh(dur=1.1, vel=0.5, rng=None):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.standard_normal(n)
    noise = lowpass(highpass(noise, 320.0, 2), 2200.0, 2)
    env = np.sin(np.pi * (t / dur)) ** 2.2
    sig = noise * env * vel * 0.05
    return sig, sig * 0.96


def apply_stereo_delay_reverb(l, r):
    # Ping-pong subtle rhythmic delay (dotted eighth at 108 BPM = 0.4167s)
    out_l = l.copy()
    out_r = r.copy()
    taps = [
        (0.037, 0.14, 0.06),
        (0.071, 0.07, 0.13),
        (0.119, 0.10, 0.05),
        (0.173, 0.05, 0.09),
        (0.241, 0.07, 0.04),
        (0.4167, 0.05, 0.12),  # ping-pong right
        (0.8333, 0.06, 0.03),  # ping-pong left
    ]
    for delay_s, gl, gr in taps:
        d = int(round(delay_s * SR))
        if d < len(l):
            out_l[d:] += l[:-d] * gl + r[:-d] * (gr * 0.35)
            out_r[d:] += r[:-d] * gr + l[:-d] * (gl * 0.35)
    return out_l, out_r


def generate_bgm(out_wav_path):
    rng = np.random.default_rng(20261217)
    N = int(DURATION * SR)
    pad_l = np.zeros(N, dtype=np.float64)
    pad_r = np.zeros(N, dtype=np.float64)
    arp_l = np.zeros(N, dtype=np.float64)
    arp_r = np.zeros(N, dtype=np.float64)
    perc_l = np.zeros(N, dtype=np.float64)
    perc_r = np.zeros(N, dtype=np.float64)

    bpm = 108.0
    beat = 60.0 / bpm          # 0.5556 s
    bar = beat * 4.0           # 2.2222 s
    half_beat = beat * 0.5     # 0.2778 s

    # Lush modern progression (4 bars per cycle, 2 bars per chord = 4.44s)
    # Cmaj9 -> Am9 -> Fmaj7 -> G6add9
    chords = [
        # (bass_midi, pad_midis, arp_midis)
        (48, [60, 64, 67, 71, 74], [60, 67, 71, 74, 76, 74, 71, 67]),  # Cmaj9
        (45, [57, 60, 64, 67, 71], [57, 64, 67, 71, 76, 71, 67, 64]),  # Am9
        (41, [53, 57, 60, 64, 69], [53, 60, 64, 69, 72, 69, 64, 60]),  # Fmaj7
        (43, [55, 59, 62, 64, 69], [55, 62, 64, 69, 74, 69, 64, 62]),  # G6add9
    ]

    def section_energy(t_s):
        # Smooth energy curve matching our 110.9s V4 cinematic film storyboard
        if t_s < 5.0:
            return 0.45   # Opening title + authors & 5 institutional logos
        elif t_s < 31.0:
            return 0.92   # Dual 3D flythrough showcase (Multi-Room -> Outdoor-Indoor FPV)
        elif t_s < 34.4:
            return 0.48   # Bridge 1: Minimal kinetic question beat (dramatic breath)
        elif t_s < 46.4:
            return 0.78   # Probing 24-layer geometric emergence (heatmap + pose + 3D clouds)
        elif t_s < 49.4:
            return 0.60   # Bridge 2: Three stages emerge -> align attention
        elif t_s < 60.9:
            return 0.84   # Stage-aligned 7R+10G+7S schedule + steady Figure 2 architecture
        elif t_s < 63.7:
            return 0.62   # Bridge 3: Serialize 3D tokens into 1D windows
        elif t_s < 76.7:
            return 0.92   # 3D Hilbert unfolding + ScanNet++ multi-view correspondence (W=4096->2048)
        elif t_s < 79.3:
            return 0.68   # Bridge 4: Linear attention unlocks massive scale
        elif t_s < 87.3:
            return 0.98   # Live 600f -> 2,000f scaling race
        elif t_s < 89.9:
            return 0.68   # Bridge 5: Speed without compromise -> SOTA accuracy across scales
        elif t_s < 98.4:
            return 0.94   # Quantitative Results & Benchmarks (SpatialBench Medium/Dense + 360°)
        elif t_s < 105.9:
            return 1.00   # Multi-Resolution Generalization (512 -> 768 -> 1024 px) finale
        else:
            return 0.42   # Closing 3D campus drift & warm resolve

    n_bars = int(DURATION / bar) + 1
    for b_idx in range(n_bars):
        t0 = b_idx * bar
        if t0 >= 106.7:
            break
        chord = chords[(b_idx // 2) % len(chords)]
        if t0 >= 104.4:
            chord = chords[0]

        bass_m, pad_ms, arp_ms = chord
        en = section_energy(t0 + 0.5)

        if b_idx % 2 == 0 or t0 >= 104.4:
            dur_pad = min(bar * 2.15, DURATION - t0 - 0.3)
            if dur_pad > 0.8:
                pl, pr = synth_pad_chord(pad_ms, dur=dur_pad, vel=0.75 + 0.3 * en)
                add_event(pad_l, pad_r, t0, pl, pr)
                bl, br = synth_sub_bass(bass_m, dur=dur_pad, vel=0.55 + 0.45 * en)
                add_event(pad_l, pad_r, t0, bl, br)

        if t0 < 105.9:
            for step in range(8):
                ts = t0 + step * half_beat
                if ts >= 106.2:
                    break
                if (ts < 5.0 or 31.0 <= ts < 34.3) and step not in (0, 3, 6):
                    continue
                if step == 5 and (b_idx % 2 == 0):
                    continue
                note = arp_ms[step % len(arp_ms)]
                vel = (0.65 + 0.35 * en) * (1.0 if step in (0, 4) else 0.72)
                pan = -0.35 + 0.7 * (step / 7.0)
                nl, nr = synth_felt_note(note, dur=1.9, vel=vel, pan=pan)
                add_event(arp_l, arp_r, ts, nl, nr)

            if (5.0 <= t0 < 31.0 or 63.7 <= t0 < 76.5 or 79.3 <= t0 < 87.1 or 89.9 <= t0 < 105.7) and (b_idx % 2 == 0):
                nl, nr = synth_felt_note(arp_ms[4] + 12, dur=2.6, vel=0.42 * en, pan=0.25)
                add_event(arp_l, arp_r, t0, nl, nr)

        if 4.8 <= t0 < 105.7:
            en_p = section_energy(t0 + 0.2)
            kick_beats = [0.0, 2.0] if en_p < 0.85 else [0.0, 1.5, 2.0]
            for kb in kick_beats:
                tk = t0 + kb * beat
                if 4.9 <= tk < 105.5 and not (31.0 <= tk < 34.3):
                    kl, kr = synth_soft_kick(vel=(0.58 if kb == 1.5 else 0.88) * en_p)
                    add_event(perc_l, perc_r, tk, kl, kr)
            for step in range(8):
                ts = t0 + step * half_beat
                if 5.0 <= ts < 105.5 and not (31.0 <= ts < 34.3) and step % 2 == 1:
                    tl, tr = synth_soft_tick(vel=0.65 * en_p, pan=-0.22 if step in (1, 5) else 0.22, rng=rng)
                    add_event(perc_l, perc_r, ts, tl, tr)

    # Final resolving Cmaj9 bell chord right as Closing Card appears (105.9s)
    for idx, m in enumerate([60, 64, 67, 71, 74, 79]):
        nl, nr = synth_felt_note(m, dur=4.8, vel=0.58, pan=-0.3 + 0.12 * idx)
        add_event(arp_l, arp_r, 105.9 + idx * 0.045, nl, nr)

    # Subtle airy transition swells aligned to major cinematic cuts
    for t_sw in [4.8, 17.8, 30.8, 34.2, 46.2, 49.2, 60.7, 63.5, 76.5, 79.1, 87.1, 89.7, 98.2, 105.7]:
        wl, wr = synth_transition_whoosh(dur=0.95, vel=0.45, rng=rng)
        add_event(pad_l, pad_r, t_sw - 0.45, wl, wr)

    # Warm low-pass on pads so they sit velvety behind the arpeggio
    pad_l = lowpass(pad_l, 1850.0, order=3)
    pad_r = lowpass(pad_r, 1850.0, order=3)

    # Spatial reverb & ping-pong on melodic elements (keep kick dry & tight)
    mel_l, mel_r = apply_stereo_delay_reverb(pad_l + arp_l, pad_r + arp_r)

    mix_l = mel_l + perc_l
    mix_r = mel_r + perc_r

    # Gentle fade-in (0.8s) and clean fade-out (2.6s)
    t_all = np.arange(N, dtype=np.float64) / SR
    fade_in = np.minimum(1.0, t_all / 0.8)
    fade_out = np.minimum(1.0, np.maximum(0.0, (DURATION - t_all) / 2.6))
    fade = fade_in * (0.5 - 0.5 * np.cos(np.pi * fade_out))
    mix_l *= fade
    mix_r *= fade

    # Soft studio mastering: gentle tanh saturation + normalize to -1.5 dBFS peak
    mix_l = np.tanh(mix_l * 1.45)
    mix_r = np.tanh(mix_r * 1.45)
    peak = max(np.max(np.abs(mix_l)), np.max(np.abs(mix_r)), 1e-9)
    gain = 0.82 / peak
    mix_l = np.clip(mix_l * gain, -1.0, 1.0)
    mix_r = np.clip(mix_r * gain, -1.0, 1.0)

    interleaved = np.empty(N * 2, dtype=np.int16)
    interleaved[0::2] = (mix_l * 32767.0).astype(np.int16)
    interleaved[1::2] = (mix_r * 32767.0).astype(np.int16)

    with wave.open(out_wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())
    print(f"Generated BGM: {out_wav_path} ({DURATION:.1f}s, stereo 48kHz)")


if __name__ == "__main__":
    generate_bgm("/tmp/wm3_promo/bgm.wav")
