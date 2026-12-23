import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router";

import { QueryState } from "../../shared/ui/QueryState";
import {
	type Color,
	type JobOut,
	type OpeningSelection,
	type PlayerOut,
	type SelectOpening,
	type TimeClass,
	useDeletePlayer,
	usePlayers,
	useReport,
} from "./api";
import { TIME_CLASS_NAMES } from "./format";
import { ImportPanel } from "./ImportPanel";
import { OpeningDetailView } from "./OpeningDetailView";
import { ReportView } from "./ReportView";

const TIME_CLASSES = Object.keys(TIME_CLASS_NAMES) as TimeClass[];

function asTimeClass(value: string | null): TimeClass | undefined {
	return TIME_CLASSES.find((item) => item === value);
}

function asColor(value: string | null): Color | undefined {
	return value === "white" || value === "black" ? value : undefined;
}

function DeletePlayer({ username, onDeleted }: { username: string; onDeleted: () => void }) {
	const remove = useDeletePlayer();
	const [confirming, setConfirming] = useState(false);
	const confirmRef = useRef<HTMLButtonElement>(null);
	useEffect(() => {
		if (confirming) {
			confirmRef.current?.focus();
		}
	}, [confirming]);

	if (!confirming) {
		return (
			<button
				type="button"
				className="button button--danger button--small"
				onClick={() => {
					setConfirming(true);
				}}
			>
				Delete imported data…
			</button>
		);
	}
	return (
		<div className="confirm" role="group" aria-labelledby="confirm-delete-title">
			<p id="confirm-delete-title">
				<strong>Delete everything imported for {username}?</strong> Games and engine results
				are removed from this computer. Your training progress is not affected.
			</p>
			<div className="button-row">
				<button
					ref={confirmRef}
					type="button"
					className="button button--danger"
					disabled={remove.isPending}
					onClick={() => {
						remove.mutate(username, {
							onSuccess: onDeleted,
							onSettled: () => {
								setConfirming(false);
							},
						});
					}}
				>
					Yes, delete
				</button>
				<button
					type="button"
					className="button"
					onClick={() => {
						setConfirming(false);
					}}
				>
					Cancel
				</button>
			</div>
			{remove.isError && (
				<p role="alert" className="save-status--error">
					{remove.error.message}
				</p>
			)}
		</div>
	);
}

function PlayerPicker({
	players,
	selected,
	onChange,
}: {
	players: readonly PlayerOut[];
	selected: string;
	onChange: (username: string) => void;
}) {
	if (players.length < 2) {
		return null;
	}
	return (
		<label className="field">
			<span>Player</span>
			<select
				value={selected}
				onChange={(event) => {
					onChange(event.target.value);
				}}
			>
				{players.map((player) => (
					<option key={player.username} value={player.username}>
						{player.username}
					</option>
				))}
			</select>
		</label>
	);
}

function Report({
	username,
	timeClass,
	selection,
	update,
}: {
	username: string;
	timeClass: TimeClass | undefined;
	selection: OpeningSelection | undefined;
	update: (changes: Record<string, string | undefined>) => void;
}) {
	const report = useReport(username, timeClass);
	const opener = useRef<HTMLElement | null>(null);
	const select: SelectOpening = (next, from) => {
		opener.current = from;
		update({ color: next.color, family: next.family, variation: next.variation });
	};
	const open = selection !== undefined;
	// Back on the report (by its button or the browser's Back), focus returns to what opened
	// the detail; the report was only hidden, so that element is still there.
	useEffect(() => {
		if (!open && opener.current) {
			opener.current.focus();
			opener.current = null;
		}
	}, [open]);
	return (
		<QueryState query={report} what="report">
			{(data) => (
				<>
					{/* Hidden, not removed: the table keeps its page, sort and opened families. */}
					<div hidden={open}>
						<ReportView
							report={data}
							onTimeClass={(value) => {
								update({
									tc: value,
									color: undefined,
									family: undefined,
									variation: undefined,
								});
							}}
							onSelect={select}
						/>
					</div>
					{selection && (
						<OpeningDetailView
							key={`${selection.color}|${selection.family}|${selection.variation ?? "*"}|${timeClass ?? ""}`}
							username={username}
							minGames={data.min_games_for_label}
							selection={selection}
							timeClass={timeClass}
							onClose={() => {
								update({
									color: undefined,
									family: undefined,
									variation: undefined,
								});
							}}
						/>
					)}
				</>
			)}
		</QueryState>
	);
}

export function MyGamesPage() {
	const players = usePlayers();
	const [params, setParams] = useSearchParams();
	const update = useCallback(
		(changes: Record<string, string | undefined>) => {
			setParams((current) => {
				const next = new URLSearchParams(current);
				for (const [name, value] of Object.entries(changes)) {
					if (value === undefined) {
						next.delete(name);
					} else {
						next.set(name, value);
					}
				}
				return next;
			});
		},
		[setParams],
	);
	const onFinished = useCallback(
		(job: JobOut) => {
			if (job.kind === "import" && job.import_result) {
				update({
					player: job.username,
					tc: undefined,
					color: undefined,
					family: undefined,
				});
			}
		},
		[update],
	);

	const list = players.data ?? [];
	const requested = params.get("player");
	const username =
		list.find((player) => player.username === requested)?.username ?? list[0]?.username;
	const timeClass = asTimeClass(params.get("tc"));
	const color = asColor(params.get("color"));
	const family = params.get("family");
	const variation = params.get("variation");
	const selection =
		color && family ? { color, family, variation: variation ?? undefined } : undefined;

	return (
		<section className="page page--wide" aria-labelledby="page-title">
			<h1 id="page-title">My Games</h1>
			<p>
				Import your own games to see which openings you reach, how you score in them, where
				you leave our courses and what to train next.
			</p>
			<p className="muted">
				This app is not affiliated with Chess.com. It reads your public games through
				Chess.com&apos;s Published Data API only when you press Import, and keeps them on
				this computer.
			</p>
			<ImportPanel
				key={username ?? ""}
				initialUsername={username ?? ""}
				onFinished={onFinished}
			/>
			<QueryState query={players} what="players">
				{(data) =>
					username === undefined ? (
						<p className="muted">No games imported yet.</p>
					) : (
						<>
							<div className="player-bar">
								<h2 className="player-bar__name">{username}</h2>
								<PlayerPicker
									players={data}
									selected={username}
									onChange={(value) => {
										update({
											player: value,
											tc: undefined,
											color: undefined,
											family: undefined,
											variation: undefined,
										});
									}}
								/>
								<DeletePlayer
									username={username}
									onDeleted={() => {
										update({
											player: undefined,
											tc: undefined,
											color: undefined,
											family: undefined,
											variation: undefined,
										});
									}}
								/>
							</div>
							<Report
								username={username}
								timeClass={timeClass}
								selection={selection}
								update={update}
							/>
						</>
					)
				}
			</QueryState>
		</section>
	);
}
