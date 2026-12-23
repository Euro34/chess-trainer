import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ThemeSwitch } from "../ui/ThemeSwitch";
import { THEME_STORAGE_KEY, ThemeProvider } from "./ThemeProvider";

function renderThemeSwitch() {
	return render(
		<ThemeProvider>
			<ThemeSwitch />
		</ThemeProvider>,
	);
}

describe("ThemeProvider and ThemeSwitch", () => {
	it("offers the three choices as a labelled group", () => {
		renderThemeSwitch();
		const group = screen.getByRole("group", { name: "Theme" });
		expect(group).toBeInTheDocument();
		expect(screen.getAllByRole("radio").map((radio) => radio.getAttribute("value"))).toEqual([
			"light",
			"dark",
			"system",
		]);
	});

	it("follows the system (light in jsdom) by default", () => {
		renderThemeSwitch();
		expect(screen.getByRole("radio", { name: "System" })).toBeChecked();
		expect(document.documentElement.dataset.theme).toBe("light");
	});

	it("applies and remembers an explicit choice", async () => {
		const user = userEvent.setup();
		renderThemeSwitch();

		await user.click(screen.getByRole("radio", { name: "Dark" }));

		expect(screen.getByRole("radio", { name: "Dark" })).toBeChecked();
		expect(document.documentElement.dataset.theme).toBe("dark");
		expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("dark");
	});

	it("can be operated with the arrow keys", async () => {
		const user = userEvent.setup();
		renderThemeSwitch();

		await user.click(screen.getByRole("radio", { name: "Light" }));
		await user.keyboard("{ArrowRight}");

		expect(screen.getByRole("radio", { name: "Dark" })).toBeChecked();
		expect(document.documentElement.dataset.theme).toBe("dark");
	});

	it("restores a stored choice and ignores an invalid one", () => {
		localStorage.setItem(THEME_STORAGE_KEY, "dark");
		const { unmount } = renderThemeSwitch();
		expect(screen.getByRole("radio", { name: "Dark" })).toBeChecked();
		unmount();

		localStorage.setItem(THEME_STORAGE_KEY, "purple");
		renderThemeSwitch();
		expect(screen.getByRole("radio", { name: "System" })).toBeChecked();
	});
});
