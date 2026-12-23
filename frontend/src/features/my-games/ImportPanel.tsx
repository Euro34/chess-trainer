import { type SyntheticEvent, useEffect, useRef, useState } from "react";

import { ApiError } from "../../shared/api/client";
import {
	type ImportCount,
	type JobOut,
	type TimeClassFilter,
	useCancelJob,
	useCurrentJob,
	useRefreshAfterJob,
	useStartImport,
} from "./api";
import { describeSkipped, IMPORT_COUNTS, TIME_CLASS_FILTERS } from "./format";

interface ImportPanelProps {
	initialUsername: string;
	/** Called once a job finishes, with that job. */
	onFinished: (job: JobOut) => void;
}

function ImportResult({ job }: { job: JobOut }) {
	const result = job.import_result;
	if (!result) {
		return null;
	}
	const fewer = result.found < result.requested;
	return (
		<div className="import-result">
			<p>
				Found <strong>{result.found}</strong> of {result.requested} requested games for{" "}
				<strong>{job.username}</strong> ({result.new} new).
				{fewer && " Chess.com has no more games that match these filters."}
			</p>
			{result.skipped.length > 0 && (
				<p className="muted">Left out: {describeSkipped(result.skipped)}.</p>
			)}
			{result.filtered_out > 0 && (
				<p className="muted">
					{result.filtered_out} games did not match the time class or rated filter.
				</p>
			)}
			{result.rated_unknown > 0 && (
				<p className="muted">
					Chess.com did not say whether {result.rated_unknown} games were rated; they are
					included.
				</p>
			)}
		</div>
	);
}

/** Progress of the running job (import or engine check), with a way to stop it. */
export function JobStatus({ job }: { job: JobOut }) {
	const cancel = useCancelJob();
	const running = job.status === "running";
	const what = job.kind === "import" ? "Import" : "Engine check";
	return (
		<div className="job-status" role="status" aria-live="polite">
			{running ? (
				<>
					<p>
						<strong>{what}:</strong> {job.message}
					</p>
					<progress
						max={Math.max(job.total, 1)}
						value={job.done}
						aria-label={`${what} progress`}
					/>
					<button
						type="button"
						className="button button--small"
						disabled={cancel.isPending || job.message === "Stopping"}
						onClick={() => {
							cancel.mutate(job.id);
						}}
					>
						Stop
					</button>
				</>
			) : job.status === "failed" ? (
				<div className="notice notice--error">
					<p className="notice__label">{what} failed</p>
					<p>{job.error?.message ?? "Something went wrong."}</p>
				</div>
			) : (
				<>
					<p>
						<strong>
							{what} {job.status === "cancelled" ? "stopped" : "finished"}.
						</strong>
						{job.analysis_result &&
							` Checked ${String(job.analysis_result.analysed)} of ${String(job.analysis_result.games)} games.`}
					</p>
					<ImportResult job={job} />
				</>
			)}
		</div>
	);
}

/** Calls `onFinished` when the polled job stops running. */
function useJobFinished(job: JobOut | null | undefined, onFinished: (job: JobOut) => void) {
	const refresh = useRefreshAfterJob();
	const wasRunning = useRef<number | null>(null);
	useEffect(() => {
		if (!job) {
			return;
		}
		if (job.status === "running") {
			wasRunning.current = job.id;
		} else if (wasRunning.current === job.id) {
			wasRunning.current = null;
			void refresh();
			onFinished(job);
		}
	}, [job, onFinished, refresh]);
}

export function ImportPanel({ initialUsername, onFinished }: ImportPanelProps) {
	const current = useCurrentJob();
	const start = useStartImport();
	const [username, setUsername] = useState(initialUsername);
	const [count, setCount] = useState<ImportCount>(100);
	const [timeClass, setTimeClass] = useState<TimeClassFilter>("all");
	const [ratedOnly, setRatedOnly] = useState(true);
	const job = current.data?.job;
	const running = job?.status === "running";
	useJobFinished(job, onFinished);

	const submit = (event: SyntheticEvent) => {
		event.preventDefault();
		start.mutate({
			username: username.trim(),
			count,
			time_class: timeClass,
			rated_only: ratedOnly,
		});
	};

	return (
		<div className="panel">
			<h2>Import games</h2>
			<form className="import-form" onSubmit={submit}>
				<label className="field">
					<span>Chess.com username</span>
					<input
						type="text"
						value={username}
						required
						maxLength={50}
						pattern="[A-Za-z0-9_\-]+"
						title="Letters, digits, '_' or '-'"
						autoComplete="off"
						spellCheck={false}
						onChange={(event) => {
							setUsername(event.target.value);
						}}
					/>
				</label>
				<label className="field">
					<span>Games</span>
					<select
						value={count}
						onChange={(event) => {
							setCount(Number(event.target.value) as ImportCount);
						}}
					>
						{IMPORT_COUNTS.map((value) => (
							<option key={value} value={value}>
								Last {value}
							</option>
						))}
					</select>
				</label>
				<label className="field">
					<span>Time class</span>
					<select
						value={timeClass}
						onChange={(event) => {
							setTimeClass(event.target.value as TimeClassFilter);
						}}
					>
						{TIME_CLASS_FILTERS.map((option) => (
							<option key={option.value} value={option.value}>
								{option.label}
							</option>
						))}
					</select>
				</label>
				<label className="toggle">
					<input
						type="checkbox"
						checked={ratedOnly}
						onChange={(event) => {
							setRatedOnly(event.target.checked);
						}}
					/>
					Rated games only
				</label>
				<button
					type="submit"
					className="button button--primary"
					disabled={running || start.isPending}
				>
					Import
				</button>
			</form>
			<p className="muted">
				Import downloads your public games from Chess.com once; afterwards everything works
				offline. Only games of standard chess from the normal starting position are used.
			</p>
			{start.isError && (
				<p role="alert" className="save-status--error">
					{start.error instanceof ApiError
						? start.error.message
						: "Import could not start."}
				</p>
			)}
			{job && <JobStatus job={job} />}
		</div>
	);
}
