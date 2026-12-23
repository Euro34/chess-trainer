import { formatRelative } from "../../shared/ui/time";
import { type ItemProgress, STATUS_LABELS } from "./api";

const STATUS_ICONS = { new: "○", learning: "◐", due: "!", learned: "✓" } as const;

/** A line's status in words and a symbol, never by colour alone. */
export function StatusChip({ progress }: { progress: ItemProgress | undefined }) {
	const status = progress?.status ?? "new";
	const due = progress?.due ? new Date(progress.due) : null;
	const title =
		due && status !== "new"
			? `${STATUS_LABELS[status]}. Next review ${formatRelative(due)}.`
			: STATUS_LABELS[status];
	return (
		<span className={`chip chip--status chip--${status}`} title={title}>
			<span aria-hidden="true">{STATUS_ICONS[status]}</span>
			{STATUS_LABELS[status]}
		</span>
	);
}
