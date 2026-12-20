import type { ProjectRole } from './projects.types'

/** Ordered from most to least privileges. */
export const PROJECT_ROLES: ProjectRole[] = ['admin', 'member', 'viewer']

export const PROJECT_ROLE_LABELS: Record<ProjectRole, string> = {
  admin: 'Propietario',
  member: 'Miembro',
  viewer: 'Lector',
}

export const PROJECT_ROLE_DESCRIPTIONS: Record<ProjectRole, string> = {
  admin: 'Es el propietario del proyecto: gestiona sus ajustes, miembros y flujo de trabajo.',
  member: 'Trabaja en el proyecto.',
  viewer: 'Solo puede consultar el proyecto.',
}

/** Uppercase and without accents ("Diseño" -> "DISENO"). */
const normalize = (value: string) =>
  value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toUpperCase()

/** Same rule as `ck_projects_key_format`: a letter followed by 1-9 letters or digits. */
export const PROJECT_KEY_PATTERN = /^[A-Z][A-Z0-9]{1,9}$/

/** Cleans what the user types in the key field: uppercase, no accents, no symbols. */
export const sanitizeProjectKey = (value: string) => normalize(value).replace(/[^A-Z0-9]/g, '')

/**
 * Key suggested from the project name: the initials of several words
 * ("Athena Platform" -> "AP") or the first letters of a single one ("Athena" -> "ATH").
 * Empty when nothing valid can be derived.
 */
export function suggestProjectKey(name: string) {
  const words = normalize(name)
    .split(/[^A-Z0-9]+/)
    .filter(Boolean)
  // The key must start with a letter
  while (words.length && !/^[A-Z]/.test(words[0])) words.shift()
  if (!words.length) return ''

  const key =
    words.length === 1 ? words[0].slice(0, 3) : words.map((word) => word[0]).join('').slice(0, 4)
  return PROJECT_KEY_PATTERN.test(key) ? key : ''
}
