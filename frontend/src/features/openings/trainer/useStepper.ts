import { useCallback, useEffect, useState } from "react";

/** Whether the user is typing somewhere, so that keys belong to the text. */
function isTyping(target: EventTarget | null): boolean {
	return (
		target instanceof HTMLElement &&
		(target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))
	);
}

/** While `active`, the arrow keys, Home and End go through the plies from 0 to `total`. */
export function useStepKeys(
	ply: number,
	total: number,
	goTo: (ply: number) => void,
	active = true,
) {
	useEffect(() => {
		if (!active) {
			return;
		}
		const targets: Record<string, number> = {
			ArrowLeft: ply - 1,
			ArrowRight: ply + 1,
			Home: 0,
			End: total,
		};
		const onKeyDown = (event: KeyboardEvent) => {
			const target = targets[event.key];
			if (
				target === undefined ||
				isTyping(event.target) ||
				event.altKey ||
				event.ctrlKey ||
				event.metaKey
			) {
				return;
			}
			event.preventDefault();
			goTo(Math.max(0, Math.min(total, target)));
		};
		window.addEventListener("keydown", onKeyDown);
		return () => {
			window.removeEventListener("keydown", onKeyDown);
		};
	}, [ply, total, goTo, active]);
}

/**
 * Which position of a game or line is shown: the ply (0 = start), at first the last one. The
 * arrow keys, Home and End step through it while `active`.
 */
export function useStepper(total: number, active = true) {
	const [chosen, setChosen] = useState<number | null>(null);
	const goTo = useCallback(
		(next: number) => {
			setChosen(Math.max(0, Math.min(total, next)));
		},
		[total],
	);
	const ply = active && chosen !== null ? chosen : total;
	useStepKeys(ply, total, goTo, active);
	return { ply, goTo };
}
