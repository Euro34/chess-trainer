import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ThemeSelect } from "../ui/ThemeSelect";
import { THEME_STORAGE_KEY, ThemeProvider } from "./ThemeProvider";

function renderThemeSelect() {
	return render(
		<ThemeProvider>
			<ThemeSelect />
		</ThemeProvider>,
	);
}

describe("ThemeProvider", () => {
	it("follows the system (light in jsdom) by default", () => {
		renderThemeSelect();
		expect(screen.getByLabelText("Theme")).toHaveValue("system");
		expect(document.documentElement.dataset.theme).toBe("light");
	});

	it("applies and remembers an explicit choice", async () => {
		const user = userEvent.setup();
		renderThemeSelect();

		await user.selectOptions(screen.getByLabelText("Theme"), "dark");

		expect(document.documentElement.dataset.theme).toBe("dark");
		expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");
	});

	it("restores a stored choice and ignores an invalid one", () => {
		localStorage.setItem(THEME_STORAGE_KEY, "dark");
		const { unmount } = renderThemeSelect();
		expect(screen.getByLabelText("Theme")).toHaveValue("dark");
		unmount();

		localStorage.setItem(THEME_STORAGE_KEY, "purple");
		renderThemeSelect();
		expect(screen.getByLabelText("Theme")).toHaveValue("system");
	});
});
