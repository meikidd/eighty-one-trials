import data from '../data/sounds.json';

/**
 * Web Audio for the whole game (docs/DESIGN.md §9.4). Nothing sounds until the player's first click, tap or key (the
 * browser keeps audio locked until then). From that moment the one background tune plays without a break, across the
 * level select, every level and the results, and each scene has its ambience bed under it, crossfaded on a change.
 * One-shots go through `play`, which keeps a burst of the same sound in check (at most VOICES at once, starts at
 * least GAP apart) and nudges the pitch a little so repeats don't sound the same. The top bar's sound button (or M)
 * mutes everything and its slider sets the volume, both remembered.
 *
 * The files are public/assets/audio/<id>.mp3, listed in src/data/sounds.json by tools/audio.py publish with their
 * group, whether they loop and their exact length; a sound with no file yet is skipped without a word.
 */
type Info = { group: string; loop: boolean; samples: number };
/** The ambience bed playing (src is null while its file still loads). */
type Bed = { id: string; gain: GainNode; src: AudioBufferSourceNode | null };
const SOUNDS: Record<string, Info> = data.sounds;
const RATE = data.rate;

/** Bus levels. The files are already evened out (one-shots about -18 LUFS, the tune -22, the beds -26). */
const BUS = { music: 0.55, ambience: 0.6, sfx: 0.9 } as const;
const VOICES = 3;
const GAP = 0.045;
const MAX_VOICES = 24;
const BED_FADE = 1.5;
const MUSIC_FADE_IN = 3;
/** LAME's usual start delay, in case a browser's decoder keeps it (see `loopOf`). */
const MP3_DELAY = 1105;
const MUTE_KEY = 'sound-muted';
const VOLUME_KEY = 'sound-volume';

export type Scene = 'title' | 'baigu' | 'huoyan' | 'pansi';

export interface PlayOpts {
  /** Gain, 1 = as published. */
  vol?: number;
  /** Largest random pitch change either way (0.05 = 5%); 0 for sounds that must keep their pitch (gongs, stings). */
  pitch?: number;
  /** Seconds from now. */
  delay?: number;
  /** -1 left .. 1 right. */
  pan?: number;
  /** Playback speed before the random nudge (1.2: a fifth higher and shorter). */
  rate?: number;
  /** The name a burst is counted under (VOICES, GAP), when the file stands in for another sound: the hover tap is the
   *  click's file, and must not crowd out the click that follows it. */
  voice?: string;
  /** Tighter limits for a sound that comes thick and fast (the towers' blows): at most this many at once ... */
  voices?: number;
  /** ... and starts at least this many seconds apart. */
  gap?: number;
}

class AudioEngine {
  private ctx: AudioContext | null = null;
  private master!: GainNode;
  private bus!: Record<keyof typeof BUS, GainNode>;
  private readonly buffers = new Map<string, Promise<AudioBuffer | null>>();
  private readonly lastStart = new Map<string, number>();
  private readonly voicesOf = new Map<string, number>();
  private voices = 0;
  private scene: Scene | null = null;
  private bed: Bed | null = null;
  private musicStarted = false;
  muted = localStorage.getItem(MUTE_KEY) === '1';
  /** The player's volume, 0 to 1 (remembered); the master gain is its square, so the slider's middle sounds halfway. */
  volume = clampVolume(Number(localStorage.getItem(VOLUME_KEY) ?? 1));

  /** Once at boot. Several gesture events are listened to because browsers differ in which one counts (iOS: touchend). */
  init(): void {
    const unlock = () => this.unlock();
    for (const type of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown'])
      window.addEventListener(type, unlock, { capture: true, passive: true });
    window.addEventListener('keydown', (e) => {
      if (e.key.toLowerCase() === 'm' && !e.repeat && !e.metaKey && !e.ctrlKey) this.setMuted(!this.muted);
    });
    document.addEventListener('visibilitychange', () => this.wake());
  }

  setMuted(m: boolean): void {
    this.muted = m;
    localStorage.setItem(MUTE_KEY, m ? '1' : '0');
    this.wake();
  }

  setVolume(v: number): void {
    this.volume = clampVolume(v);
    localStorage.setItem(VOLUME_KEY, String(this.volume));
    if (this.ctx) this.master.gain.setTargetAtTime(this.volume ** 2, this.ctx.currentTime, 0.02);
  }

  /** The scene whose ambience bed should be playing. */
  setScene(scene: Scene): void {
    this.scene = scene;
    this.applyScene();
  }

  /** Plays a one-shot; quietly does nothing when audio is locked, muted, or the sound has no file. */
  play(id: string, o: PlayOpts = {}): void {
    const ctx = this.ctx;
    if (!ctx || ctx.state !== 'running' || !SOUNDS[id]) return;
    const key = o.voice ?? id;
    const at = ctx.currentTime + (o.delay ?? 0);
    if (at - (this.lastStart.get(key) ?? -1) < (o.gap ?? GAP)) return;
    if ((this.voicesOf.get(key) ?? 0) >= (o.voices ?? VOICES) || this.voices >= MAX_VOICES) return;
    this.lastStart.set(key, at);
    this.count(key, 1);
    void this.load(id).then((buf) => {
      if (!buf) return this.count(key, -1);
      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.playbackRate.value = (o.rate ?? 1) * (1 + (o.pitch ?? 0.05) * (Math.random() * 2 - 1));
      const gain = ctx.createGain();
      gain.gain.value = o.vol ?? 1;
      src.connect(gain);
      let out: AudioNode = gain;
      if (o.pan) {
        const p = ctx.createStereoPanner();
        p.pan.value = Math.max(-1, Math.min(1, o.pan));
        out = gain.connect(p);
      }
      out.connect(this.bus.sfx);
      src.onended = () => {
        this.count(key, -1);
        out.disconnect();
      };
      src.start(Math.max(at, ctx.currentTime));
    });
  }

  /** Lowers the tune for a while, under a sting (a boss arriving, the end of a level). */
  duck(seconds: number, level = 0.35): void {
    const ctx = this.ctx;
    if (!ctx) return;
    const g = this.bus.music.gain;
    const t = ctx.currentTime;
    g.cancelScheduledValues(t);
    g.setValueAtTime(g.value, t);
    g.linearRampToValueAtTime(BUS.music * level, t + 0.3);
    g.setValueAtTime(BUS.music * level, t + seconds);
    g.linearRampToValueAtTime(BUS.music, t + seconds + 2);
  }

  private unlock(): void {
    if (this.ctx) return this.wake();
    const ctx = new AudioContext();
    this.ctx = ctx;
    this.master = ctx.createGain();
    this.master.gain.value = this.volume ** 2;
    this.master.connect(ctx.destination);
    const bus = (v: number) => {
      const g = ctx.createGain();
      g.gain.value = v;
      g.connect(this.master);
      return g;
    };
    this.bus = { music: bus(BUS.music), ambience: bus(BUS.ambience), sfx: bus(BUS.sfx) };
    for (const [id, s] of Object.entries(SOUNDS)) if (!s.loop) void this.load(id); // the one-shots are small: all now
    void this.startMusic();
    this.applyScene();
    this.wake();
  }

  /** Runs or holds the audio clock: held while muted or while the page is hidden. */
  private wake(): void {
    const ctx = this.ctx;
    if (!ctx) return;
    if (this.muted || document.hidden) void ctx.suspend();
    else if (ctx.state !== 'running') void ctx.resume();
  }

  private count(id: string, d: number): void {
    this.voicesOf.set(id, (this.voicesOf.get(id) ?? 0) + d);
    this.voices += d;
  }

  private load(id: string): Promise<AudioBuffer | null> {
    let p = this.buffers.get(id);
    if (!p) {
      const ctx = this.ctx!;
      p = fetch(`${import.meta.env.BASE_URL}assets/audio/${id}.mp3`)
        .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(r.statusText))))
        .then((a) => ctx.decodeAudioData(a))
        .catch(() => null);
      this.buffers.set(id, p);
    }
    return p;
  }

  /**
   * A looping source over exactly the published samples. Browsers that strip the mp3 encoder's padding give a buffer
   * of that length and loop it whole; one that keeps it gives a longer buffer, and the loop then skips the start delay
   * and stops short of the end padding, so the seam built by tools/audio.py still closes.
   */
  private loopOf(id: string, buf: AudioBuffer): { src: AudioBufferSourceNode; offset: number } {
    const src = this.ctx!.createBufferSource();
    src.buffer = buf;
    src.loop = true;
    const want = SOUNDS[id]!.samples / RATE;
    const extra = buf.duration - want;
    let offset = 0;
    if (extra > 0.002) {
      offset = Math.min(MP3_DELAY / RATE, extra);
      src.loopStart = offset;
      src.loopEnd = offset + want;
    }
    return { src, offset };
  }

  private async startMusic(): Promise<void> {
    if (this.musicStarted || !SOUNDS.bgm) return;
    this.musicStarted = true;
    const buf = await this.load('bgm');
    const ctx = this.ctx;
    if (!buf || !ctx) return;
    const { src, offset } = this.loopOf('bgm', buf);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, ctx.currentTime);
    g.gain.linearRampToValueAtTime(1, ctx.currentTime + MUSIC_FADE_IN);
    src.connect(g).connect(this.bus.music);
    src.start(ctx.currentTime, offset);
  }

  private applyScene(): void {
    const ctx = this.ctx;
    if (!ctx || !this.scene) return;
    const id = `amb-${this.scene}`;
    if (this.bed?.id === id) return;
    const t = ctx.currentTime;
    if (this.bed) {
      const old = this.bed;
      old.gain.gain.cancelScheduledValues(t);
      old.gain.gain.setValueAtTime(old.gain.gain.value, t);
      old.gain.gain.linearRampToValueAtTime(0, t + BED_FADE);
      old.src?.stop(t + BED_FADE + 0.05);
      this.bed = null;
    }
    if (!SOUNDS[id]) return;
    const gain = ctx.createGain();
    gain.connect(this.bus.ambience);
    const bed: Bed = { id, gain, src: null };
    this.bed = bed;
    void this.load(id).then((buf) => {
      if (!buf || this.bed !== bed) return; // the scene changed again while it loaded
      const { src, offset } = this.loopOf(id, buf);
      const now = ctx.currentTime;
      gain.gain.setValueAtTime(0, now);
      gain.gain.linearRampToValueAtTime(1, now + BED_FADE);
      src.connect(gain);
      src.start(now, offset);
      bed.src = src;
    });
  }
}

function clampVolume(v: number): number {
  return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : 1;
}

export const audio = new AudioEngine();
