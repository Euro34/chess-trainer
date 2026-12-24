import { type SyntheticEvent, useEffect, useRef, useState } from "react";

import type { EvaluationBand, KeyFactor, PlayQuiz } from "../api";
import { BAND_LABELS, FACTOR_LABELS } from "./playText";

export interface PlayAnswers {
	evaluation: EvaluationBand;
	factor: KeyFactor | null;
	plan: number | null;
}

const BANDS = Object.keys(BAND_LABELS) as EvaluationBand[];

interface QuestionProps<T extends string | number> {
	name: string;
	title: string;
	options: readonly { value: T; label: string }[];
	selected: T | null;
	onSelect: (value: T) => void;
}

function Question<T extends string | number>({
	name,
	title,
	options,
	selected,
	onSelect,
}: QuestionProps<T>) {
	return (
		<fieldset className="question">
			<legend className="question__title">{title}</legend>
			{options.map(({ value, label }) => (
				<label key={value} className="question__option">
					<input
						type="radio"
						name={name}
						checked={selected === value}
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
	checking: boolean;
	onSubmit: (answers: PlayAnswers) => void;
}

/** After the game: how does the position stand, why, and how should it be played? */
export function PlayQuestions({ quiz, checking, onSubmit }: PlayQuestionsProps) {
	const [evaluation, setEvaluation] = useState<EvaluationBand | null>(null);
	const [factor, setFactor] = useState<KeyFactor | null>(null);
	const [plan, setPlan] = useState<number | null>(null);
	const heading = useRef<HTMLHeadingElement>(null);
	const complete = evaluation !== null && (!quiz || (factor !== null && plan !== null));

	// The board is locked now, so keyboard users continue at the questions.
	useEffect(() => {
		heading.current?.focus();
	}, []);

	const submit = (event: SyntheticEvent) => {
		event.preventDefault();
		if (complete) {
			onSubmit({ evaluation, factor, plan });
		}
	};

	return (
		<form className="panel play-questions" onSubmit={submit}>
			<h2 ref={heading} tabIndex={-1} className="play-questions__title">
				Evaluate the position
			</h2>
			<Question
				name="evaluation"
				title="How do you stand?"
				options={BANDS.map((value) => ({ value, label: BAND_LABELS[value] }))}
				selected={evaluation}
				onSelect={setEvaluation}
			/>
			{quiz && (
				<>
					<Question
						name="factor"
						title="What matters most here?"
						options={quiz.factors.map((value) => ({
							value,
							label: FACTOR_LABELS[value],
						}))}
						selected={factor}
						onSelect={setFactor}
					/>
					<Question
						name="plan"
						title="How should you play on?"
						options={quiz.plans.map((label, value) => ({ value, label }))}
						selected={plan}
						onSelect={setPlan}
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
