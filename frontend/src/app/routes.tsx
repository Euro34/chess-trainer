import type { RouteObject } from "react-router";

import { ComingSoonPage } from "../features/coming-soon/ComingSoonPage";
import { DashboardPage } from "../features/dashboard/DashboardPage";
import { MyGamesPage } from "../features/my-games/MyGamesPage";
import { AnalysisPage } from "../features/openings/analysis/AnalysisPage";
import { CourseListPage } from "../features/openings/CourseListPage";
import { CoursePage } from "../features/openings/CoursePage";
import { MixedPracticePage } from "../features/openings/MixedPracticePage";
import { RandomPlayPage } from "../features/openings/RandomPlayPage";
import { TrainerPage } from "../features/openings/TrainerPage";
import { ReviewPage } from "../features/review/ReviewPage";
import { SettingsPage } from "../features/settings/SettingsPage";
import { SourcesPage } from "../features/sources/SourcesPage";
import { Layout } from "./Layout";
import { NotFoundPage } from "./NotFoundPage";
import { RouteErrorPage } from "./RouteErrorPage";

/** Every page of the app. Shared by the browser router and the tests. */
export const routes: RouteObject[] = [
	{
		element: <Layout />,
		errorElement: <RouteErrorPage />,
		children: [
			{ index: true, element: <DashboardPage /> },
			{ path: "openings", element: <CourseListPage /> },
			{ path: "openings/play", element: <RandomPlayPage /> },
			{ path: "openings/analysis", element: <AnalysisPage /> },
			{ path: "openings/:courseId", element: <CoursePage /> },
			{ path: "openings/:courseId/train/:lineId?", element: <TrainerPage /> },
			{ path: "openings/:courseId/mixed", element: <MixedPracticePage /> },
			{ path: "review", element: <ReviewPage /> },
			{ path: "my-games", element: <MyGamesPage /> },
			{
				path: "tactics",
				element: (
					<ComingSoonPage
						title="Tactics"
						description="Short tactical exercises will live here."
					/>
				),
			},
			{
				path: "puzzles",
				element: (
					<ComingSoonPage
						title="Puzzles"
						description="Puzzles from real positions will live here."
					/>
				),
			},
			{
				path: "endgames",
				element: (
					<ComingSoonPage
						title="Endgames"
						description="Essential endgame technique will be trained here."
					/>
				),
			},
			{ path: "settings", element: <SettingsPage /> },
			{ path: "sources", element: <SourcesPage /> },
			{ path: "*", element: <NotFoundPage /> },
		],
	},
];
