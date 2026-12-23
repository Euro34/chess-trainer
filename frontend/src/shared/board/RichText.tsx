import { Fragment, type ReactNode } from "react";

import { useBoardReference } from "./boardReference";
import { parseBold, parseNotation, resolveNotation, type RichToken } from "./notation";

type MoveToken = Extract<RichToken, { kind: "move" }>;

function NotationChip({ token }: { token: MoveToken }) {
	const board = useBoardReference();
	const reference = board ? resolveNotation(token, board.sequences, board.fen) : undefined;
	if (!board || !reference) {
		return <strong className="notation">{token.text}</strong>;
	}
	const show = () => {
		board.show(reference);
	};
	const hide = () => {
		board.show(null);
	};
	return (
		<strong
			className="notation notation--linked"
			// Focusable so keyboard users can show the move too; it is not a control.
			tabIndex={0}
			title={`${reference.label}: shown on the board`}
			aria-description={`${reference.label}. Shown on the board while focused.`}
			onMouseEnter={show}
			onMouseLeave={hide}
			onFocus={show}
			onBlur={hide}
		>
			{token.text}
		</strong>
	);
}

function withNotation(text: string): ReactNode[] {
	return parseNotation(text).map((token, index) =>
		token.kind === "text" ? (
			<Fragment key={index}>{token.text}</Fragment>
		) : (
			<NotationChip key={index} token={token} />
		),
	);
}

/**
 * Text with **bold** words and chess notation in bold. With a board on the page, hovering or
 * focusing a move shows it on the board.
 */
export function RichText({ text }: { text: string }) {
	return (
		<>
			{parseBold(text).map((part, index) =>
				part.bold ? (
					<strong key={index}>{withNotation(part.text)}</strong>
				) : (
					<Fragment key={index}>{withNotation(part.text)}</Fragment>
				),
			)}
		</>
	);
}
