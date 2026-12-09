/**
 * Opt-in warm cafe ambient synthesizer (gentle Rhodes chord + soft rain texture).
 */
class CafeAmbientAudio {
  constructor() {
    this.isPlaying = false;
    this.ctx = null;
    this.masterGain = null;
    this.nodes = [];
    this.progress = 0;
  }

  toggle() {
    if (this.isPlaying) {
      this.stop();
    } else {
      this.start();
    }
    return this.isPlaying;
  }

  start() {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;

    if (!this.ctx) {
      this.ctx = new AudioCtx();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume();
    }

    const now = this.ctx.currentTime;
    this.masterGain = this.ctx.createGain();
    this.masterGain.gain.setValueAtTime(0.0001, now);
    this.masterGain.gain.exponentialRampToValueAtTime(0.18, now + 1.2);
    this.masterGain.connect(this.ctx.destination);

    // Warm Fmaj9 lo-fi chord drone
    const freqs = [174.61, 220.0, 261.63, 329.63, 392.0];
    freqs.forEach((f, idx) => {
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = idx % 2 === 0 ? 'sine' : 'triangle';
      osc.frequency.setValueAtTime(f, now);

      const filter = this.ctx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.setValueAtTime(520, now);

      g.gain.setValueAtTime(0.09 / freqs.length, now);
      osc.connect(filter);
      filter.connect(g);
      g.connect(this.masterGain);
      osc.start(now);
      this.nodes.push(osc);
    });

    // Gentle filtered vinyl / morning rain hiss
    const bufLen = this.ctx.sampleRate * 2;
    const noiseBuf = this.ctx.createBuffer(1, bufLen, this.ctx.sampleRate);
    const out = noiseBuf.getChannelData(0);
    for (let i = 0; i < bufLen; i++) {
      out[i] = (Math.random() * 2 - 1) * 0.2;
    }
    const noise = this.ctx.createBufferSource();
    noise.buffer = noiseBuf;
    noise.loop = true;

    const lp = this.ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.setValueAtTime(700, now);

    const nGain = this.ctx.createGain();
    nGain.gain.setValueAtTime(0.08, now);

    noise.connect(lp);
    lp.connect(nGain);
    nGain.connect(this.masterGain);
    noise.start(now);
    this.nodes.push(noise);

    this.isPlaying = true;
  }

  stop() {
    if (!this.ctx || !this.masterGain) {
      this.isPlaying = false;
      return;
    }
    const now = this.ctx.currentTime;
    this.masterGain.gain.cancelScheduledValues(now);
    this.masterGain.gain.linearRampToValueAtTime(0.0001, now + 0.35);

    const toStop = this.nodes.slice();
    this.nodes = [];
    setTimeout(() => {
      toStop.forEach((n) => {
        try {
          n.stop();
        } catch (_) {}
      });
    }, 380);
    this.isPlaying = false;
  }
}

export const cafeAudio = new CafeAmbientAudio();
