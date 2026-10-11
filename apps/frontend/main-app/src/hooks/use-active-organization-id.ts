import { useSyncExternalStore } from 'react'

import {
  getActiveOrganizationId,
  subscribeToActiveOrganization,
} from '@/lib/organizations/active-organization'

export function useActiveOrganizationId() {
  return useSyncExternalStore(subscribeToActiveOrganization, getActiveOrganizationId, () => null)
}
