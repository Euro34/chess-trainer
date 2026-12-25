import { DEFAULT_POSITION } from "chess.js";
import { useDeferredValue, useId, useState } from "react";

import type { BoardSide } from "../../../shared/board/ChessBoard";
import { numberMoves } from "../../../shared/board/notation";
import { QueryState } from "../../../shared/ui/QueryState";
import {
	type BlockOut,
	type BlockRequest,
	type MoveOut,
	useAddBlock,
	useBlocks,
	useOpeningNames,
	useRemoveBlock,
} from "../api";
import { SIDE_NAMES } from "../sideLabel";
import { BlockReply } from "./BlockReply";

const SIDES: readonly BoardSide[] = ["white", "black"];

/** "Sicilian Defense", or "Nc6 after 1. e4 e5 2. Nf3". */
function BlockName({ block }: { block: BlockOut }) {
	if (block.opening !== null) {
		return (
			<span>
				<strong>{block.opening}</strong> <span className="muted">and its variations</span>
			</span>
		);
	}
	const before = numberMoves(
		block.moves.map((move) => move.san),
		DEFAULT_POSITION,
	);
	return (
		<span>
			<strong>{block.move?.san}</strong>{" "}
			<span className="muted">{before ? `after ${before}` : "as the first move"}</span>
		</span>
	);
}

function BlockGroup({ side, blocks }: { side: BoardSide; blocks: BlockOut[] }) {
	const remove = useRemoveBlock();
	const headingId = useId();
	if (blocks.length === 0) {
		return null;
	}
	return (
		<section aria-labelledby={headingId}>
			<h4 id={headingId} className="blocked__heading">
				When you play {SIDE_NAMES[side]}
			</h4>
			<ul className="blocked__list">
				{blocks.map((block) => (
					<li key={block.id} className="blocked__item">
						<BlockName block={block} />
						<button
							type="button"
							className="button button--small"
							disabled={remove.isPending}
							aria-label={`Allow ${block.opening ?? block.move?.san ?? ""} again`}
							onClick={() => {
								remove.mutate(block.id);
							}}
						>
							Allow again
						</button>
					</li>
				))}
			</ul>
			{remove.isError && <p role="alert">This could not be saved. Please try again.</p>}
		</section>
	);
}

function BlockOpening({ side }: { side: BoardSide }) {
	const [text, setText] = useState("");
	const search = useDeferredValue(text);
	const names = useOpeningNames(search);
	const add = useAddBlock();
	const inputId = useId();
	const block = (request: BlockRequest) => {
		add.mutate(request, {
			onSuccess: () => {
				setText("");
			},
		});
	};
	return (
		<div className="blocked__search">
			<label htmlFor={inputId}>Block an opening when you play {SIDE_NAMES[side]}</label>
			<input
				id={inputId}
				type="search"
				value={text}
				placeholder="Name of the opening"
				onChange={(event) => {
					setText(event.target.value);
				}}
			/>
			{names.data && text !== "" && (
				<ul className="blocked__list" aria-label="Openings found">
					{names.data.map((name) => (
						<li key={name} className="blocked__item">
							<span>{name}</span>
							<button
								type="button"
								className="button button--small"
								disabled={add.isPending}
								aria-label={`Block ${name}`}
								onClick={() => {
									block({ side, moves: [], opening: name });
								}}
							>
								Block
							</button>
						</li>
					))}
					{names.data.length === 0 && <li className="muted">No opening found.</li>}
				</ul>
			)}
			{(add.isError || names.isError) && (
				<p role="alert">That did not work. Please try again.</p>
			)}
		</div>
	);
}

/** Every move the bot has made in the running game, to block it or allow it again. */
function RepliesInGame({ side, moves }: { side: BoardSide; moves: readonly MoveOut[] }) {
	const headingId = useId();
	const botPly = side === "white" ? 1 : 0;
	const replies = moves
		.map((reply, index) => ({ reply, index }))
		.filter(({ index }) => index % 2 === botPly);
	if (replies.length === 0) {
		return null;
	}
	return (
		<section aria-labelledby={headingId}>
			<h4 id={headingId} className="blocked__heading">
				In this game
			</h4>
			{replies.map(({ reply, index }) => (
				<BlockReply key={index} side={side} before={moves.slice(0, index)} reply={reply} />
			))}
		</section>
	);
}

interface BlockedRepliesProps {
	side: BoardSide;
	/** The moves of the running game, if there is one. */
	moves?: readonly MoveOut[];
}

/** What the bot must not play, folded away until it is wanted. A change counts at once. */
export function BlockedReplies({ side, moves = [] }: BlockedRepliesProps) {
	const blocks = useBlocks();
	const count = blocks.data?.length ?? 0;
	return (
		<details className="blocked">
			<summary>Blocked replies{count > 0 && ` (${String(count)})`}</summary>
			<div className="blocked__body">
				<p className="muted">
					The opponent does not play these. It uses its other replies, and at last the
					engine&apos;s move. An opening you choose yourself is still played.
				</p>
				<QueryState query={blocks} what="blocked replies">
					{(data) =>
						data.length === 0 ? (
							<p>
								Nothing is blocked. During a game, in its review or in the analysis,
								press &ldquo;Don&apos;t play &hellip; again&rdquo; beside a move of
								the opponent.
							</p>
						) : (
							SIDES.map((name) => (
								<BlockGroup
									key={name}
									side={name}
									blocks={data.filter((block) => block.side === name)}
								/>
							))
						)
					}
				</QueryState>
				<RepliesInGame side={side} moves={moves} />
				<BlockOpening side={side} />
			</div>
		</details>
	);
}
