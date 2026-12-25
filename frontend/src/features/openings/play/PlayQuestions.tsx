import { type SyntheticEvent, useEffect, useRef } from "react";

import type { Advantage, EvaluationBand, PlayQuiz } from "../api";
import type { AnswerDraft, PlayAnswers } from "./answers";
import { ADVANTAGE_LABELS, BAND_LABELS } from "./playText";

const BANDS = Object.keys(BAND_LABELS) as EvaluationBand[];

interface QuestionProps<T extends string | number> {
	name: string;
	title: string;
	hint?: string;
	options: readonly { value: T; label: string }[];
	selected: readonly T[];
	/** Several answers can be chosen; `onSelect` then switches one on or off. */
	multiple?: boolean;
	onSelect: (value: T) => void;
}

function Question<T extends string | number>({
	name,
	title,
	hint,
	options,
	selected,
	multiple = false,
	onSelect,
}: QuestionProps<T>) {
	return (
		<fieldset className="question">
			<legend className="question__title">
				{title}
				{hint && <span className="question__hint"> {hint}</span>}
			</legend>
			{options.map(({ value, label }) => (
				<label key={value} className="question__option">
					<input
						type={multiple ? "checkbox" : "radio"}
						name={name}
						checked={selected.includes(value)}
						onChange={() => {
							onSelect(value);
						}}
					/>
					{label}
				</label>
			))}
		</fieldset>
	);
}

interface PlayQuestionsProps {
	/** The questions written for the line; without them only the evaluation is asked. */
	quiz: PlayQuiz | null;
	draft: AnswerDraft;
	onChange: (draft: AnswerDraft) => void;
	checking: boolean;
	onSubmit: (answers: PlayAnswers) => void;
}

/** After the game: how does the position stand, why, and how should it be played? */
export function PlayQuestions({ quiz, draft, onChange, checking, onSubmit }: PlayQuestionsProps) {
	const { evaluation, advantages, plan } = draft;
	const heading = useRef<HTMLHeadingElement>(null);
	const complete = evaluation !== null && (!quiz || (advantages.length > 0 && plan !== null));

	// The board is locked now, so keyboard users continue at the questions.
	useEffect(() => {
		heading.current?.focus();
	}, []);

	const submit = (event: SyntheticEvent) => {
		event.preventDefault();
		if (complete) {
			onSubmit({ evaluation, advantages: quiz ? [...advantages] : null, plan });
		}
	};
	const toggle = (value: Advantage) => {
		onChange({
			...draft,
			advantages: advantages.includes(value)
				? advantages.filter((item) => item !== value)
				: [...advantages, value],
		});
	};

	return (
		<form className="play-questions" onSubmit={submit}>
			<h2 ref={heading} tabIndex={-1} className="play-questions__title">
				Evaluate the position
			</h2>
			<Question
				name="evaluation"
				title="How do you stand?"
				options={BANDS.map((value) => ({ value, label: BAND_LABELS[value] }))}
				selected={evaluation === null ? [] : [evaluation]}
				onSelect={(value) => {
					onChange({ ...draft, evaluation: value });
				}}
			/>
			{quiz && (
				<>
					<Question
						name="advantages"
						title="What are your advantages?"
						hint="Choose all that apply."
						options={quiz.advantages.map((value) => ({
							value,
							label: ADVANTAGE_LABELS[value],
						}))}
						selected={advantages}
						multiple
						onSelect={toggle}
					/>
					<Question
						name="plan"
						title="How should you play on?"
						options={quiz.plans.map((label, value) => ({ value, label }))}
						selected={plan === null ? [] : [plan]}
						onSelect={(value) => {
							onChange({ ...draft, plan: value });
						}}
					/>
				</>
			)}
			<button
				type="submit"
				className="button button--primary"
				disabled={!complete || checking}
			>
				{checking ? "Checking…" : "Check my answers"}
			</button>
		</form>
	);
}
