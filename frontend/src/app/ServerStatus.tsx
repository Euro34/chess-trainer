import { useHealth } from "../shared/api/health";

/** A short line in the footer so it is obvious when the backend or engine is missing. */
export function ServerStatus() {
	const { data, isPending, isError } = useHealth();

	let symbol: string;
	let text: string;
	let tone: "ok" | "warn" | "bad";
	if (isPending) {
		[symbol, text, tone] = ["…", "Checking server…", "warn"];
	} else if (isError) {
		[symbol, text, tone] = ["✕", "Server unreachable", "bad"];
	} else if (data.status === "error") {
		[symbol, text, tone] = ["✕", "Server has a problem", "bad"];
	} else if (data.status === "degraded") {
		[symbol, text, tone] = ["!", "Server running, chess engine unavailable", "warn"];
	} else {
		[symbol, text, tone] = ["✓", `Server running · ${data.engine.name ?? "engine"}`, "ok"];
	}

	return (
		<p className={`server-status server-status--${tone}`} role="status">
			<span aria-hidden="true" className="server-status__symbol">
				{symbol}
			</span>
			{text}
		</p>
	);
}
