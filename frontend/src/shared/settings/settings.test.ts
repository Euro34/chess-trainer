import { describe, expect, it } from "vitest";

import { animationMs } from "./settings";

describe("animationMs", () => {
	it("follows the chosen speed", () => {
		expect(animationMs("off", false)).toBe(0);
		expect(animationMs("fast", false)).toBeLessThan(animationMs("normal", false));
		expect(animationMs("slow", false)).toBeGreaterThan(animationMs("normal", false));
	});

	it("is off when the system asks for reduced motion", () => {
		expect(animationMs("slow", true)).toBe(0);
	});
});
