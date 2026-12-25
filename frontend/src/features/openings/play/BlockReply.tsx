import { positionKey } from "../../../shared/board/chess";
import { type MoveOut, useAddBlock, useBlocks, useRemoveBlock } from "../api";
import type { Game } from "./playSetup";

interface BlockReplyProps {
	side: Game["side"];
	/** The moves before the reply. */
	before: readonly MoveOut[];
	reply: MoveOut;
}

/** Beside a move of the bot: stop it from playing this again, from the next game on. */
export function BlockReply({ side, before, reply }: BlockReplyProps) {
	const blocks = useBlocks();
	const add = useAddBlock();
	const remove = useRemoveBlock();
	const moves = before.map((move) => move.uci);
	const key = positionKey(moves);
	const block = blocks.data?.find(
		(item) => item.side === side && item.position_key === key && item.move?.uci === reply.uci,
	);
	if (block) {
		return (
			<p className="block-reply" role="status">
				<span>
					The opponent will not play <strong>{reply.san}</strong> here again, from the
					next game on.
				</span>
				<button
					type="button"
					className="button button--small"
					disabled={remove.isPending}
					onClick={() => {
						remove.mutate(block.id);
					}}
				>
					Undo
				</button>
			</p>
		);
	}
	return (
		<p className="block-reply">
			<button
				type="button"
				className="button button--small button--quiet"
				disabled={add.isPending}
				onClick={() => {
					add.mutate({ side, moves, move: reply.uci });
				}}
			>
				Don&apos;t play {reply.san} again
			</button>
			{add.isError && <span role="alert">This could not be saved. Please try again.</span>}
		</p>
	);
}
