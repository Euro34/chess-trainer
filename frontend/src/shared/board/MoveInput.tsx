import { type SubmitEvent, useId, useState } from "react";

import { parseTypedMove } from "./chess";

interface MoveInputProps {
	fen: string;
	disabled: boolean;
	onMove: (uci: string) => void;
}

/** Keyboard move entry: type a move in SAN ("Nf3") or UCI ("g1f3") and press Enter. */
export function MoveInput({ fen, disabled, onMove }: MoveInputProps) {
	const [text, setText] = useState("");
	const [error, setError] = useState<string | null>(null);
	const inputId = useId();
	const errorId = useId();

	function submit(event: SubmitEvent<HTMLFormElement>) {
		event.preventDefault();
		const uci = parseTypedMove(fen, text);
		if (!uci) {
			setError(`"${text.trim()}" is not a legal move here.`);
			return;
		}
		setError(null);
		setText("");
		onMove(uci);
	}

	return (
		<form className="move-input" onSubmit={submit}>
			<label htmlFor={inputId} className="visually-hidden">
				Type a move
			</label>
			<div className="move-input__row">
				<input
					id={inputId}
					value={text}
					onChange={(event) => {
						setText(event.target.value);
					}}
					placeholder="Type a move, e.g. Nf3"
					autoComplete="off"
					spellCheck={false}
					disabled={disabled}
					aria-invalid={error !== null}
					aria-describedby={error ? errorId : undefined}
				/>
				<button type="submit" className="button" disabled={disabled || !text.trim()}>
					Play
				</button>
			</div>
			{error && (
				<p id={errorId} className="move-input__error" role="alert">
					{error}
				</p>
			)}
		</form>
	);
}
