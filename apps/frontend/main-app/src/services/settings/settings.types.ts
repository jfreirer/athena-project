export type GoogleKeySource = 'database' | 'environment'

export interface SettingsDto {
  google_api_key: {
    configured: boolean
    source: GoogleKeySource | null
    /** Last characters of the key ("…x7Qa"); the key itself is never returned. */
    hint: string | null
  }
  auto_indexing: boolean
  updated_at: string | null
  updated_by: string | null
}

export interface Settings {
  googleApiKey: {
    configured: boolean
    source: GoogleKeySource | null
    hint: string | null
  }
  autoIndexing: boolean
  updatedAt: string | null
  updatedBy: string | null
}

/** Fields left out stay as they are. `googleApiKey`: a value sets it, null removes the stored one. */
export interface SettingsUpdateInput {
  googleApiKey?: string | null
  autoIndexing?: boolean
}
