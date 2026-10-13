import type { User, UserDto } from './auth.types'

export function toUser(dto: UserDto): User {
  return {
    id: dto.user_id,
    email: dto.email,
    fullName: dto.full_name,
    disabled: dto.disabled,
    isSuperadmin: dto.is_superadmin,
    createdAt: dto.created_at,
    updatedAt: dto.updated_at,
  }
}

export function getUserDisplayName(user: User) {
  return user.fullName?.trim() || user.email
}

export function getUserInitials(user: User) {
  const name = user.fullName?.trim()
  if (name) {
    const words = name.split(/\s+/)
    const initials = words.length > 1 ? `${words[0][0]}${words[words.length - 1][0]}` : name.slice(0, 2)
    return initials.toUpperCase()
  }
  return user.email.slice(0, 2).toUpperCase()
}
