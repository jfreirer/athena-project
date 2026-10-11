export const organizationsKeys = {
  all: ['organizations'] as const,
  lists: () => [...organizationsKeys.all, 'list'] as const,
  list: () => [...organizationsKeys.lists()] as const,
  currents: () => [...organizationsKeys.all, 'current'] as const,
  current: (organizationId: string | null) => [...organizationsKeys.currents(), organizationId] as const,
}
