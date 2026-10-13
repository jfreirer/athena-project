import { useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useRouter } from '@tanstack/react-router'

import { endSession } from '@/lib/auth/session'

export function useLogout() {
  const router = useRouter()
  const queryClient = useQueryClient()

  return useCallback(
    (options?: { preserveLocation?: boolean }) =>
      endSession({ router, queryClient, preserveLocation: options?.preserveLocation }),
    [router, queryClient],
  )
}
