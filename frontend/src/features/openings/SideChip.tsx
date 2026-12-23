import type { BoardSide } from "../../shared/board/ChessBoard";
import { SIDE_NAMES } from "./sideLabel";

/** The side the course trains, as a chip with a king of that colour and its name. */
export function SideChip({ side }: { side: BoardSide }) {
	return (
		<span className={`chip chip--side chip--${side}`}>
			<span className="chip__king" aria-hidden="true">
				♚
			</span>
			<span className="visually-hidden">You play </span>
			{SIDE_NAMES[side]}
		</span>
	);
}
