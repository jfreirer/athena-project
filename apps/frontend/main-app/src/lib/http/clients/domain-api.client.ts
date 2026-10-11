import { getToken } from '@/lib/auth/token-storage'
import { getActiveOrganizationId } from '@/lib/organizations/active-organization'
import { createApiClient } from '../create-api-client'
import { notifyUnauthorized } from '../unauthorized'

export const domainApiClient = createApiClient(import.meta.env.VITE_DOMAIN_API_URL, {
  getToken,
  getHeaders: (): Record<string, string> => {
    const organizationId = getActiveOrganizationId()
    return organizationId ? { 'X-Organization-Id': organizationId } : {}
  },
  onUnauthorized: notifyUnauthorized,
})
