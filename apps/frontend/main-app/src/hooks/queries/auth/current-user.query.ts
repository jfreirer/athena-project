import { queryOptions } from '@tanstack/react-query'

import { authService } from '@/services/auth/auth.service'
import { authKeys } from './auth.keys'

export const currentUserQueryOptions = () =>
  queryOptions({
    queryKey: authKeys.currentUser(),
    queryFn: ({ signal }) => authService.getCurrentUser({ signal }),
    staleTime: 5 * 60 * 1000,
  })
