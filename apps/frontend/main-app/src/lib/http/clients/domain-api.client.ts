import { createApiClient } from '../create-api-client'

export const domainApiClient = createApiClient(import.meta.env.VITE_DOMAIN_API_URL)
