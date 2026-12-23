/**
 * Short sounds made with the Web Audio API, so the app ships no audio files and works
 * offline. Each sound is a soft tone; the meaning is always also shown in text.
 */
export type SoundKind = "move" | "mistake" | "complete";

interface Tone {
	frequency: number;
	startS: number;
	durationS: number;
}

const TONES: Record<SoundKind, readonly Tone[]> = {
	move: [{ frequency: 660, startS: 0, durationS: 0.06 }],
	mistake: [
		{ frequency: 330, startS: 0, durationS: 0.12 },
		{ frequency: 247, startS: 0.12, durationS: 0.18 },
	],
	complete: [
		{ frequency: 523, startS: 0, durationS: 0.1 },
		{ frequency: 659, startS: 0.1, durationS: 0.1 },
		{ frequency: 784, startS: 0.2, durationS: 0.18 },
	],
};
const VOLUME = 0.08;
const FADE_FLOOR = 0.0001;

let context: AudioContext | null = null;

/** Play a sound. Does nothing where audio is unavailable (tests, old browsers). */
export function playSound(kind: SoundKind): void {
	if (typeof AudioContext === "undefined") {
		return;
	}
	context ??= new AudioContext();
	const audio = context;
	const now = audio.currentTime;
	for (const tone of TONES[kind]) {
		const oscillator = audio.createOscillator();
		const gain = audio.createGain();
		oscillator.type = "sine";
		oscillator.frequency.value = tone.frequency;
		const start = now + tone.startS;
		const end = start + tone.durationS;
		gain.gain.setValueAtTime(VOLUME, start);
		gain.gain.exponentialRampToValueAtTime(FADE_FLOOR, end);
		oscillator.connect(gain).connect(audio.destination);
		oscillator.start(start);
		oscillator.stop(end);
	}
}
