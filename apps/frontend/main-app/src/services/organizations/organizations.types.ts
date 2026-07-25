export interface Organization {
  id: string
  name: string
  dom: string
  createdAt: string
  updatedAt: string
}

export interface OrganizationFilters {
  search?: string
  page?: number
}
