import type { BoardSide } from "../../shared/board/ChessBoard";
import { SIDE_NAMES } from "./sideLabel";

/** The side the user plays, as a light or dark chip with its name. */
export function SideChip({ side }: { side: BoardSide }) {
	return (
		<span className={`chip chip--side chip--${side}`}>
			<span className="visually-hidden">You play </span>
			{SIDE_NAMES[side]}
		</span>
	);
}
