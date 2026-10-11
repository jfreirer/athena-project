/** `POST /auth/token` response. */
export interface TokenResponse {
  access_token: string
  token_type: string
}

/** `GET /users/me` response (`UserRead` in the domain API). */
export interface UserDto {
  user_id: string
  email: string
  full_name: string | null
  disabled: boolean
  created_at: string
  updated_at: string
}

export interface User {
  id: string
  email: string
  fullName: string | null
  disabled: boolean
  createdAt: string
  updatedAt: string
}

export interface LoginCredentials {
  email: string
  password: string
}
