import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type ReactNode, useState } from "react";

import { ThemeProvider } from "../shared/theme/ThemeProvider";

const STALE_TIME_MS = 30_000;

function createQueryClient(): QueryClient {
	return new QueryClient({
		defaultOptions: { queries: { staleTime: STALE_TIME_MS, retry: 1 } },
	});
}

export function AppProviders({ children }: { children: ReactNode }) {
	const [queryClient] = useState(createQueryClient);
	return (
		<QueryClientProvider client={queryClient}>
			<ThemeProvider>{children}</ThemeProvider>
		</QueryClientProvider>
	);
}
