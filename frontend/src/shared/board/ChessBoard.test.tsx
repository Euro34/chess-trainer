import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ChessBoard } from "./ChessBoard";
import { replayUci } from "./chess";

const PREMOVE_WAIT_MS = 200;
const RIGHT_BUTTON = { button: 2, buttons: 2 };
const AFTER_E4 = replayUci(["e2e4"]).fen();
const PROMOTION = "7k/P7/8/8/8/8/8/K7 w - - 0 1";

function square(name: string): HTMLElement {
	const element = document.querySelector<HTMLElement>(`[data-square="${name}"]`);
	if (!element) {
		throw new Error(`No square ${name}`);
	}
	return element;
}

function pieceOn(name: string): string | undefined {
	return square(name).querySelector<HTMLElement>("[data-piece]")?.dataset.piece;
}

/** Press, move and release the right button; macOS opens the context menu on the press. */
function rightDrag(from: string, to: string, menuOn: "press" | "release") {
	fireEvent.mouseDown(square(from), RIGHT_BUTTON);
	if (menuOn === "press") {
		fireEvent.contextMenu(square(from), RIGHT_BUTTON);
	}
	fireEvent.mouseOver(square(to), RIGHT_BUTTON);
	fireEvent.mouseUp(square(to), { button: 2 });
	if (menuOn === "release") {
		fireEvent.contextMenu(square(to), RIGHT_BUTTON);
	}
}

function board(fen: string, turn: "yours" | "theirs" | "stopped", onMove: (uci: string) => void) {
	return (
		<ChessBoard
			fen={fen}
			orientation="white"
			canMove={turn === "yours"}
			canPremove={turn === "theirs"}
			allowDrawing
			onMove={onMove}
			label="Board"
			animationMs={0}
		/>
	);
}

describe("ChessBoard", () => {
	it("moves by clicking a piece and its target", () => {
		const onMove = vi.fn();
		render(board(replayUci([]).fen(), "yours", onMove));
		fireEvent.click(square("g1"));
		fireEvent.click(square("g5"));
		expect(onMove).not.toHaveBeenCalled();
		fireEvent.click(square("g1"));
		fireEvent.click(square("f3"));
		expect(onMove).toHaveBeenCalledExactlyOnceWith("g1f3");
	});

	it("asks for the piece when a pawn promotes", async () => {
		const onMove = vi.fn();
		render(board(PROMOTION, "yours", onMove));
		fireEvent.click(square("a7"));
		fireEvent.click(square("a8"));
		await userEvent.setup().click(screen.getByRole("button", { name: "Knight" }));
		expect(onMove).toHaveBeenCalledExactlyOnceWith("a7a8n");
	});

	it("moves the other side's pieces in free analysis", async () => {
		const onMove = vi.fn();
		render(
			<ChessBoard
				fen="7k/8/8/8/8/8/p7/7K b - - 0 1"
				orientation="white"
				playing="black"
				canMove
				onMove={onMove}
				label="Board"
				animationMs={0}
			/>,
		);
		fireEvent.click(square("a2"));
		fireEvent.click(square("a1"));
		await userEvent.setup().click(screen.getByRole("button", { name: "Knight" }));
		expect(onMove).toHaveBeenCalledExactlyOnceWith("a2a1n");
	});

	it("marks squares with the right mouse button until the next click", () => {
		render(board(AFTER_E4, "stopped", vi.fn()));
		const plain = square("d5").innerHTML;
		fireEvent.contextMenu(square("d5"));
		expect(square("d5").innerHTML).not.toBe(plain);
		fireEvent.click(square("a3"));
		expect(square("d5").innerHTML).toBe(plain);
	});

	it.each(["press", "release"] as const)(
		"tells arrows from marked squares when the context menu opens on %s",
		(menuOn) => {
			render(board(AFTER_E4, "stopped", vi.fn()));
			const plain = { d5: square("d5").innerHTML, f6: square("f6").innerHTML };
			rightDrag("d5", "f6", menuOn);
			expect(square("d5").innerHTML).toBe(plain.d5);
			expect(square("f6").innerHTML).toBe(plain.f6);
			rightDrag("f6", "f6", menuOn);
			expect(square("f6").innerHTML).not.toBe(plain.f6);
			rightDrag("f6", "f6", menuOn);
			expect(square("f6").innerHTML).toBe(plain.f6);
		},
	);
});

describe("premoves", () => {
	beforeEach(() => {
		vi.useFakeTimers();
	});
	afterEach(() => {
		vi.useRealTimers();
	});

	function premoveKnight(onMove: (uci: string) => void) {
		const view = render(board(AFTER_E4, "theirs", onMove));
		fireEvent.click(square("g1"));
		fireEvent.click(square("f3"));
		expect(pieceOn("f3")).toBe("wN");
		return view;
	}
	const wait = () => {
		act(() => {
			vi.advanceTimersByTime(PREMOVE_WAIT_MS);
		});
	};

	it("plays the prepared move once it is the user's turn", () => {
		const onMove = vi.fn();
		const { rerender } = premoveKnight(onMove);
		wait();
		expect(onMove).not.toHaveBeenCalled();
		rerender(board(replayUci(["e2e4", "e7e5"]).fen(), "yours", onMove));
		wait();
		expect(onMove).toHaveBeenCalledExactlyOnceWith("g1f3");
	});

	it("drops a premove that is not legal after the opponent's move", () => {
		const onMove = vi.fn();
		const { rerender } = render(board(AFTER_E4, "theirs", onMove));
		fireEvent.click(square("e4"));
		fireEvent.click(square("d5"));
		rerender(board(replayUci(["e2e4", "e7e5"]).fen(), "yours", onMove));
		wait();
		expect(onMove).not.toHaveBeenCalled();
		expect(pieceOn("e4")).toBe("wP");
	});

	it.each([
		["Escape", () => fireEvent.keyDown(window, { key: "Escape" })],
		["a right click", () => fireEvent.contextMenu(square("a4"))],
		["a click elsewhere", () => fireEvent.click(square("a4"))],
	])("is cancelled by %s", (_, cancel) => {
		const onMove = vi.fn();
		const { rerender } = premoveKnight(onMove);
		cancel();
		expect(pieceOn("f3")).toBeUndefined();
		rerender(board(replayUci(["e2e4", "e7e5"]).fen(), "yours", onMove));
		wait();
		expect(onMove).not.toHaveBeenCalled();
	});

	it("is forgotten when the game stops to explain a mistake", () => {
		const onMove = vi.fn();
		const { rerender } = premoveKnight(onMove);
		rerender(board(AFTER_E4, "stopped", onMove));
		expect(pieceOn("g1")).toBe("wN");
	});
});
