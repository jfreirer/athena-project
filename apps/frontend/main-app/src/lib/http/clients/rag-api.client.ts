import { getToken } from '@/lib/auth/token-storage'
import { getActiveOrganizationId } from '@/lib/organizations/active-organization'
import { createApiClient } from '../create-api-client'
import { notifyUnauthorized } from '../unauthorized'

/**
 * Client of rag-api (documents, search and AI features). Same session as domain-api:
 * rag-api validates the token issued by domain-api and the active organization.
 */
export const ragApiClient = createApiClient(import.meta.env.VITE_RAG_API_URL, {
  getToken,
  getHeaders: (): Record<string, string> => {
    const organizationId = getActiveOrganizationId()
    return organizationId ? { 'X-Organization-Id': organizationId } : {}
  },
  onUnauthorized: notifyUnauthorized,
})
