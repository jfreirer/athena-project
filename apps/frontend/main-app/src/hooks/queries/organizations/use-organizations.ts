import { useQuery } from '@tanstack/react-query'

import { organizationsQueryOptions } from './organizations.query'

export function useOrganizations() {
  return useQuery(organizationsQueryOptions())
}
