/**
 * Purpose: Single TanStack Query client for the app. Centralises the polling
 *          cadence (the dashboard reflects field state on a ~30 s beat) and
 *          retry policy so screens don't each reconfigure it.
 * Inputs:  none.
 * Outputs: `queryClient` for <QueryClientProvider>.
 */
import { QueryClient } from '@tanstack/react-query'

import { ApiError } from '@/lib/api'

export const REFRESH_MS = 30_000

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchInterval: REFRESH_MS,
      refetchOnWindowFocus: true,
      staleTime: 10_000,
      retry: (failureCount, error) => {
        // Don't hammer the backend on a 4xx; do retry transient failures.
        if (error instanceof ApiError && error.status >= 400 && error.status < 500) {
          return false
        }
        return failureCount < 2
      },
    },
  },
})
