/**
 * Focus audio, made in the browser with the Web Audio API.
 *
 * Nothing here is a recording: chords, bass, drums, vinyl crackle and rain are
 * synthesised live from oscillators and noise, so there is no licence to track,
 * nothing to download, and it works on the office VM with no internet.
 *
 * The music is a slow, seeded walk: every 32 bars a new "track" starts with a new
 * key and tempo, every 8 bars a new chord progression, and small random choices
 * (ghost hats, a re-struck chord, a sparse melody) keep it from looping audibly.
 *
 * Pause suspends the AudioContext, which freezes its clock, so play resumes
 * exactly where it stopped and no scheduled note is lost or doubled.
 */

export type Layer = "beats" | "rain";

type Quality = "maj9" | "m9" | "dom9" | "m7" | "maj7" | "dom13";
const SHAPES: Record<Quality, number[]> = {
  maj9: [0, 4, 7, 11, 14],
  m9: [0, 3, 7, 10, 14],
  dom9: [0, 4, 10, 14],
  m7: [0, 3, 7, 10],
  maj7: [0, 4, 7, 11],
  dom13: [0, 4, 10, 14, 21],
};

/** Root offsets from the key, with chord quality. All diatonic to a major key. */
const PROGRESSIONS: Array<Array<[number, Quality]>> = [
  [[2, "m9"], [7, "dom9"], [0, "maj9"], [9, "m9"]], // ii V I vi
  [[0, "maj9"], [9, "m9"], [5, "maj9"], [4, "m7"]], // I vi IV iii
  [[5, "maj9"], [4, "m7"], [2, "m9"], [0, "maj9"]], // IV iii ii I
  [[9, "m9"], [5, "maj9"], [0, "maj9"], [7, "dom13"]], // vi IV I V
  [[2, "m9"], [4, "m7"], [5, "maj7"], [7, "dom9"]], // ii iii IV V
  [[5, "maj9"], [7, "dom13"], [4, "m7"], [9, "m9"]], // IV V iii vi
];
/** MIDI note of each key's tonic, low register. */
const KEYS = [48, 50, 51, 53, 55, 56, 46];
const PENTATONIC = [0, 2, 4, 7, 9];

const midi = (n: number) => 440 * Math.pow(2, (n - 69) / 12);

function mulberry32(a: number) {
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export class FocusAudio {
  private ctx: AudioContext | null = null;
  private master!: GainNode;
  private beatsBus!: GainNode;
  private rainBus!: GainNode;
  private keysBus!: GainNode;
  private drumBus!: GainNode;
  private drumGate!: GainNode;
  private reverbSend!: GainNode;
  private wow!: GainNode;
  private noise!: AudioBuffer;
  private pink!: AudioBuffer;
  private timer: number | null = null;
  private rand = mulberry32((Date.now() / 1000) | 0);

  private layers: Record<Layer, boolean> = { beats: true, rain: false };
  private volume = 0.6;
  private playing = false;

  // Song state.
  private nextStep = 0; // AudioContext time of the next 16th
  private step = 0; // 16th index in the bar
  private bar = 0; // bar index in the track
  private bpm = 76;
  private key = 50;
  private prog = PROGRESSIONS[0];
  private voicing: number[] = [];
  private melodyIdx = 7;

  get isPlaying() {
    return this.playing;
  }

  setVolume(v: number) {
    this.volume = Math.max(0, Math.min(1, v));
    if (this.ctx) this.master.gain.setTargetAtTime(this.gainFor(this.volume), this.ctx.currentTime, 0.08);
  }

  setLayers(layers: Record<Layer, boolean>) {
    this.layers = { ...layers };
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    this.beatsBus.gain.setTargetAtTime(layers.beats ? 1 : 0, t, 0.4);
    this.drumGate.gain.setTargetAtTime(layers.beats ? 1 : 0, t, 0.4);
    this.rainBus.gain.setTargetAtTime(layers.rain ? 1 : 0, t, 0.6);
  }

  /** Must be called from a user gesture (click or key press). */
  async play() {
    if (!this.ctx) this.build();
    const ctx = this.ctx!;
    if (ctx.state === "suspended") await ctx.resume();
    this.master.gain.cancelScheduledValues(ctx.currentTime);
    this.master.gain.setValueAtTime(0, ctx.currentTime);
    this.master.gain.setTargetAtTime(this.gainFor(this.volume), ctx.currentTime, 0.35);
    if (this.nextStep < ctx.currentTime) this.nextStep = ctx.currentTime + 0.12;
    this.playing = true;
    if (this.timer === null) this.timer = window.setInterval(() => this.schedule(), 60);
  }

  async pause() {
    if (!this.ctx || !this.playing) return;
    this.playing = false;
    const ctx = this.ctx;
    this.master.gain.setTargetAtTime(0, ctx.currentTime, 0.12);
    if (this.timer !== null) {
      clearInterval(this.timer);
      this.timer = null;
    }
    await new Promise((r) => setTimeout(r, 450));
    if (!this.playing && ctx.state === "running") await ctx.suspend();
  }

  dispose() {
    if (this.timer !== null) clearInterval(this.timer);
    this.timer = null;
    this.playing = false;
    void this.ctx?.close();
    this.ctx = null;
  }

  /** Perceived loudness is roughly quadratic in gain. */
  private gainFor(v: number) {
    return v * v * 0.6;
  }

  private build() {
    const ctx = new AudioContext({ latencyHint: "playback" });
    this.ctx = ctx;

    this.master = ctx.createGain();
    this.master.gain.value = 0;
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -14;
    limiter.ratio.value = 6;
    this.master.connect(limiter).connect(ctx.destination);

    // Beats: everything goes through a warm low-pass and a soft tape saturation.
    this.beatsBus = ctx.createGain();
    this.beatsBus.gain.value = this.layers.beats ? 1 : 0;
    const warm = ctx.createBiquadFilter();
    warm.type = "lowpass";
    warm.frequency.value = 2600;
    warm.Q.value = 0.4;
    const tape = ctx.createWaveShaper();
    const curve = new Float32Array(1024);
    for (let i = 0; i < curve.length; i++) {
      const x = (i / (curve.length - 1)) * 2 - 1;
      curve[i] = Math.tanh(1.6 * x) / Math.tanh(1.6);
    }
    tape.curve = curve;
    this.beatsBus.connect(warm).connect(tape).connect(this.master);

    this.keysBus = ctx.createGain();
    this.keysBus.gain.value = 0.26;
    this.keysBus.connect(this.beatsBus);
    // Drums skip the dark low-pass so the hats keep a little air, but still hit the tape.
    this.drumBus = ctx.createGain();
    this.drumBus.gain.value = 0.5;
    const drumTone = ctx.createBiquadFilter();
    drumTone.type = "lowpass";
    drumTone.frequency.value = 9000;
    const drumGate = ctx.createGain(); // follows the beats layer on/off
    this.drumBus.connect(drumTone).connect(drumGate).connect(tape);
    this.drumGate = drumGate;
    drumGate.gain.value = this.layers.beats ? 1 : 0;

    // A small room: convolution with a decaying noise burst.
    const verb = ctx.createConvolver();
    const len = Math.round(ctx.sampleRate * 2.4);
    const ir = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = ir.getChannelData(ch);
      for (let i = 0; i < len; i++) d[i] = (this.rand() * 2 - 1) * Math.pow(1 - i / len, 3.2);
    }
    verb.buffer = ir;
    this.reverbSend = ctx.createGain();
    this.reverbSend.gain.value = 0.32;
    this.reverbSend.connect(verb).connect(this.beatsBus);

    // Tape wow: one slow LFO bends the pitch of every keys voice together.
    const lfo = ctx.createOscillator();
    lfo.frequency.value = 0.33;
    this.wow = ctx.createGain();
    this.wow.gain.value = 7; // cents
    lfo.connect(this.wow);
    lfo.start();

    // Noise buffers.
    const n = ctx.sampleRate * 2;
    this.noise = ctx.createBuffer(1, n, ctx.sampleRate);
    const wd = this.noise.getChannelData(0);
    for (let i = 0; i < n; i++) wd[i] = this.rand() * 2 - 1;
    const pn = ctx.sampleRate * 6;
    this.pink = ctx.createBuffer(2, pn, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = this.pink.getChannelData(ch);
      let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (let i = 0; i < pn; i++) {
        const w = this.rand() * 2 - 1;
        b0 = 0.99886 * b0 + w * 0.0555179;
        b1 = 0.99332 * b1 + w * 0.0750759;
        b2 = 0.969 * b2 + w * 0.153852;
        b3 = 0.8665 * b3 + w * 0.3104856;
        b4 = 0.55 * b4 + w * 0.5329522;
        b5 = -0.7616 * b5 - w * 0.016898;
        d[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11;
        b6 = w * 0.115926;
      }
      // Cross-fade the loop seam.
      const fade = Math.round(ctx.sampleRate * 0.05);
      for (let i = 0; i < fade; i++) {
        const k = i / fade;
        d[i] = d[i] * k + d[pn - fade + i] * (1 - k);
      }
    }

    // Vinyl bed under the beats.
    const hiss = ctx.createBufferSource();
    hiss.buffer = this.pink;
    hiss.loop = true;
    const hissHp = ctx.createBiquadFilter();
    hissHp.type = "highpass";
    hissHp.frequency.value = 1400;
    const hissGain = ctx.createGain();
    hissGain.gain.value = 0.045;
    hiss.connect(hissHp).connect(hissGain).connect(this.beatsBus);
    hiss.start();

    // Rain: pink noise shaped into a soft, wide wash.
    this.rainBus = ctx.createGain();
    this.rainBus.gain.value = this.layers.rain ? 1 : 0;
    this.rainBus.connect(this.master);
    const rain = ctx.createBufferSource();
    rain.buffer = this.pink;
    rain.loop = true;
    const rainLp = ctx.createBiquadFilter();
    rainLp.type = "lowpass";
    rainLp.frequency.value = 3200;
    const rainHp = ctx.createBiquadFilter();
    rainHp.type = "highpass";
    rainHp.frequency.value = 280;
    const rainGain = ctx.createGain();
    rainGain.gain.value = 0.9;
    rain.connect(rainHp).connect(rainLp).connect(rainGain).connect(this.rainBus);
    rain.start(0, 2.1);
    // Gusts: the wash swells and settles over about 20 seconds.
    const gust = ctx.createOscillator();
    gust.frequency.value = 0.05;
    const gustDepth = ctx.createGain();
    gustDepth.gain.value = 0.25;
    gust.connect(gustDepth).connect(rainGain.gain);
    gust.start();

    this.nextStep = ctx.currentTime + 0.12;
    this.newTrack();
  }

  private schedule() {
    const ctx = this.ctx;
    if (!ctx || !this.playing) return;
    // Background tabs fire timers about once a second: look further ahead there.
    const ahead = document.hidden ? 1.6 : 0.3;
    while (this.nextStep < ctx.currentTime + ahead) {
      this.playStep(this.nextStep);
      const sixteenth = 60 / this.bpm / 4;
      this.nextStep += sixteenth;
      this.step++;
      if (this.step === 16) {
        this.step = 0;
        this.bar++;
        if (this.bar === 32) this.newTrack();
        else if (this.bar % 8 === 0) this.prog = this.pick(PROGRESSIONS);
      }
    }
    // Rain drops and vinyl crackle are sprinkled in real time.
    if (this.layers.rain) for (let i = 0; i < 3; i++) if (this.rand() < 0.5) this.drop(ctx.currentTime + this.rand() * 0.06);
    if (this.layers.beats && this.rand() < 0.35) this.crackle(ctx.currentTime + this.rand() * 0.06);
  }

  private newTrack() {
    this.bar = 0;
    this.step = 0;
    this.bpm = 70 + Math.floor(this.rand() * 12);
    this.key = this.pick(KEYS);
    this.prog = this.pick(PROGRESSIONS);
    this.melodyIdx = 5 + Math.floor(this.rand() * 4);
  }

  private pick<T>(xs: T[]): T {
    return xs[Math.floor(this.rand() * xs.length)];
  }

  private playStep(t0: number) {
    const sixteenth = 60 / this.bpm / 4;
    // Lazy swing on the off 16ths, plus a little human drift.
    const t = t0 + (this.step % 2 === 1 ? sixteenth * 0.22 : 0) + (this.rand() - 0.5) * 0.008;
    const s = this.step;
    const barLen = sixteenth * 16;
    const [root, quality] = this.prog[this.bar % 4];
    const intro = this.bar < 2; // each track opens with keys only
    const breakdown = this.bar >= 24 && this.bar < 26;

    if (s === 0) {
      this.voicing = this.voice(root, quality);
      this.chord(t, this.voicing, barLen * 0.98, 0.9);
      if (!intro) this.bass(t, this.key - 12 + root, barLen * 0.45);
    }
    if (s === 6 && this.rand() < 0.35) this.chord(t, this.voicing.slice(1), barLen * 0.5, 0.45);
    if (s === 10 && !intro && this.rand() < 0.6) this.bass(t, this.key - 12 + root + (this.rand() < 0.3 ? 7 : 0), barLen * 0.3);

    if (!intro && !breakdown) {
      const bar = this.bar % 4;
      if (s === 0 || (s === 10 && bar !== 3) || (s === 7 && bar === 1) || (s === 14 && bar === 3 && this.rand() < 0.5)) this.kick(t, s === 0 ? 1 : 0.8);
      if (s === 4 || s === 12) this.snare(t, 0.9);
      if (s === 15 && this.rand() < 0.15) this.snare(t, 0.25);
      if (s % 2 === 0) this.hat(t, s % 4 === 0 ? 0.55 : 0.8);
      else if (this.rand() < 0.12) this.hat(t, 0.3);
    }

    // A sparse melody on 8ths, moving step-wise through the pentatonic scale.
    if (!intro && s % 2 === 0 && this.rand() < (this.bar % 8 >= 4 ? 0.22 : 0.1)) {
      this.melodyIdx = Math.max(0, Math.min(12, this.melodyIdx + this.pick([-2, -1, -1, 1, 1, 2, 0])));
      const n = this.key + 24 + Math.floor(this.melodyIdx / 5) * 12 + PENTATONIC[this.melodyIdx % 5];
      this.bell(t, n, sixteenth * this.pick([2, 3, 4, 6]), 0.5 + this.rand() * 0.3);
    }
  }

  /** Close voicing of the chord in the middle register. */
  private voice(root: number, q: Quality) {
    const notes = SHAPES[q].map((iv) => {
      let n = this.key + root + iv;
      while (n < 55) n += 12;
      while (n > 77) n -= 12;
      return n;
    });
    return Array.from(new Set(notes)).sort((a, b) => a - b);
  }

  private chord(t: number, notes: number[], dur: number, vel: number) {
    notes.forEach((n, i) => this.keys(t + i * 0.018, n, dur, vel * (0.85 + this.rand() * 0.15)));
  }

  /** Electric-piano-ish: a sine body, a soft triangle, and a quick bell partial. */
  private keys(t: number, n: number, dur: number, vel: number) {
    const ctx = this.ctx!;
    const f = midi(n);
    const out = ctx.createGain();
    out.gain.setValueAtTime(0, t);
    out.gain.linearRampToValueAtTime(vel * 0.5, t + 0.012);
    out.gain.setTargetAtTime(vel * 0.28, t + 0.02, 0.35);
    out.gain.setTargetAtTime(0, t + dur, 0.25);
    out.connect(this.keysBus);
    out.connect(this.reverbSend);

    const body = ctx.createOscillator();
    body.type = "sine";
    body.frequency.value = f;
    this.wow.connect(body.detune);
    const tri = ctx.createOscillator();
    tri.type = "triangle";
    tri.frequency.value = f;
    tri.detune.value = 5;
    this.wow.connect(tri.detune);
    const triG = ctx.createGain();
    triG.gain.value = 0.25;
    const bell = ctx.createOscillator();
    bell.type = "sine";
    bell.frequency.value = f * 4;
    const bellG = ctx.createGain();
    bellG.gain.setValueAtTime(0.12 * vel, t);
    bellG.gain.setTargetAtTime(0, t + 0.01, 0.06);

    body.connect(out);
    tri.connect(triG).connect(out);
    bell.connect(bellG).connect(out);
    const end = t + dur + 1.4;
    for (const o of [body, tri, bell]) {
      o.start(t);
      o.stop(end);
    }
    body.onended = () => {
      this.wow.disconnect(body.detune);
      this.wow.disconnect(tri.detune);
    };
  }

  private bell(t: number, n: number, dur: number, vel: number) {
    const ctx = this.ctx!;
    const o = ctx.createOscillator();
    o.type = "sine";
    o.frequency.value = midi(n);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vel * 0.32, t + 0.008);
    g.gain.setTargetAtTime(0, t + 0.02, Math.max(0.12, dur * 0.4));
    o.connect(g);
    g.connect(this.keysBus);
    g.connect(this.reverbSend);
    o.start(t);
    o.stop(t + dur + 1.2);
  }

  private bass(t: number, n: number, dur: number) {
    const ctx = this.ctx!;
    while (n > 45) n -= 12;
    while (n < 33) n += 12;
    const o = ctx.createOscillator();
    o.type = "triangle";
    o.frequency.value = midi(n);
    const lp = ctx.createBiquadFilter();
    lp.type = "lowpass";
    lp.frequency.value = 320;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.36, t + 0.02);
    g.gain.setTargetAtTime(0.2, t + 0.05, 0.2);
    g.gain.setTargetAtTime(0, t + dur, 0.08);
    o.connect(lp).connect(g).connect(this.beatsBus);
    o.start(t);
    o.stop(t + dur + 0.6);
  }

  private kick(t: number, vel: number) {
    const ctx = this.ctx!;
    const o = ctx.createOscillator();
    o.frequency.setValueAtTime(110, t);
    o.frequency.exponentialRampToValueAtTime(42, t + 0.11);
    const g = ctx.createGain();
    g.gain.setValueAtTime(vel * 0.8, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.34);
    o.connect(g).connect(this.drumBus);
    o.start(t);
    o.stop(t + 0.4);
  }

  private noiseHit(t: number, type: BiquadFilterType, freq: number, q: number, vel: number, decay: number, dest: AudioNode) {
    const ctx = this.ctx!;
    const src = ctx.createBufferSource();
    src.buffer = this.noise;
    const f = ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = freq;
    f.Q.value = q;
    const g = ctx.createGain();
    g.gain.setValueAtTime(vel, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + decay);
    src.connect(f).connect(g).connect(dest);
    src.start(t, this.rand() * 1.5);
    src.stop(t + decay + 0.02);
  }

  private snare(t: number, vel: number) {
    this.noiseHit(t, "bandpass", 1900, 0.8, vel * 0.55, 0.2, this.drumBus);
    const ctx = this.ctx!;
    const o = ctx.createOscillator();
    o.type = "triangle";
    o.frequency.setValueAtTime(200, t);
    o.frequency.exponentialRampToValueAtTime(150, t + 0.08);
    const g = ctx.createGain();
    g.gain.setValueAtTime(vel * 0.35, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.1);
    o.connect(g).connect(this.drumBus);
    g.connect(this.reverbSend);
    o.start(t);
    o.stop(t + 0.12);
  }

  private hat(t: number, vel: number) {
    this.noiseHit(t, "highpass", 6500, 0.6, vel * 0.22, 0.05, this.drumBus);
  }

  private crackle(t: number) {
    this.noiseHit(t, "highpass", 2500 + this.rand() * 3000, 1, 0.05 + this.rand() * 0.1, 0.004 + this.rand() * 0.006, this.beatsBus);
  }

  private drop(t: number) {
    this.noiseHit(t, "bandpass", 1800 + this.rand() * 4200, 4 + this.rand() * 6, 0.05 + this.rand() * 0.12, 0.02 + this.rand() * 0.03, this.rainBus);
  }
}
