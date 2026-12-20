import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type { Settings, SettingsDto, SettingsUpdateInput } from './settings.types'

const toSettings = (dto: SettingsDto): Settings => ({
  googleApiKey: dto.google_api_key,
  autoIndexing: dto.auto_indexing,
  updatedAt: dto.updated_at,
  updatedBy: dto.updated_by,
})

export const settingsService = {
  async get(signal?: AbortSignal): Promise<Settings> {
    return toSettings(await ragApiClient.get<SettingsDto>('/settings', { signal }))
  },

  async update(input: SettingsUpdateInput): Promise<Settings> {
    // Only the fields present are sent: the rest stay as they are
    const body: Record<string, unknown> = {}
    if ('googleApiKey' in input) body.google_api_key = input.googleApiKey
    if ('autoIndexing' in input) body.auto_indexing = input.autoIndexing
    return toSettings(await ragApiClient.put<SettingsDto>('/settings', body))
  },
}

export function getSettingsErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    403: 'Solo el superadministrador de la plataforma puede cambiar la configuración.',
    422: 'La clave de API no es válida: revisa que esté completa.',
  })
}
