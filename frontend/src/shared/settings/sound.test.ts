import { describe, expect, it } from "vitest";

import { moveSound } from "./sound";

describe("moveSound", () => {
	it.each([
		["Nf3", "move"],
		["exd5", "capture"],
		["O-O", "castle"],
		["O-O-O", "castle"],
		["e8=Q", "promotion"],
		["Bxf7+", "check"],
		["O-O+", "check"],
		["Qxf7#", "check"],
	])("%s sounds like a %s", (san, kind) => {
		expect(moveSound(san)).toBe(kind);
	});
});
