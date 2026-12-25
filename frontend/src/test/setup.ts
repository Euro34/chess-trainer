import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// jsdom does no layout, so it has no scrollIntoView; the app calls it when a view replaces another.
Element.prototype.scrollIntoView = function scrollIntoView() {
	// Nothing to scroll without layout.
};
window.scrollBy = function scrollBy() {
	// Nothing to scroll without layout.
};

afterEach(() => {
	cleanup();
	localStorage.clear();
	vi.restoreAllMocks();
	delete document.documentElement.dataset.theme;
});
