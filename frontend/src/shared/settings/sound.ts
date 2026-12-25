/**
 * Short sounds made with the Web Audio API, so the app ships no audio files and works offline.
 * A move is a knock, like a wooden piece on a board; other events add tones. The meaning is
 * always also shown on the page.
 */
export type SoundKind =
	"move" | "capture" | "castle" | "check" | "promotion" | "premove" | "mistake" | "complete";

/** A piece put on the board: a click of filtered noise over a short low thump. */
interface Knock {
	startS: number;
	/** 1 is a normal move; higher sounds lighter. */
	pitch: number;
	volume: number;
}

interface Tone {
	frequency: number;
	startS: number;
	durationS: number;
}

interface Sound {
	knocks: readonly Knock[];
	tones: readonly Tone[];
}

const KNOCK: Knock = { startS: 0, pitch: 1, volume: 1 };

const SOUNDS: Record<SoundKind, Sound> = {
	move: { knocks: [KNOCK], tones: [] },
	capture: {
		knocks: [
			{ startS: 0, pitch: 1.7, volume: 0.9 },
			{ startS: 0.045, pitch: 0.85, volume: 1.2 },
		],
		tones: [],
	},
	castle: { knocks: [KNOCK, { startS: 0.11, pitch: 1.15, volume: 0.9 }], tones: [] },
	check: { knocks: [KNOCK], tones: [{ frequency: 880, startS: 0.04, durationS: 0.14 }] },
	promotion: {
		knocks: [KNOCK],
		tones: [
			{ frequency: 587, startS: 0.05, durationS: 0.09 },
			{ frequency: 880, startS: 0.14, durationS: 0.16 },
		],
	},
	premove: { knocks: [{ startS: 0, pitch: 1.5, volume: 0.45 }], tones: [] },
	mistake: {
		knocks: [],
		tones: [
			{ frequency: 330, startS: 0.12, durationS: 0.12 },
			{ frequency: 247, startS: 0.24, durationS: 0.18 },
		],
	},
	complete: {
		knocks: [],
		tones: [
			{ frequency: 523, startS: 0.12, durationS: 0.1 },
			{ frequency: 659, startS: 0.22, durationS: 0.1 },
			{ frequency: 784, startS: 0.32, durationS: 0.18 },
		],
	},
};

const TONE_VOLUME = 0.07;
const CLICK_VOLUME = 0.5;
const THUMP_VOLUME = 0.35;
const CLICK_S = 0.03;
const THUMP_S = 0.07;
const CLICK_HZ = 1700;
const THUMP_HZ = 210;
const FADE_FLOOR = 0.0001;

let context: AudioContext | null = null;
let noise: AudioBuffer | null = null;

/** The sound of a move, from its notation: check matters most, then what the piece did. */
export function moveSound(san: string): SoundKind {
	if (/[+#]$/.test(san)) {
		return "check";
	}
	if (san.includes("=")) {
		return "promotion";
	}
	if (san.startsWith("O-O")) {
		return "castle";
	}
	return san.includes("x") ? "capture" : "move";
}

/** Play a sound. Does nothing where audio is unavailable (tests, old browsers). */
export function playSound(kind: SoundKind): void {
	if (typeof AudioContext === "undefined") {
		return;
	}
	context ??= new AudioContext();
	const audio = context;
	if (audio.state === "suspended") {
		// Browsers keep audio off until the first click or key press on the page.
		void audio.resume();
	}
	const { knocks, tones } = SOUNDS[kind];
	for (const knock of knocks) {
		playKnock(audio, knock);
	}
	for (const { frequency, startS, durationS } of tones) {
		playTone(audio, frequency, startS, durationS, TONE_VOLUME);
	}
}

function fade(audio: AudioContext, volume: number, start: number, end: number): GainNode {
	const gain = audio.createGain();
	gain.gain.setValueAtTime(volume, start);
	gain.gain.exponentialRampToValueAtTime(FADE_FLOOR, end);
	gain.connect(audio.destination);
	return gain;
}

function playTone(
	audio: AudioContext,
	frequency: number,
	startS: number,
	durationS: number,
	volume: number,
): void {
	const start = audio.currentTime + startS;
	const end = start + durationS;
	const oscillator = audio.createOscillator();
	oscillator.type = "sine";
	oscillator.frequency.value = frequency;
	oscillator.connect(fade(audio, volume, start, end));
	oscillator.start(start);
	oscillator.stop(end);
}

function playKnock(audio: AudioContext, { startS, pitch, volume }: Knock): void {
	const start = audio.currentTime + startS;
	const click = audio.createBufferSource();
	click.buffer = noise ??= whiteNoise(audio);
	const filter = audio.createBiquadFilter();
	filter.type = "bandpass";
	filter.frequency.value = CLICK_HZ * pitch;
	click.connect(filter).connect(fade(audio, CLICK_VOLUME * volume, start, start + CLICK_S));
	click.start(start);
	playTone(audio, THUMP_HZ * pitch, startS, THUMP_S, THUMP_VOLUME * volume);
}

function whiteNoise(audio: AudioContext): AudioBuffer {
	const buffer = audio.createBuffer(1, Math.ceil(audio.sampleRate * CLICK_S), audio.sampleRate);
	const samples = buffer.getChannelData(0);
	for (let index = 0; index < samples.length; index += 1) {
		samples[index] = Math.random() * 2 - 1;
	}
	return buffer;
}
