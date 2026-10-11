import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import type { RequestOptions } from '@/lib/http/create-api-client'
import { toUser } from './auth.mappers'
import type { LoginCredentials, TokenResponse, UserDto } from './auth.types'

export const authService = {
  /** OAuth2 password flow: the backend expects form-urlencoded `username` (email) + `password`. */
  login: ({ email, password }: LoginCredentials) =>
    domainApiClient.post<TokenResponse>(
      '/auth/token',
      new URLSearchParams({ username: email.trim(), password }),
      { skipAuth: true },
    ),

  getCurrentUser: async (options?: Pick<RequestOptions, 'signal' | 'skipUnauthorizedHandler'>) =>
    toUser(await domainApiClient.get<UserDto>('/users/me', options)),
}
