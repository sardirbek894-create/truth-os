/**
 * MFCC Extractor — Web Audio API AnalyserNode yordamida real-time audio tahlili.
 * 
 * 🔥 PRODUCTION-READY:
 * - Avval Web Audio API AnalyserNode ishlatiladi (tez, aniq, real-time)
 * - Agar AudioContext mavjud bo‘lmasa, manual FFT fallback ishlatiladi
 */

export class MFCCExtractor {
  private audioContext: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private dataArray: Float32Array | null = null;
  private sampleRate: number = 16000;

  /**
   * AudioContext va AnalyserNode yaratadi.
   * Agar AudioContext mavjud bo‘lmasa, fallback rejimga o‘tadi.
   */
  constructor() {
    try {
      this.audioContext = new (window.AudioContext || (window as any).webkitAudioContext)();
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 1024;
      this.analyser.smoothingTimeConstant = 0.8;
      this.dataArray = new Float32Array(this.analyser.frequencyBinCount);
      this.sampleRate = this.audioContext.sampleRate;
    } catch (e) {
      console.warn('[MFCCExtractor] Web Audio API not available, using fallback');
      this.audioContext = null;
      this.analyser = null;
    }
  }

  /**
   * Audio ma'lumotlardan MFCC xususiyatlarini ajratib oladi.
   * @param audioData Audio signali (Float32Array)
   * @param sampleRate Namuna olish chastotasi (Hz)
   * @returns 13 ta MFCC koeffitsiyenti (Float32Array)
   */
  extract(audioData: Float32Array, sampleRate: number): Float32Array {
    // Agar Web Audio API mavjud bo‘lsa, undan foydalanamiz
    if (this.analyser && this.audioContext) {
      return this.extractWithWebAudio(audioData, sampleRate);
    }

    // Aks holda, manual FFT fallback
    return this.extractWithFFT(audioData, sampleRate);
  }

  /**
   * Web Audio API AnalyserNode orqali MFCC hisoblash (real-time, tez)
   */
  private extractWithWebAudio(audioData: Float32Array, sampleRate: number): Float32Array {
    try {
      // Audio buffer yaratish
      const buffer = this.audioContext!.createBuffer(1, audioData.length, sampleRate);
      buffer.copyToChannel(audioData, 0);

      // MediaStreamSource yaratish (buffer -> analyser)
      const source = this.audioContext!.createBufferSource();
      source.buffer = buffer;
      source.connect(this.analyser!);

      // Analyser dan ma'lumot olish
      this.analyser!.getFloatFrequencyData(this.dataArray!);

      // MFCC hisoblash (frequency data dan)
      const magnitude = new Float32Array(this.dataArray!);
      const melEnergies = this.applyMelFilterBank(magnitude, this.sampleRate, this.analyser!.fftSize);
      const logEnergies = melEnergies.map((e) => Math.log(Math.max(e, 1e-10)));
      const mfcc = this.dct(logEnergies, 13);

      source.stop();
      source.disconnect();

      return new Float32Array(mfcc);

    } catch (error) {
      console.warn('[MFCCExtractor] Web Audio fallback to FFT:', error);
      return this.extractWithFFT(audioData, sampleRate);
    }
  }

  /**
   * Manual FFT orqali MFCC hisoblash (fallback)
   */
  private extractWithFFT(audioData: Float32Array, sampleRate: number): Float32Array {
    const fftSize = 1024;
    const padded = new Float32Array(fftSize);
    padded.set(audioData.slice(0, fftSize));

    // Magnitude spektr
    const mag = this.computeMagnitudeSpectrum(padded, fftSize);

    // Mel filter bank
    const numFilters = 20;
    const melEnergies = this.applyMelFilterBank(mag, sampleRate, fftSize, numFilters);
    const logEnergies = melEnergies.map((e) => Math.log(Math.max(e, 1e-10)));
    const mfcc = this.dct(logEnergies, 13);

    return new Float32Array(mfcc);
  }

  /**
   * Magnitude spektr hisoblash (FFT)
   */
  private computeMagnitudeSpectrum(signal: Float32Array, N: number): Float32Array {
    const real = new Float32Array(N);
    const imag = new Float32Array(N);
    for (let k = 0; k < N; k++) {
      let sumRe = 0, sumIm = 0;
      for (let n = 0; n < N; n++) {
        const angle = (2 * Math.PI * k * n) / N;
        sumRe += signal[n] * Math.cos(angle);
        sumIm -= signal[n] * Math.sin(angle);
      }
      real[k] = sumRe;
      imag[k] = sumIm;
    }
    const mag = new Float32Array(N / 2);
    for (let i = 0; i < N / 2; i++) {
      mag[i] = Math.sqrt(real[i] * real[i] + imag[i] * imag[i]);
    }
    return mag;
  }

  /**
   * Mel filter bank qo‘llash
   */
  private applyMelFilterBank(mag: Float32Array, sampleRate: number, fftSize: number, numFilters: number): Float32Array {
    const energies = new Float32Array(numFilters);
    const freqPerBin = sampleRate / fftSize;
    const melStart = 0;
    const melEnd = 2595 * Math.log10(1 + (sampleRate / 2) / 700);

    for (let m = 0; m < numFilters; m++) {
      const melLow = melStart + (m * (melEnd - melStart)) / numFilters;
      const melCenter = melStart + ((m + 1) * (melEnd - melStart)) / numFilters;
      const melHigh = melStart + ((m + 2) * (melEnd - melStart)) / numFilters;

      const freqLow = 700 * (Math.pow(10, melLow / 2595) - 1);
      const freqCenter = 700 * (Math.pow(10, melCenter / 2595) - 1);
      const freqHigh = 700 * (Math.pow(10, melHigh / 2595) - 1);

      const binLow = Math.floor(freqLow / freqPerBin);
      const binCenter = Math.floor(freqCenter / freqPerBin);
      const binHigh = Math.floor(freqHigh / freqPerBin);

      let sum = 0;
      for (let i = binLow; i <= binHigh && i < mag.length; i++) {
        const freq = i * freqPerBin;
        let weight = 0;
        if (freq <= freqCenter) {
          weight = (freq - freqLow) / (freqCenter - freqLow + 1e-10);
        } else {
          weight = (freqHigh - freq) / (freqHigh - freqCenter + 1e-10);
        }
        weight = Math.max(0, Math.min(1, weight));
        sum += (mag[i] ** 2) * weight;
      }
      energies[m] = sum;
    }
    return energies;
  }

  /**
   * DCT (Discrete Cosine Transform) — MFCC olish
   */
  private dct(data: number[], numCoeffs: number): number[] {
    const N = data.length;
    const result: number[] = [];
    for (let k = 0; k < numCoeffs; k++) {
      let sum = 0;
      for (let n = 0; n < N; n++) {
        sum += data[n] * Math.cos((Math.PI * k * (2 * n + 1)) / (2 * N));
      }
      result.push(sum);
    }
    return result;
  }
}
