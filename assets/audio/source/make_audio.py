# Makes every sound and music track in the game. Only the roars use recordings.
#   python make_audio.py OUT_FOLDER [sfx|roars|title|map|trek|shop|battle|chase|siege|boss|hunt|swarm|steel|stampede|apex ...]
# Needs numpy (Blender's own Python has it) and ffmpeg on the PATH. Music is built in a
# buffer that wraps round, echoes included, so it loops without a seam.
import os, subprocess, sys, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def t_of(sec): return np.arange(int(sec * SR)) / SR
def hz(note): return 440.0 * 2 ** ((note - 69) / 12)
def db(x): return 10 ** (x / 20)


def shape(x, response):
    """Filter by a gain for each frequency."""
    n = len(x)
    return np.fft.irfft(np.fft.rfft(x) * response(np.fft.rfftfreq(n, 1 / SR)), n)


def band(x, lo, hi):
    return shape(x, lambda f: 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4))


def noise(sec): return rng.standard_normal(int(sec * SR))


def fade(x, attack=0.003, release=0.02):
    x = x.copy()
    a, r = max(int(attack * SR), 1), max(int(release * SR), 1)
    x[:a] *= np.linspace(0, 1, a)
    x[-r:] *= np.linspace(1, 0, r)
    return x


def sweep(freq):
    """Phase of a tone whose frequency changes."""
    return 2 * np.pi * np.cumsum(freq) / SR


def norm(x, peak=0.9): return x * peak / np.max(np.abs(x))


def add(base, x, at, gain=1.0):
    i = int(at * SR)
    if i + len(x) > len(base):
        base = np.concatenate([base, np.zeros(i + len(x) - len(base))])
    base[i:i + len(x)] += x * gain
    return base


def save_wav(path, x):
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as f:
        f.setnchannels(1 if x.ndim == 1 else 2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())


# --- Effects ---------------------------------------------------------------------------

# Each dino is a few real animals played slower or faster and laid over each other, the way
# the best film dinosaurs were made. The recordings are free to use; see animals/CREDITS.md.
# Each layer: recording, speed (below 1 is lower and longer), loudness, start in seconds,
# and the lowest frequency to keep, which cuts wind and hum.
ROARS = {
    "trex": [("elephant", 0.62, 0.9, 0.1, 150), ("tiger_roar", 0.72, 1.0, 0, 40), ("gator_long", 0.85, 1.0, 0, 30)],
    "spino": [("tiger_snarl", 0.85, 0.8, 0, 40), ("walrus_bark", 0.6, 1.0, 0.15, 60), ("gator_short", 0.7, 0.9, 0, 30)],
    "raptor": [("fox", 0.9, 1.0, 0, 300), ("goose", 0.85, 0.7, 0, 300), ("gator_hiss", 1.6, 0.12, 0.1, 900)],
    "dilo": [("crane_short", 1.25, 1.0, 0, 350), ("raven", 0.6, 0.7, 0.35, 300), ("gator_hiss", 1.8, 0.2, 0.4, 900)],
    "compy": [("fox_short", 2.1, 1.0, 0, 400), ("fox_short", 2.5, 0.8, 0.26, 400), ("raven", 2.2, 0.5, 0.1, 400)],
    "ptera": [("elephant", 1.35, 0.9, 0, 400), ("raven", 0.75, 0.8, 0.1, 300)],
    "ankylo": [("bison_mid", 0.8, 1.0, 0, 40), ("gator_short", 1.0, 0.6, 0, 40), ("walrus_grunt", 0.7, 0.4, 0.2, 60)],
    "stego": [("walrus_moan", 0.95, 0.8, 0, 60), ("bison_short", 0.75, 1.0, 0.1, 50)],
    "pachy": [("walrus_grunt", 1.25, 0.8, 0, 90), ("bison_snort", 1.15, 1.0, 0, 70)],
    "trike": [("bison_long", 0.78, 1.0, 0, 35), ("walrus_groan", 0.72, 0.7, 0.1, 50), ("elephant", 0.45, 0.25, 0.3, 120)],
    "brachio": [("elk", 0.42, 0.45, 0, 200), ("walrus_low", 0.55, 0.8, 0.2, 40), ("elephant", 0.38, 0.5, 0.5, 100)],
}
LONGEST = {"brachio": 3.0, "spino": 2.6, "trex": 2.8, "ankylo": 1.6, "stego": 1.6, "pachy": 0.8, "raptor": 1.1, "compy": 0.55}


def load(name):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "animals", name + ".ogg")
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def loudest(x):
    return np.sqrt(np.max(np.convolve(x ** 2, np.ones(2205) / 2205, "same")))


def roars():
    out = {}
    for dino, layers in ROARS.items():
        x = np.zeros(1)
        for name, speed, gain, at, low in layers:
            clip = band(load(name), low / speed, min(12000, 16000 / speed))
            # Skip any quiet before the call.
            level = np.sqrt(np.convolve(clip ** 2, np.ones(1000) / 1000, "same"))
            clip = clip[max(np.argmax(level > 0.12 * level.max()) - 600, 0):]
            clip = np.interp(np.arange(0, len(clip) - 1, speed), np.arange(len(clip)), clip)
            x = add(x, fade(clip / loudest(clip), 0.012, 0.15), at, gain)
        x = x[:int(LONGEST.get(dino, 1.5) * SR)]
        x = fade(x, 0.01, 0.35 * len(x) / SR)
        x = np.tanh(1.1 * x / loudest(x))
        tail = band(noise(0.7), 150, 5000) * np.exp(-t_of(0.7) * 8)
        n = len(x) + len(tail)
        room = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(tail, n), n)
        x = np.concatenate([x, np.zeros(len(tail))]) + 0.22 * room / loudest(room) * loudest(x)
        x *= 0.42 / loudest(x)
        out["roar_" + dino] = fade(0.95 * np.tanh(x / 0.95), release=0.1)
    return out

def thump(f_hi, f_lo, sec, decay, grit=0.0):
    t = t_of(sec)
    x = np.sin(sweep(f_lo + (f_hi - f_lo) * np.exp(-t * 28))) * np.exp(-t * decay)
    return x + grit * band(noise(sec), 200, 3500) * np.exp(-t * decay * 2.2)


def ring(freqs, sec, decay):
    t = t_of(sec)
    return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * decay * (1 + 0.35 * i)) / (1 + 0.4 * i) for i, f in enumerate(freqs))


def tune(notes, step, sec, bright=6):
    """Short synth notes, for jingles. Each entry is a list of notes played together."""
    out = np.zeros(int((len(notes) * step + sec) * SR))
    for i, chord in enumerate(notes):
        for n in chord:
            t = t_of(sec)
            x = sum(np.sin(2 * np.pi * hz(n) * k * t) / k ** 1.4 * np.exp(-t * (2.5 + k)) for k in range(1, bright))
            out = add(out, x, i * step)
    return fade(out, release=0.15)


def lance():
    """The plasma lance: 0.8 s of charging, then a beam of 0.5 s. See SHOTS in effects.gd."""
    own = np.random.default_rng(21)
    hiss = lambda sec: own.standard_normal(int(sec * SR))
    # A whine that climbs three octaves, throbbing faster and faster.
    t = t_of(0.8)
    up = t / 0.8
    f = 95 * 2 ** (3.3 * up ** 1.3)
    whine = sum(np.sin(k * sweep(f * d)) / k ** 1.2 for k in range(1, 6) for d in (0.994, 1.006))
    throb = 0.6 + 0.4 * np.sin(sweep(9 + 42 * up ** 2))
    air = band(hiss(0.8), 1500, 9000) * up ** 3
    charge = norm(whine * throb * (0.25 + up ** 1.3)) + 0.5 * air / 3
    charge = 0.95 * fade(charge, 0.02, 0.035)
    # Then a crack and a deep kick, and a wide, buzzing beam that sags as it dies.
    t = t_of(1.3)
    burn = np.minimum(t / 0.004, 1) * np.where(t < 0.34, 1.0, np.exp(-(t - 0.34) * 9))
    sag = 1 - 0.35 * np.clip((t - 0.3) / 0.6, 0, 1)
    beam = sum(np.sin(k * sweep(p * d * sag) + own.uniform(0, 6.28)) / k ** 0.9
               for p in (82.4, 164.8, 247.2) for d in (0.991, 1.0, 1.009) for k in range(1, 9))
    beam = np.tanh(2.2 * norm(beam)) * (0.8 + 0.2 * np.sin(2 * np.pi * 61 * t))
    sizzle = band(hiss(1.3), 2500, 11000) / 3
    crack = band(hiss(1.3), 500, 9000) / 3 * np.exp(-t * 38)
    scream = np.sin(sweep(700 + 3600 * np.exp(-t * 13)) + 1.8 * np.sin(2 * np.pi * 140 * t)) * np.exp(-t * 8)
    kick = np.sin(sweep(38 + 130 * np.exp(-t * 20))) * np.exp(-t * 6)
    shot = np.tanh(1.3 * (0.6 * beam * burn + 0.35 * sizzle * burn + 0.9 * crack + 0.4 * scream + 1.0 * kick))
    return 0.95 * norm(add(np.concatenate([charge, np.zeros(1)]), fade(shot, 0.001, 0.25), 0.8))


def force_field():
    """A blow against a shield: a thump, a zap, and the whole bubble humming and glittering."""
    own = np.random.default_rng(22)
    sec = 1.1
    t = t_of(sec)
    kick = np.sin(sweep(46 + 170 * np.exp(-t * 26))) * np.exp(-t * 9)
    zap = np.tanh(2.5 * np.sin(sweep(260 + 3400 * np.exp(-t * 24)) + 2.2 * np.sin(2 * np.pi * 73 * t) * np.exp(-t * 7))) * np.exp(-t * 15)
    # The hum starts harsh and clears, and its wobble slows down.
    hum = np.sin(sweep(147 + 40 * np.exp(-t * 12)) + 5.5 * np.exp(-t * 6) * np.sin(sweep(295 + 80 * np.exp(-t * 12))))
    hum *= np.exp(-t * 3.0) * (0.62 + 0.38 * np.sin(sweep(24 - 15 * t / sec)))
    # Glassy notes in pairs a little apart, so they shimmer.
    glass = sum(np.sin(2 * np.pi * f * d * t + own.uniform(0, 6.28)) * np.exp(-t * (4 + i)) / (1 + 0.5 * i)
                for i, f in enumerate([1175, 1760, 2637, 3520, 4699]) for d in (0.996, 1.004)) * np.minimum(t / 0.012, 1)
    sparks = np.zeros(len(t))
    for _ in range(34):
        at = 0.6 * own.random() ** 2
        spark = band(own.standard_normal(int(0.02 * SR)), 2500, 11000) * np.exp(-t_of(0.02) * 260)
        sparks = add(sparks, spark, at, (1 - at) * own.uniform(0.3, 1))
    x = 1.0 * kick + 0.5 * zap + 0.8 * hum + 0.26 * glass + 0.16 * sparks
    # A sweeping copy just behind it, for the swirl.
    late = (3.2 + 2.6 * np.cos(2 * np.pi * 1.1 * t)) * 0.001 * SR
    x = x + 0.6 * np.interp(np.arange(len(x)) - late, np.arange(len(x)), x, left=0)
    x = add(x, x[:int(0.8 * SR)] * np.linspace(1, 0, int(0.8 * SR)), 0.11, 0.2)[:len(t)]
    return 0.9 * norm(np.tanh(1.5 * norm(fade(x, 0.001, 0.3))))


def effects():
    s = {}
    t = t_of(0.07)
    s["click"] = 0.5 * fade(np.sin(sweep(1500 - 6000 * t)) * np.exp(-t * 70) + 0.2 * band(noise(0.07), 2000, 9000) * np.exp(-t * 160))
    s["step_light"] = 0.6 * fade(norm(thump(150, 70, 0.16, 34, 0.35)))
    s["step_heavy"] = 0.9 * fade(norm(thump(110, 38, 0.4, 13, 0.3)))
    t = t_of(0.3)
    s["bite"] = fade(norm(band(noise(0.3), 500, 5000) * (np.exp(-t * 60) + 0.8 * np.exp(-np.maximum(t - 0.05, 0) * 45) * (t > 0.05)) + thump(260, 80, 0.3, 22)))
    s["miss"] = 0.6 * fade(norm(sum(band(noise(0.35), c, c * 2) * np.exp(-((t_of(0.35) - p) / 0.05) ** 2) for c, p in [(500, .08), (900, .14), (1500, .19), (900, .25)])), release=0.05)

    t = t_of(0.35)
    s["laser"] = fade(norm(np.tanh(2 * np.sin(sweep(300 + 2600 * np.exp(-t * 16)) + 1.5 * np.sin(2 * np.pi * 90 * t))) * np.exp(-t * 9)))
    t = t_of(1.3)
    boom = np.where(t > 0.32, 1.0, 0.0) * np.exp(-np.maximum(t - 0.32, 0) * 4.5)
    launch = np.exp(-((t - 0.17) / 0.11) ** 2)
    x = band(noise(1.3), 600, 5000) * launch * 0.6 + band(noise(1.3), 40, 900) * boom * 1.8
    s["rockets"] = fade(norm(np.tanh(2 * norm(add(x, thump(120, 32, 0.95, 5), 0.32, 1.6)))), release=0.15)
    x = np.zeros(int(0.65 * SR))
    for i in range(9):
        shot = band(noise(0.09), 300, 7000) * np.exp(-t_of(0.09) * 60) + thump(320, 110, 0.09, 45)
        x = add(x, shot, i * 0.055, 0.8 + 0.2 * rng.random())
    s["shredder"] = fade(norm(np.tanh(1.5 * norm(x))))
    s["plasma"] = lance()
    t = t_of(0.55)
    bubbles = sum(np.exp(-((t - p) / 0.012) ** 2) * np.sin(2 * np.pi * f * t) for p, f in zip(rng.uniform(0.15, 0.5, 12), rng.uniform(500, 1500, 12)))
    s["spit"] = fade(norm(band(noise(0.55), 900, 6000) * (np.exp(-((t - 0.07) / 0.05) ** 2) + 0.35 * np.exp(-((t - 0.32) / 0.13) ** 2)) + 0.5 * bubbles))
    t = t_of(0.5)
    s["whip"] = fade(norm(band(noise(0.5), 300, 1600) * np.exp(-((t - 0.13) / 0.07) ** 2) + 1.4 * band(noise(0.5), 900, 8000) * np.exp(-np.maximum(t - 0.2, 0) * 60) * (t > 0.2)))

    s["hit_shield"] = force_field()
    s["hit_armour"] = 0.8 * fade(norm(ring([410, 673, 1127, 1710, 2590], 0.45, 13) + thump(200, 80, 0.45, 20, 0.5)))
    s["hit_flesh"] = fade(norm(thump(210, 60, 0.28, 18, 0.7)))
    t = t_of(0.8)
    s["stun"] = 0.6 * fade(norm(np.sin(sweep(900 + 350 * np.sin(2 * np.pi * 9 * t))) * np.exp(-t * 4)))
    s["alert"] = 0.7 * fade(norm(tune([[74], [74], [79]], 0.13, 0.4)))
    s["turn"] = 0.55 * fade(norm(tune([[69], [76]], 0.09, 0.45, 4)))
    s["win"] = 0.9 * norm(tune([[62, 66], [66, 69], [69, 74], [74, 78, 81], [], [74, 78, 81, 86]], 0.15, 1.3, 9))
    s["lose"] = 0.9 * norm(tune([[62, 65], [60, 63], [58, 62], [], [50, 57, 62, 65]], 0.24, 1.6, 9))

    # A sharp crack, a deep boom, then rumble and falling dirt.
    t = t_of(2.2)
    crack = band(noise(2.2), 400, 9000) * np.exp(-t * 32)
    boom = np.sin(sweep(30 + 95 * np.exp(-t * 9))) * np.exp(-t * 2.8)
    blast = band(noise(2.2), 50, 1100) * np.exp(-t * 4.5)
    rumble = band(noise(2.2), 30, 260) * np.minimum(t / 0.12, 1) * np.exp(-t * 2.2)
    x = 1.3 * norm(crack) + 1.5 * norm(boom) + 1.6 * norm(blast) + 0.9 * norm(rumble)
    for _ in range(26):
        at = 0.35 + 1.3 * rng.random() ** 1.4
        x = add(x, band(noise(0.04), 900, 6000) * np.exp(-t_of(0.04) * 110), at, 0.05 * (1.9 - at))
    s["bomb"] = fade(0.95 * norm(np.tanh(1.7 * x)), 0.001, 0.4)
    return s


# --- Music -----------------------------------------------------------------------------

class Song:
    def __init__(self, bpm, bars):
        self.beat = 60 / bpm
        self.bars = bars
        self.n = int(round(bars * 4 * self.beat * SR))
        self.parts = {}
        self.cache = {}
        self.kicks = []

    def put(self, part, x, beat, gain=1.0, pan=0.0):
        """Mix in a sound, wrapping past the end to the start."""
        buf = self.parts.setdefault(part, np.zeros((2, self.n)))
        i = int(beat * self.beat * SR) % self.n
        sides = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * gain * 1.414
        done = 0
        while done < len(x):
            k = min(len(x) - done, self.n - i)
            buf[:, i:i + k] += sides[:, None] * x[done:done + k]
            done += k
            i = 0

    def synth(self, note, beats, cut, sharp=0.0, attack=0.005, release=0.1, detune=0.0, square=False):
        """A saw or square wave, darker than `cut` Hz, brighter at the start by `sharp`."""
        key = (note, beats, cut, sharp, attack, release, detune, square)
        if key not in self.cache:
            sec = beats * self.beat + release
            t = t_of(sec)
            f0 = hz(note)
            c = cut * (1 + sharp * np.exp(-t * 9))
            x = np.zeros(len(t))
            for d in ((-detune, detune) if detune else (0.0,)):
                f = f0 * 2 ** (d / 1200)
                p = rng.uniform(0, 6.28)
                for k in range(1, 48, 2 if square else 1):
                    if f * k > min(cut * (1 + sharp) * 3, 14000):
                        break
                    x += np.sin(2 * np.pi * f * k * t + p * k) / k / (1 + (f * k / c) ** 4)
            env = np.minimum(t / attack, 1) * np.clip((sec - t) / release, 0, 1)
            self.cache[key] = x * env * 0.5
        return self.cache[key]

    def kick(self, beat, gain=1.0):
        self.kicks.append(beat)
        self.put("drums", KICK, beat, gain)

    def mix(self, levels, wet, room_sec, out_db):
        duck = np.ones(self.n)
        dip = 1 - 0.55 * np.exp(-t_of(0.35) * 11)
        for b in self.kicks:
            i = np.arange(len(dip)) + int(b * self.beat * SR)
            duck[i % self.n] = np.minimum(duck[i % self.n], dip)
        dry, send = np.zeros((2, self.n)), np.zeros((2, self.n))
        for name, buf in self.parts.items():
            x = buf * db(levels[name])
            if name != "drums" and name != "toms":
                x = x * duck
            dry += x
            send += x * wet.get(name, 0.0)
        # Echo and reverb, both wrapped round.
        delay = int(0.75 * self.beat * SR)
        send = send + 0.35 * np.roll(send[::-1], delay, axis=1) + 0.15 * np.roll(send, 2 * delay, axis=1)
        for side in range(2):
            tail = band(noise(room_sec * 1.5), 180, 6000) * np.exp(-t_of(room_sec * 1.5) * 6.9 / room_sec)
            tail /= np.sqrt(np.sum(tail ** 2))
            dry[side] += np.fft.irfft(np.fft.rfft(send[side]) * np.fft.rfft(tail, self.n), self.n)
            dry[side] = shape(dry[side], lambda f: (1 + 1.8 / (1 + (2200 / np.maximum(f, 1)) ** 2)) / (1 + (28 / np.maximum(f, 1)) ** 4))
        dry /= np.sqrt(np.mean(dry ** 2))
        dry = np.tanh(dry * 0.3)
        return (dry / np.max(np.abs(dry)) * db(out_db)).T


KICK = fade(norm(thump(170, 44, 0.42, 9) + 0.12 * np.pad(band(noise(0.02), 1500, 8000), (0, int(0.42 * SR) - int(0.02 * SR)))))
SNARE = fade(norm(band(noise(0.28), 900, 8000) * np.exp(-t_of(0.28) * 17) + 0.6 * np.pad(thump(240, 170, 0.15, 22), (0, int(0.28 * SR) - int(0.15 * SR)))))
HAT = fade(norm(band(noise(0.07), 7000, 15000) * np.exp(-t_of(0.07) * 60)))
OPEN = fade(norm(band(noise(0.25), 6000, 14000) * np.exp(-t_of(0.25) * 14)))
CRASH = fade(norm(band(noise(2.2), 3000, 13000) * np.exp(-t_of(2.2) * 2.2)))
def tom(f): return fade(norm(thump(f * 1.7, f, 0.5, 8, 0.12)))
TOMS = [tom(f) for f in (62, 82, 110, 147)]


def triad(root, minor=True): return [root, root + (3 if minor else 4), root + 7]


def song_map():
    """Exploring: slow, open and hopeful."""
    s = Song(86, 24)
    # D minor: Dm Bb F C, then Gm Dm Bb A in the last third.
    a = [(38, 1), (34, 0), (41, 0), (36, 0)]
    b = [(43, 1), (38, 1), (34, 0), (33, 0)]
    prog = a * 4 + b + a
    tune_a = [(0, 74, 3), (3, 72, 1), (4, 70, 2), (6, 69, 2), (8, 69, 3), (11, 67, 1), (12, 67, 2), (14, 64, 2)]
    tune_b = [(0, 74, 2), (2, 77, 2), (4, 81, 3), (7, 79, 1), (8, 77, 2), (10, 74, 2), (12, 73, 3), (15, 76, 1)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        chord = triad(root + 12, minor)
        for i, n in enumerate(chord + [chord[0] + 12]):
            s.put("pad", s.synth(n + 12 if n < 48 else n, 4, 900, 0, 0.7, 1.2, 9), at, 0.5, [-0.7, 0.7, -0.3, 0.3][i])
        s.put("bass", s.synth(root, 2.4, 380, 1.0, 0.01, 0.2), at)
        s.put("bass", s.synth(root, 0.8, 380, 1.0, 0.01, 0.2), at + 2.5, 0.8)
        arp = [chord[0], chord[1], chord[2], chord[0] + 12, chord[2], chord[1] + 12, chord[0] + 12, chord[2]]
        if bar >= 4:
            for i in range(8):
                s.put("arp", s.synth(arp[i] + 12, 0.3, 1700, 1.2, 0.004, 0.18, 0, True), at + i / 2, 0.75 + 0.25 * (i % 2 == 0), 0.5 * (-1) ** i)
        if bar >= 8:
            s.kick(at, 0.7)
            s.kick(at + 2.5, 0.5)
            s.put("drums", SNARE, at + 2, 0.22)
            for i in range(8):
                s.put("hats", HAT, at + i / 2, 0.5 if i % 2 else 0.28, 0.25)
        elif bar >= 4:
            s.put("toms", TOMS[0], at, 0.6)
            s.put("toms", TOMS[1], at + 3.5, 0.35, -0.3)
    for start, notes in ((8, tune_a), (12, tune_a), (16, tune_b), (20, tune_a)):
        for beat, n, length in notes:
            s.put("lead", s.synth(n, length * 0.95, 2600, 0.5, 0.05, 0.35, 6), start * 4 + beat, 0.8, 0.1)
    return s.mix({"pad": -9, "bass": -3, "arp": -14, "drums": -5, "toms": -7, "hats": -11, "lead": -9},
                 {"pad": 0.5, "arp": 0.7, "lead": 0.6, "toms": 0.3, "hats": 0.2}, 2.8, -3)


def song_battle():
    """A fight: driving synths over jungle drums."""
    s = Song(122, 32)
    a = [(38, 1), (38, 1), (34, 0), (36, 0)]
    b = [(43, 1), (39, 0), (38, 1), (33, 0)]
    prog = a * 4 + b * 2 + a * 2
    riff = [(0, 74, 0.75), (0.75, 77, 0.75), (1.5, 74, 0.5), (2, 81, 1), (3, 79, 0.5), (3.5, 77, 0.5),
            (4, 74, 0.75), (4.75, 77, 0.75), (5.5, 79, 0.5), (6, 77, 1), (7, 74, 1),
            (8, 74, 0.75), (8.75, 77, 0.75), (9.5, 82, 0.5), (10, 81, 1.5), (11.5, 77, 0.5),
            (12, 79, 1.5), (13.5, 76, 0.5), (14, 72, 1), (15, 76, 1)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        busy = bar >= 4
        chord = triad(root + 12, minor)
        for i in range(16):
            n = root + (12 if i % 8 in (3, 6) else 0)
            s.put("bass", s.synth(n, 0.2, 520 + 60 * (bar % 4), 2.2, 0.003, 0.05), at + i / 4, 1.0 if i % 4 else 0.8)
        for beat in range(4):
            s.kick(at + beat)
        if busy:
            s.put("drums", SNARE, at + 1, 0.6)
            s.put("drums", SNARE, at + 3, 0.6)
            for i in range(16):
                s.put("hats", OPEN if i % 4 == 2 else HAT, at + i / 4, 0.7 if i % 4 == 2 else 0.35, 0.3)
        for beat, d in ((0.75, 2), (1.5, 1), (2.75, 2), (3.25, 3), (3.5, 1)):
            s.put("toms", TOMS[d], at + beat, 0.55, (d - 1.5) * 0.5)
        if bar % 4 == 3:
            for i in range(8):
                s.put("toms", TOMS[3 - i // 2], at + 2 + i / 4, 0.5 + i * 0.05, 0.6 - i * 0.15)
        if bar % 8 == 0:
            s.put("hats", CRASH, at, 1.0)
        if busy:
            for beat in (0, 1.5, 2.5) if bar % 2 else (0, 1.5):
                for i, n in enumerate(chord):
                    s.put("stab", s.synth(n + 12, 0.35, 1600, 1.5, 0.004, 0.15, 11), at + beat, 0.6, (i - 1) * 0.7)
        if 16 <= bar < 24:
            for i, n in enumerate(chord):
                s.put("pad", s.synth(n + 12, 4, 1300, 0, 0.3, 0.6, 10), at, 0.5, (i - 1) * 0.8)
    for start in (8, 12, 24, 28):
        for beat, n, length in riff:
            s.put("lead", s.synth(n, length * 0.85, 3800, 0.8, 0.008, 0.12, 8), start * 4 + beat, 0.8, -0.1)
    return s.mix({"bass": -4, "drums": -2, "toms": -7, "hats": -10, "stab": -12, "lead": -9, "pad": -12},
                 {"stab": 0.35, "lead": 0.4, "toms": 0.25, "pad": 0.5, "hats": 0.1}, 1.6, -3)


def song_boss():
    """A boss: faster, lower and meaner."""
    s = Song(140, 32)
    # E phrygian, leaning on the F.
    a = [28, 28, 29, 28, 28, 31, 29, 28]
    b = [33, 33, 34, 33, 29, 29, 31, 30]
    prog = a + a + b + a
    beat_line = [0, 0, 12, 0, 1, 0, 0, 7, 0, 0, 12, 0, 1, 3, 1, 0]
    choir = [(0, 64, 4), (4, 65, 4), (8, 67, 4), (12, 65, 2), (14, 64, 2), (16, 64, 4), (20, 71, 4), (24, 69, 4), (28, 65, 4)]
    choir_b = [(0, 69, 4), (4, 72, 4), (8, 70, 4), (12, 69, 4), (16, 72, 4), (20, 69, 4), (24, 71, 4), (28, 66, 4)]
    for bar, root in enumerate(prog):
        at = bar * 4
        for i, step in enumerate(beat_line):
            x = np.tanh(3.5 * s.synth(root + 12 + step, 0.21, 700 if bar % 8 < 4 else 1000, 2.5, 0.003, 0.05, 7))
            s.put("bass", x, at + i / 4, 0.6 if i % 4 else 0.75)
        s.put("sub", s.synth(root, 3.6, 160, 0, 0.02, 0.2), at)
        for beat in (0, 0.75, 1.5, 2, 2.75, 3.5) if bar >= 4 else (0, 1.5, 2):
            s.kick(at + beat)
        s.put("drums", SNARE, at + 1, 0.75)
        s.put("drums", SNARE, at + 3, 0.75)
        if bar >= 4:
            for i in range(8):
                s.put("hats", OPEN if i % 2 else HAT, at + i / 2, 0.6, -0.3)
        for i in range(16):
            if i % 16 in (0, 3, 6, 10, 12, 14, 15):
                s.put("toms", TOMS[(i * 3 + bar) % 4], at + i / 4, 0.5, ((i * 3 + bar) % 4 - 1.5) * 0.5)
        if bar % 4 == 0:
            s.put("hats", CRASH, at, 1.1)
        if bar % 8 == 7:
            for i in range(16):
                s.put("drums", SNARE, at + i / 4, 0.2 + i * 0.03)
    for start in (8, 16, 24):
        for beat, n, length in choir_b if start == 16 else choir:
            for i, up in enumerate((-12, 0, 7) if start != 16 else (-12, 0, 12)):
                s.put("choir", s.synth(n + up, length * 0.95, 1500, 0.2, 0.12, 0.4, 14), start * 4 + beat, 0.6, (i - 1) * 0.7)
    for start in (12, 28):
        for i in range(64):
            n = [76, 77, 76, 72, 71, 72, 71, 67][i % 8] + (0 if i % 32 < 16 else 5)
            s.put("lead", s.synth(n, 0.2, 3600, 1.0, 0.004, 0.08, 9), start * 4 + i / 4, 0.7, 0.3 * (-1) ** i)
    return s.mix({"bass": -6, "sub": -6, "drums": -2, "toms": -8, "hats": -10, "choir": -11, "lead": -14},
                 {"choir": 0.6, "lead": 0.4, "toms": 0.3, "drums": 0.05}, 2.0, -3)


def bell(s, note, beats):
    """A soft electric piano note."""
    key = ("bell", note, beats)
    if key not in s.cache:
        t = t_of(beats * s.beat + 0.5)
        f = hz(note)
        x = np.sin(2 * np.pi * f * t + 1.6 * np.exp(-t * 5) * np.sin(2 * np.pi * f * t)) + 0.25 * np.exp(-t * 9) * np.sin(2 * np.pi * f * 7 * t)
        s.cache[key] = fade(x * np.exp(-t * 1.6) * 0.5, 0.004, 0.3)
    return s.cache[key]


def song_title():
    """The title screen: a big, slow theme that builds."""
    s = Song(76, 20)
    prog = [(38, 1), (34, 0), (31, 1), (33, 0)] + [(38, 1), (34, 0), (41, 0), (36, 0)] * 3 + [(34, 0), (36, 0), (38, 1), (33, 0)]
    theme = [(0, 62, 1), (1, 69, 3), (4, 70, 1), (5, 69, 1), (6, 65, 2), (8, 69, 1), (9, 72, 3), (12, 76, 1.5), (13.5, 74, 0.5), (14, 72, 2)]
    last = [(0, 74, 3), (3, 70, 1), (4, 76, 3), (7, 72, 1), (8, 77, 2), (10, 76, 1), (11, 74, 1), (12, 73, 4)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        chord = triad(root + 12, minor)
        for i, n in enumerate(chord + [chord[0] + 12, chord[1] + 12]):
            s.put("pad", s.synth(n + (12 if n < 46 else 0), 4, 700 + 60 * bar, 0, 0.6, 1.2, 10), at, 0.45, [-0.8, 0.8, -0.4, 0.4, 0][i])
        s.put("bass", s.synth(root, 3.8, 260, 0.5, 0.03, 0.3), at)
        s.put("toms", TOMS[0], at, 0.9)
        s.put("toms", TOMS[0], at + 2.5, 0.5)
        if bar >= 4:
            for i in range(16):
                n = [chord[0], chord[2], chord[0] + 12, chord[1] + 12][i % 4]
                s.put("arp", s.synth(n + 12, 0.2, 1200 + 70 * bar, 1.0, 0.004, 0.15), at + i / 4, 0.6 + 0.3 * (i % 4 == 0), 0.6 * (-1) ** i)
        if bar >= 8:
            s.kick(at, 0.8)
            s.kick(at + 2, 0.7)
            for d, beat in ((1, 1.5), (2, 3), (1, 3.5)):
                s.put("toms", TOMS[d], at + beat, 0.55, (d - 1.5) * 0.6)
        if bar >= 12:
            s.put("drums", SNARE, at + 1, 0.35)
            s.put("drums", SNARE, at + 3, 0.35)
        if bar % 4 == 0 and bar >= 4:
            s.put("hats", CRASH, at, 0.9)
    for start, notes in ((4, theme), (8, theme), (12, theme), (16, last)):
        for beat, n, length in notes:
            s.put("lead", s.synth(n, length * 0.95, 2200, 0.4, 0.06, 0.4, 7), start * 4 + beat, 0.8)
            if start >= 12:
                s.put("lead", s.synth(n + 12, length * 0.95, 3200, 0.4, 0.06, 0.4, 7), start * 4 + beat, 0.35, 0.3)
    return s.mix({"pad": -9, "bass": -4, "arp": -15, "drums": -5, "toms": -6, "hats": -14, "lead": -8},
                 {"pad": 0.6, "arp": 0.6, "lead": 0.6, "toms": 0.4, "hats": 0.3}, 3.2, -3)


def song_trek():
    """The world map again: a march through wild country."""
    s = Song(98, 24)
    a = [(33, 1), (41, 0), (43, 0), (40, 1)]
    b = [(38, 1), (33, 1), (41, 0), (40, 0)]
    prog = a * 3 + b + a * 2
    tune_a = [(0, 69, 1.5), (1.5, 71, 0.5), (2, 72, 1), (3, 76, 1), (4, 77, 2), (6, 76, 1), (7, 72, 1), (8, 74, 1.5), (9.5, 72, 0.5), (10, 71, 1), (11, 67, 1), (12, 71, 3)]
    tune_b = [(0, 77, 2), (2, 74, 2), (4, 76, 2), (6, 72, 2), (8, 77, 1), (9, 76, 1), (10, 74, 1), (11, 72, 1), (12, 71, 2), (14, 68, 2)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        chord = triad(root + (24 if root < 38 else 12), minor)
        for beat, up in ((0, 0), (1, 7), (2, 12), (3, 7)):
            s.put("bass", s.synth(root + up - (12 if root > 40 else 0), 0.7, 420, 1.2, 0.006, 0.12), at + beat, 1.0 if beat == 0 else 0.75)
        for i, n in enumerate(chord):
            s.put("pad", s.synth(n, 4, 800, 0, 0.5, 0.9, 9), at, 0.4, (i - 1) * 0.8)
        for i in range(8):
            n = (chord + [chord[0] + 12])[[0, 2, 1, 3, 2, 1, 3, 2][i]]
            s.put("arp", bell(s, n + 12, 0.8), at + i / 2, 0.8 if i % 2 == 0 else 0.55, 0.5 * (-1) ** i)
        if bar >= 4:
            for d, beat, g in ((0, 0, 0.8), (1, 1, 0.4), (1, 1.5, 0.4), (0, 2, 0.7), (2, 3, 0.45), (1, 3.5, 0.4)):
                s.put("toms", TOMS[d], at + beat, g, (d - 1) * 0.5)
            for i in range(8):
                s.put("hats", HAT, at + i / 2 + (0.06 if i % 2 else 0), 0.5 if i % 2 == 0 else 0.3, -0.3)
        if bar >= 8:
            s.put("drums", SNARE, at + 1, 0.2)
            s.put("drums", SNARE, at + 3, 0.28)
    for start, notes in ((4, tune_a), (8, tune_a), (12, tune_b), (16, tune_a), (20, tune_a)):
        if start == 20:
            continue
        for beat, n, length in notes:
            s.put("lead", s.synth(n, length * 0.9, 1500, 0.3, 0.04, 0.25, 4, True), start * 4 + beat, 0.9, 0.1)
    return s.mix({"pad": -12, "bass": -5, "arp": -11, "drums": -6, "toms": -6, "hats": -15, "lead": -9},
                 {"pad": 0.5, "arp": 0.5, "lead": 0.5, "toms": 0.3, "hats": 0.2}, 2.4, -3)


def song_shop():
    """Ranches and tech shops: safe and unhurried."""
    s = Song(80, 16)
    prog = [(41, [53, 57, 60, 64]), (40, [52, 55, 59, 62]), (38, [50, 53, 57, 60]), (36, [48, 52, 55, 59])] * 3 \
         + [(38, [50, 53, 57, 60]), (43, [50, 53, 59, 65]), (36, [48, 52, 55, 59]), (36, [52, 55, 58, 60])]
    licks = [[(1, 76, 0.5), (1.5, 79, 0.5), (2, 81, 1.5)], [(0.5, 79, 0.5), (1, 76, 1), (2.5, 74, 1)],
             [(1, 77, 0.5), (1.5, 76, 0.5), (2, 72, 1.5)], [(0.5, 71, 0.5), (1, 72, 0.5), (1.5, 76, 2)]]
    for bar, (root, chord) in enumerate(prog):
        at = bar * 4
        for beat in (0, 2.58):
            for i, n in enumerate(chord):
                s.put("keys", bell(s, n + 12, 1.8), at + beat + i * 0.03, 0.6 if beat == 0 else 0.4, (i - 1.5) * 0.4)
        s.put("bass", s.synth(root, 1.4, 300, 0.6, 0.01, 0.2), at)
        s.put("bass", s.synth(root + 7, 0.5, 300, 0.6, 0.01, 0.2), at + 1.58, 0.7)
        s.put("bass", s.synth(root, 1.0, 300, 0.6, 0.01, 0.2), at + 2.58, 0.8)
        s.kick(at, 0.6)
        s.kick(at + 2.58, 0.5)
        s.put("drums", SNARE, at + 1, 0.2)
        s.put("drums", SNARE, at + 3, 0.2)
        for i in range(8):
            s.put("hats", HAT, at + i // 2 + (0.58 if i % 2 else 0), 0.35 if i % 2 else 0.5, 0.3)
        if 4 <= bar < 12:
            for beat, n, length in licks[bar % 4]:
                s.put("lead", bell(s, n, length), at + beat, 0.9, -0.2)
    return s.mix({"keys": -8, "bass": -5, "drums": -7, "hats": -16, "lead": -8}, {"keys": 0.4, "lead": 0.6, "hats": 0.15}, 2.0, -3)


def song_chase():
    """Escorts and rescues: a gallop, always moving."""
    s = Song(138, 32)
    a = [(31, 1), (31, 1), (39, 0), (41, 0)]
    b = [(36, 1), (34, 0), (39, 0), (38, 0)]
    prog = a * 4 + b * 2 + a * 2
    riff = [(0, 79, 1), (1, 82, 0.5), (1.5, 81, 0.5), (2, 79, 1), (3, 74, 1), (4, 79, 1), (5, 82, 0.5), (5.5, 84, 0.5), (6, 86, 2),
            (8, 87, 1), (9, 86, 0.5), (9.5, 84, 0.5), (10, 82, 1), (11, 79, 1), (12, 81, 1.5), (13.5, 84, 0.5), (14, 81, 1), (15, 77, 1)]
    high = [(0, 75, 3), (3, 79, 1), (4, 77, 3), (7, 74, 1), (8, 79, 2), (10, 82, 2), (12, 81, 3), (15, 78, 1)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        chord = triad(root + (24 if root < 36 else 12), minor)
        for beat in range(4):
            for off, g in ((0, 1.0), (0.5, 0.7), (0.75, 0.8)):
                s.put("bass", s.synth(root + (12 if beat == 3 and off else 0), 0.22, 650, 2.0, 0.003, 0.05), at + beat + off, g)
            s.kick(at + beat, 0.95)
            if bar >= 4:
                s.put("drums", SNARE, at + beat + 0.5, 0.18)
        if bar >= 4:
            s.put("drums", SNARE, at + 1, 0.55)
            s.put("drums", SNARE, at + 3, 0.55)
        for i in range(16):
            s.put("hats", HAT, at + i / 4, 0.55 if i % 4 == 2 else 0.3, 0.3)
            n = (chord + [chord[0] + 12])[[0, 1, 2, 3, 2, 1][(i + bar * 16) % 6]]
            s.put("arp", s.synth(n + 12, 0.18, 1500 + 500 * (bar % 4), 1.0, 0.003, 0.08, 0, True), at + i / 4, 0.6, 0.6 * (-1) ** i)
        if bar % 4 == 3:
            for i in range(6):
                s.put("toms", TOMS[3 - i // 2], at + 2.5 + i / 4, 0.7, 0.5 - i * 0.2)
        if bar % 8 == 0:
            s.put("hats", CRASH, at, 1.0)
        if bar >= 16:
            for i, n in enumerate(chord):
                s.put("pad", s.synth(n + 12, 4, 1200, 0, 0.2, 0.4, 10), at, 0.45, (i - 1) * 0.8)
    for start, notes in ((8, riff), (12, riff), (16, high), (20, high), (24, riff), (28, riff)):
        for beat, n, length in notes:
            s.put("lead", s.synth(n - 12 if start == 8 else n, length * 0.88, 3400, 0.7, 0.01, 0.12, 8), start * 4 + beat, 0.75, -0.1)
    return s.mix({"bass": -5, "drums": -3, "toms": -7, "hats": -12, "arp": -15, "lead": -10, "pad": -13},
                 {"arp": 0.35, "lead": 0.4, "toms": 0.25, "pad": 0.5, "hats": 0.1}, 1.6, -3)


def song_siege():
    """Holding ground: slow, heavy war drums."""
    s = Song(100, 24)
    a = [(36, 1), (36, 1), (32, 0), (31, 0)]
    b = [(41, 1), (39, 0), (32, 0), (31, 0)]
    prog = a * 3 + b + a * 2
    brass = [(0, 60, 2), (2, 63, 1), (3, 62, 1), (4, 60, 3), (7, 67, 1), (8, 68, 3), (11, 67, 1), (12, 65, 1), (13, 62, 1), (14, 59, 2)]
    rise = [(0, 68, 3), (3, 65, 1), (4, 67, 3), (7, 70, 1), (8, 72, 4), (12, 71, 2), (14, 74, 2)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        for beat, d, g in ((0, 0, 1.0), (0.75, 0, 0.6), (1.5, 1, 0.7), (2, 0, 0.9), (2.75, 1, 0.6), (3.25, 2, 0.6), (3.5, 2, 0.7), (3.75, 3, 0.6)):
            s.put("toms", TOMS[d], at + beat, g, (d - 1.5) * 0.5)
        s.kick(at)
        if bar >= 4:
            s.kick(at + 1.5, 0.7)
            s.put("drums", SNARE, at + 2, 0.8)
            for i in range(8):
                s.put("hats", OPEN if i == 7 else HAT, at + i / 2, 0.6, 0.25)
        chord = triad(root + (24 if root < 36 else 12), minor)
        for i in range(8):
            n = [0, 0, 7, 0, 8 if minor else 7, 7, 0, 3 if minor else 4][i]
            s.put("bass", np.tanh(2.2 * s.synth(root + (12 if root < 36 else 0) + n, 0.4, 480, 1.8, 0.004, 0.08, 6)), at + i / 2, 0.6)
        s.put("sub", s.synth(root, 3.6, 150, 0, 0.02, 0.2), at)
        if bar >= 8:
            for i, n in enumerate(chord):
                s.put("pad", s.synth(n, 4, 1000, 0, 0.25, 0.5, 13), at, 0.5, (i - 1) * 0.8)
        if bar % 4 == 0:
            s.put("hats", CRASH, at, 1.1)
    for start, notes in ((4, brass), (8, brass), (12, rise), (16, brass), (20, brass)):
        for beat, n, length in notes:
            for up, g in ((0, 0.8), (-12, 0.6)) if start != 20 else ((0, 0.8), (-12, 0.6), (12, 0.35)):
                s.put("brass", s.synth(n + up, length * 0.92, 1900, 0.8, 0.04, 0.2, 9), start * 4 + beat, g, 0.2 if up else -0.1)
    return s.mix({"bass": -8, "sub": -7, "drums": -3, "toms": -4, "hats": -13, "pad": -12, "brass": -9},
                 {"brass": 0.45, "toms": 0.35, "pad": 0.5, "hats": 0.1, "drums": 0.08}, 2.4, -3)


def clang(notes, sec, decay):
    """Struck metal, for the factory drums."""
    t = t_of(sec)
    return fade(norm(sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * decay * (1 + 0.3 * i)) for i, f in enumerate(notes))), 0.001)


def song_hunt():
    """A fight: stalking prey in the dark, then the pounce."""
    s = Song(92, 24)
    a = [(28, 1), (28, 1), (36, 0), (35, 0)]
    b = [(33, 1), (28, 1), (36, 0), (35, 0)]
    prog = a * 4 + b + a
    creep = [(0, 71, 3), (3, 72, 1), (4, 71, 2), (6, 67, 2), (8, 67, 2), (10, 72, 2), (12, 71, 3), (15, 75, 1)]
    pounce = [(0, 76, 2), (2, 72, 2), (4, 71, 3), (7, 67, 1), (8, 72, 1), (9, 74, 1), (10, 76, 2), (12, 78, 2), (14, 75, 2)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        loud = bar >= 8
        chord = triad(root + (24 if root < 36 else 12), minor)
        # A heartbeat under everything.
        s.kick(at)
        s.kick(at + 0.5, 0.6)
        if loud:
            s.kick(at + 2.75, 0.8)
            s.put("drums", SNARE, at + 2, 0.85)
            s.put("drums", SNARE, at + 3.75, 0.25)
        for i in range(16):
            if loud or i % 4 != 0:
                s.put("hats", OPEN if loud and i == 14 else HAT, at + i / 4, [0.25, 0.3, 0.6, 0.3][i % 4], 0.4 * (-1) ** i)
        for i, step in enumerate([0, None, 0, 12, None, 0, None, 7, 0, None, 0, 12, None, 10 if minor else 12, 7, None]):
            if step is not None:
                s.put("bass", np.tanh(2.0 * s.synth(root + (12 if root < 33 else 0) + step, 0.23, 420 + 25 * min(bar, 16), 2.4, 0.003, 0.06, 6)), at + i / 4, 0.7)
        s.put("sub", s.synth(root + (12 if root < 31 else 0), 3.7, 150, 0, 0.02, 0.2), at)
        for i, n in enumerate(chord):
            s.put("pad", s.synth(n, 4, 650 if not loud else 1000, 0, 0.6, 0.8, 14), at, 0.5, (i - 1) * 0.8)
        for beat, d in ((1.25, 1), (1.5, 0), (3.25, 2), (3.5, 1)) if bar % 2 else ((1.5, 0), (3.5, 0)):
            s.put("toms", TOMS[d], at + beat, 0.65, (d - 1) * 0.6)
        if bar % 8 == 0:
            s.put("hats", CRASH, at, 1.1)
        if bar % 8 == 7:
            for i in range(8):
                s.put("toms", TOMS[i // 2], at + 2 + i / 4, 0.5 + i * 0.05, i * 0.15 - 0.5)
    for start, notes in ((4, creep), (8, creep), (12, creep), (16, pounce), (20, creep)):
        for beat, n, length in notes:
            if start < 12:
                s.put("bell", bell(s, n + 12, length), start * 4 + beat, 0.8, 0.3)
            else:
                for up, g in ((0, 0.8), (-12, 0.5)):
                    s.put("lead", s.synth(n + up, length * 0.93, 2300, 0.7, 0.03, 0.25, 10), start * 4 + beat, g, 0.2 if up else -0.1)
    return s.mix({"bass": -7, "sub": -7, "drums": -2, "toms": -6, "hats": -12, "pad": -11, "bell": -9, "lead": -9},
                 {"bell": 0.8, "lead": 0.5, "toms": 0.4, "pad": 0.5, "hats": 0.15, "drums": 0.1}, 2.6, -3)


def song_swarm():
    """A fight: very fast broken drums, with a wide tune over them."""
    s = Song(172, 48)
    prog = [(30, 1), (38, 0), (33, 0), (28, 0)] * 6
    tune = [(0, 78, 3), (3, 81, 1), (4, 80, 2), (6, 78, 2), (8, 81, 3), (11, 78, 1), (12, 74, 4),
            (16, 76, 3), (19, 81, 1), (20, 83, 2), (22, 81, 2), (24, 80, 4), (28, 83, 2), (30, 76, 2)]
    for bar in range(48):
        root, minor = prog[bar // 2]
        at = bar * 4
        # Bars 24 to 31 drop the drums back for a breath.
        calm = bar < 4 or 24 <= bar < 30
        chord = triad(root + (24 if root < 36 else 12), minor)
        s.kick(at)
        if not calm:
            s.kick(at + 2.5, 0.95)
            if bar % 4 == 3:
                s.kick(at + 1.5, 0.7)
            for beat, g in ((1, 0.8), (3, 0.8), (1.75, 0.2), (2.25, 0.25), (3.75, 0.2)):
                s.put("drums", SNARE, at + beat, g)
        for i in range(8):
            s.put("hats", OPEN if i == 5 and not calm else HAT, at + i / 2, 0.55 if i % 2 else 0.35, 0.3)
        if bar % 8 == 7:
            for i in range(8):
                s.put("drums", SNARE, at + 2 + i / 4, 0.25 + i * 0.06)
        if bar % 8 == 0:
            s.put("hats", CRASH, at, 1.0)
        low = root + (12 if root < 30 else 0)
        for beat, step, length in ((0, 0, 1.4), (1.5, 0, 0.9), (2.5, 12, 0.45), (3, 7, 0.45), (3.5, 0, 0.45)):
            s.put("bass", np.tanh(2.0 * s.synth(low + step, length, 420 if bar % 2 else 600, 1.2, 0.005, 0.06, 18)), at + beat, 0.75)
        s.put("sub", s.synth(low, 3.7, 140, 0, 0.02, 0.2), at)
        for i in range(8):
            n = (chord + [chord[0] + 12])[[0, 2, 3, 1, 2, 3, 1, 2][i]]
            s.put("arp", s.synth(n + 12, 0.35, 1500 + 60 * (bar % 24), 1.2, 0.003, 0.12, 0, True), at + i / 2, 0.6, 0.6 * (-1) ** i)
        if bar % 2 == 0 and bar >= 8:
            for i, n in enumerate(chord):
                s.put("pad", s.synth(n, 8, 1100, 0, 0.3, 0.8, 12), at, 0.5, (i - 1) * 0.8)
    for start in (8, 16, 32, 40):
        for beat, n, length in tune:
            for up, g in ((0, 0.8), (-12, 0.4)) if start != 40 else ((0, 0.8), (-12, 0.4), (12, 0.25)):
                s.put("lead", s.synth(n + up, length * 0.92, 3000, 0.6, 0.015, 0.2, 9), start * 4 + beat, g, 0.25 if up else -0.1)
    for beat, n, length in tune:
        s.put("bell", bell(s, n, length), 24 * 4 + beat, 0.8, 0.2)
    return s.mix({"bass": -8, "sub": -6, "drums": -2, "hats": -12, "arp": -15, "pad": -12, "lead": -9, "bell": -8},
                 {"arp": 0.4, "lead": 0.45, "bell": 0.7, "pad": 0.5, "hats": 0.1, "drums": 0.05}, 1.8, -3)


def song_steel():
    """A fight: a war factory, all hammers and grinding bass."""
    s = Song(112, 28)
    a = [(33, 1), (33, 1), (33, 1), (34, 0)]
    b = [(29, 0), (31, 0), (33, 1), (34, 0)]
    prog = a * 4 + b * 2 + a
    grind = [0, None, 0, 0, None, 0, 3, None, 0, None, 0, 0, 5, None, 3, None]
    call = [(0, 76, 1.5), (1.5, 77, 0.5), (2, 76, 2), (4, 72, 1.5), (5.5, 74, 0.5), (6, 72, 2),
            (8, 69, 1.5), (9.5, 72, 0.5), (10, 76, 2), (12, 77, 2), (14, 74, 2)]
    climb = [(0, 77, 2), (2, 81, 2), (4, 79, 2), (6, 83, 2), (8, 84, 3), (11, 83, 1), (12, 82, 2), (14, 77, 2)]
    hammer = clang([523, 811, 1297, 2089, 3203], 0.5, 11)
    anvil = clang([1180, 1893, 2741, 4127], 0.35, 16)
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        for beat in range(4):
            s.kick(at + beat)
        if bar >= 4:
            for beat in (1, 3):
                s.put("drums", SNARE, at + beat, 0.75)
                s.put("metal", hammer, at + beat, 0.8, -0.2)
            for i in range(8):
                s.put("hats", OPEN if i % 2 else HAT, at + i / 2, 0.55, 0.3)
        for beat, g in ((0.75, 0.5), (1.75, 0.35), (2.5, 0.5), (3.5, 0.4)):
            s.put("metal", anvil, at + beat, g, 0.6 if beat < 2 else -0.6)
        for i, step in enumerate(grind):
            if step is not None:
                # Thirds and fourths only over the home chord; octaves elsewhere.
                n = root + (step if root == 33 else (12 if step else 0))
                s.put("bass", np.tanh(4.0 * s.synth(n, 0.22, 600 + 150 * (bar % 4), 2.0, 0.003, 0.04, 8)), at + i / 4, 0.6)
        s.put("sub", s.synth(root, 3.7, 150, 0, 0.02, 0.2), at)
        if bar >= 8:
            for beat in (0, 0.75, 1.5):
                for i, up in enumerate((12, 19, 24)):
                    s.put("chug", np.tanh(3.0 * s.synth(root + up, 0.4 if beat < 1.5 else 1.8, 1500, 0.8, 0.004, 0.1, 10)), at + beat, 0.5, (i - 1) * 0.8)
        if bar % 4 == 3:
            for i in range(6):
                s.put("toms", TOMS[3 - i // 2], at + 2.5 + i / 4, 0.8, 0.5 - i * 0.2)
        if bar % 8 == 0:
            s.put("hats", CRASH, at, 1.1)
    for start, notes in ((8, call), (12, call), (16, climb), (20, climb), (24, call)):
        for beat, n, length in notes:
            s.put("lead", s.synth(n, length * 0.9, 2800, 1.0, 0.01, 0.15, 12, True), start * 4 + beat, 0.8, -0.1)
            if start >= 16:
                s.put("lead", s.synth(n - 12, length * 0.9, 2200, 0.8, 0.01, 0.15, 12), start * 4 + beat, 0.5, 0.3)
    return s.mix({"bass": -8, "sub": -7, "drums": -2, "metal": -13, "toms": -6, "hats": -13, "chug": -13, "lead": -9},
                 {"metal": 0.35, "lead": 0.45, "chug": 0.15, "toms": 0.3, "hats": 0.1, "drums": 0.06}, 1.8, -3)


def song_stampede():
    """A herd at full run: rolling triplets and a horn call."""
    s = Song(126, 32)
    a = [(40, 1), (40, 1), (36, 0), (38, 0)]
    b = [(33, 1), (36, 0), (31, 0), (35, 0)]
    prog = a * 4 + b * 2 + a * 2
    third = 1 / 3
    call = [(0, 76, 1), (1, 79, 2 * third), (5 * third, 78, third), (2, 76, 1), (3, 71, 1),
            (4, 76, 1), (5, 79, 2 * third), (17 * third, 81, third), (6, 83, 2),
            (8, 84, 1), (9, 83, 2 * third), (29 * third, 79, third), (10, 76, 2),
            (12, 78, 1), (13, 81, 1), (14, 78, 1), (15, 74, 1)]
    wide = [(0, 81, 2), (2, 84, 2), (4, 79, 3), (7, 76, 1), (8, 83, 2), (10, 79, 1), (11, 81, 1), (12, 78, 2), (14, 75, 2)]
    hooves = [(0, 1.0), (2, 0.5), (0, 0.7), (1, 0.8), (0, 0.5), (2, 0.6), (0, 1.0), (3, 0.5), (1, 0.7), (1, 0.8), (2, 0.6), (3, 0.7)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        chord = triad(root + (24 if root < 36 else 12), minor)
        for i, (d, g) in enumerate(hooves):
            s.put("toms", TOMS[d], at + i * third, g * 0.8, (d - 1.5) * 0.5)
            if bar >= 4:
                s.put("hats", HAT, at + i * third, 0.6 if i % 3 == 0 else 0.3, 0.3)
        for beat in range(4):
            if beat % 2 == 0 or bar >= 4:
                s.kick(at + beat, 0.95)
            for off, step in ((0, 0), (2 * third, 12 if beat == 3 else 0)):
                s.put("bass", s.synth(root + step, 0.28, 620, 2.0, 0.003, 0.06, 5), at + beat + off, 1.0 if off == 0 else 0.8)
        if bar >= 4:
            s.put("drums", SNARE, at + 1, 0.65)
            s.put("drums", SNARE, at + 3, 0.65)
        if bar % 2 and bar >= 4:
            # The shout that answers each call.
            for i, n in enumerate(chord):
                for beat in (3, 3 + 2 * third):
                    s.put("shout", s.synth(n, 0.28, 1500, 1.0, 0.02, 0.12, 16), at + beat, 0.7, (i - 1) * 0.8)
        if bar >= 8:
            for i, n in enumerate(chord):
                s.put("pad", s.synth(n, 4, 1000, 0, 0.2, 0.5, 12), at, 0.5, (i - 1) * 0.8)
        if bar % 8 == 7:
            for i in range(6):
                s.put("drums", SNARE, at + 2 + i * third, 0.3 + i * 0.08)
        if bar % 8 == 0:
            s.put("hats", CRASH, at, 1.0)
    for start, notes in ((4, call), (8, call), (12, call), (16, wide), (20, wide), (24, call), (28, call)):
        for beat, n, length in notes:
            layers = ((-12, 0.8),) if start == 4 else ((0, 0.8), (-12, 0.6))
            for up, g in layers:
                s.put("brass", s.synth(n + up, length * 0.9, 2100, 0.8, 0.03, 0.15, 9), start * 4 + beat, g, 0.2 if up else -0.1)
    return s.mix({"bass": -5, "drums": -3, "toms": -5, "hats": -13, "shout": -10, "pad": -13, "brass": -9},
                 {"brass": 0.45, "shout": 0.6, "toms": 0.3, "pad": 0.5, "hats": 0.1, "drums": 0.06}, 2.0, -3)


def song_apex():
    """The other boss tune: a huge organ over racing drums."""
    s = Song(152, 40)
    a = [(26, 1), (26, 1), (34, 0), (33, 0)]
    b = [(31, 1), (26, 1), (34, 0), (33, 0)]
    prog = a * 4 + b + a + b + a * 3
    theme = [(0, 74, 2), (2, 77, 1), (3, 76, 1), (4, 74, 2), (6, 69, 2), (8, 70, 2), (10, 74, 2), (12, 73, 2), (14, 76, 2)]
    answer = [(0, 79, 3), (3, 82, 1), (4, 81, 2), (6, 77, 2), (8, 77, 2), (10, 74, 2), (12, 76, 2), (14, 73, 2)]
    for bar, (root, minor) in enumerate(prog):
        at = bar * 4
        # Bars 16 to 19 fall to half speed before it all comes back.
        slow = 16 <= bar < 20
        low = root + (12 if root < 31 else 0)
        chord = triad(root + (36 if root < 31 else 24), minor)
        if slow:
            s.kick(at)
            s.put("drums", SNARE, at + 2, 0.9)
            for beat, d in ((0, 0), (0.75, 0), (1.5, 1), (2.5, 0), (3, 1), (3.5, 2)):
                s.put("toms", TOMS[d], at + beat, 0.9, (d - 1) * 0.5)
        else:
            for beat in (0, 0.75, 1.5, 2, 2.25, 2.5, 3.5) if bar >= 4 else (0, 1.5, 3):
                s.kick(at + beat, 0.9)
            if bar >= 4:
                s.put("drums", SNARE, at + 1, 0.75)
                s.put("drums", SNARE, at + 3, 0.75)
                for i in range(8):
                    s.put("hats", OPEN if i % 2 else HAT, at + i / 2, 0.55, -0.3)
        for i in range(8):
            # Accents in threes: 3 + 3 + 2.
            hard = i in (0, 3, 6)
            s.put("bass", np.tanh(3.5 * s.synth(low + (12 if i == 6 else 0), 0.42, 900 if hard else 500, 2.0, 0.003, 0.06, 8)), at + i / 2, 0.75 if hard else 0.5)
        s.put("sub", s.synth(low, 3.7, 150, 0, 0.02, 0.2), at)
        for i, n in enumerate(chord):
            for up, g in ((0, 0.5), (12, 0.25)):
                s.put("organ", s.synth(n + up, 3.9, 1700, 0, 0.03, 0.2, 5, True), at, g, (i - 1) * 0.7)
        if bar >= 8 and not slow:
            run = [chord[0], chord[1], chord[2], chord[0] + 12, chord[1] + 12, chord[0] + 12, chord[2], chord[1]]
            for i in range(16):
                s.put("run", s.synth(run[i % 8] + 12, 0.2, 2400, 1.0, 0.003, 0.08, 0, True), at + i / 4, 0.6, 0.5 * (-1) ** i)
        if bar % 4 == 0:
            s.put("hats", CRASH, at, 1.1)
        if bar % 8 == 7 or bar == 19:
            for i in range(16):
                s.put("drums", SNARE, at + i / 4, 0.2 + i * 0.035)
    for start in range(4, 40, 4):
        for beat, n, length in answer if start in (16, 24) else theme:
            for i, up in enumerate((-12, 0) if start < 12 else (-12, 0, 12)):
                s.put("choir", s.synth(n + up, length * 0.95, 1700, 0.3, 0.07, 0.35, 14), start * 4 + beat, [0.6, 0.7, 0.35][i], (i - 1) * 0.6)
    return s.mix({"bass": -8, "sub": -7, "drums": -2, "toms": -4, "hats": -12, "organ": -12, "run": -17, "choir": -8},
                 {"organ": 0.5, "choir": 0.6, "run": 0.4, "toms": 0.35, "hats": 0.1, "drums": 0.06}, 2.4, -3)


SONGS = {"title": song_title, "map": song_map, "trek": song_trek, "shop": song_shop,
         "battle": song_battle, "chase": song_chase, "siege": song_siege, "boss": song_boss,
         "hunt": song_hunt, "swarm": song_swarm, "steel": song_steel, "stampede": song_stampede, "apex": song_apex}

out = sys.argv[1]
wanted = sys.argv[2:] or ["sfx", "roars"] + list(SONGS)
os.makedirs(out, exist_ok=True)
for job in wanted:
    if job in ("sfx", "roars"):
        for name, x in (effects() if job == "sfx" else roars()).items():
            save_wav(os.path.join(out, name + ".wav"), x)
    else:
        raw = os.path.join(out, job + "_raw.wav")
        save_wav(raw, SONGS[job]())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-c:a", "libvorbis", "-q:a", "5", os.path.join(out, "music_" + job + ".ogg")], check=True)
        os.remove(raw)
    print("made", job)
