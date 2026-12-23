interface LogoProps {
	size?: number;
}

/** The app mark: a pawn on a rounded square. Decorative; the brand name is always next to it. */
export function Logo({ size = 32 }: LogoProps) {
	return (
		<svg
			className="logo"
			width={size}
			height={size}
			viewBox="0 0 32 32"
			aria-hidden="true"
			focusable="false"
		>
			<rect width="32" height="32" rx="8" fill="var(--color-accent)" />
			<g fill="var(--color-on-accent)">
				<circle cx="16" cy="10" r="4" />
				<path d="M13 15h6l2 8H11z" />
				<rect x="9" y="23" width="14" height="3" rx="1.5" />
			</g>
		</svg>
	);
}
