import { useCallback, useEffect, useState } from "react";

/** Whether the user is typing somewhere, so that keys belong to the text. */
function isTyping(target: EventTarget | null): boolean {
	return (
		target instanceof HTMLElement &&
		(target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))
	);
}

/**
 * Which position of a game or line is shown: the ply (0 = start), at first the last one. The
 * arrow keys, Home and End step through it while `active`.
 */
export function useStepper(total: number, active = true) {
	const [chosen, setChosen] = useState<number | null>(null);

	useEffect(() => {
		if (!active) {
			return;
		}
		const keys: Record<string, (current: number) => number> = {
			ArrowLeft: (current) => current - 1,
			ArrowRight: (current) => current + 1,
			Home: () => 0,
			End: () => total,
		};
		const onKeyDown = (event: KeyboardEvent) => {
			const step = keys[event.key];
			if (!step || isTyping(event.target) || event.altKey || event.ctrlKey || event.metaKey) {
				return;
			}
			event.preventDefault();
			setChosen((current) => Math.max(0, Math.min(total, step(current ?? total))));
		};
		window.addEventListener("keydown", onKeyDown);
		return () => {
			window.removeEventListener("keydown", onKeyDown);
		};
	}, [total, active]);

	const goTo = useCallback(
		(next: number) => {
			setChosen(Math.max(0, Math.min(total, next)));
		},
		[total],
	);
	return { ply: active && chosen !== null ? chosen : total, goTo };
}
