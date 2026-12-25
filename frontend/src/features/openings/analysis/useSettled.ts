import { useEffect, useState } from "react";

/** Quick steps through moves should not queue an engine search for every position passed. */
const SETTLE_MS = 250;

/** Whether `value` has been the same for a moment. */
export function useSettled(value: string): boolean {
	const [settled, setSettled] = useState(value);
	useEffect(() => {
		const timer = setTimeout(() => {
			setSettled(value);
		}, SETTLE_MS);
		return () => {
			clearTimeout(timer);
		};
	}, [value]);
	return settled === value;
}
