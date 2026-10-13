import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import type { RequestOptions } from '@/lib/http/create-api-client'
import { toUser } from './auth.mappers'
import type {
  LoginCredentials,
  PasswordChangeInput,
  ProfileInput,
  TokenResponse,
  UserDto,
} from './auth.types'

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

  /** The current user edits its own name and/or email (the email needs the current password). */
  updateProfile: async ({ fullName, email, currentPassword }: ProfileInput) =>
    toUser(
      await domainApiClient.patch<UserDto>('/users/me', {
        ...(fullName !== undefined && { full_name: fullName }),
        ...(email !== undefined && { email, current_password: currentPassword }),
      }),
    ),

  changePassword: ({ currentPassword, newPassword }: PasswordChangeInput) =>
    domainApiClient.post<void>('/users/me/password', {
      current_password: currentPassword,
      new_password: newPassword,
    }),
}
