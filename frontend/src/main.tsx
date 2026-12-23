import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";

import { AppProviders } from "./app/providers";
import { routes } from "./app/routes";
import "./shared/styles/global.css";

const rootElement = document.getElementById("root");
if (!rootElement) {
	throw new Error("index.html is missing the #root element.");
}

createRoot(rootElement).render(
	<StrictMode>
		<AppProviders>
			<RouterProvider router={createBrowserRouter(routes)} />
		</AppProviders>
	</StrictMode>,
);
