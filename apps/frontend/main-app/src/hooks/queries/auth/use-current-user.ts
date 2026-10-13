import { useSuspenseQuery } from '@tanstack/react-query'

import { currentUserQueryOptions } from './current-user.query'

/**
 * Authenticated user. Only use it under the `_authenticated` layout, whose `beforeLoad`
 * guarantees the data is already in the cache.
 */
export function useCurrentUser() {
  return useSuspenseQuery(currentUserQueryOptions())
}
