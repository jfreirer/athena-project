export type SuggestionStatus = 'pending' | 'generating' | 'ready' | 'no_references' | 'failed'
export type SuggestionStage = 'searching' | 'reading' | 'drafting'
export type ProposalConfidence = 'high' | 'medium' | 'low'
export type SuggestionRating = 'useful' | 'not_useful'

export interface SimilarBugDto {
  task_id: string
  key: string
  title: string
  project_id: string
  project_name: string
  similarity: number
  resolution: string | null
  root_cause: string | null
  resolution_summary: string | null
  fixed_in_version: string | null
  closed_at: string | null
}

export interface ProposalDto {
  title: string
  probable_cause: string
  steps: string[]
  confidence: ProposalConfidence
  reference_keys: string[]
}

export interface SuggestionDto {
  bug_resolution_suggestion_id: string
  status: SuggestionStatus
  stage: SuggestionStage | null
  similar_bugs: SimilarBugDto[]
  proposals: ProposalDto[]
  requested_by: { user_id: string; email: string; full_name: string | null } | null
  my_feedback: { rating: SuggestionRating; proposal_index: number | null; comment: string | null } | null
  created_at: string
  finished_at: string | null
}

export interface SimilarBug {
  taskId: string
  key: string
  /** Number of the bug in its project (for links). */
  number: number
  title: string
  projectId: string
  projectName: string
  similarity: number
  /** "fixed", or null: resolution not documented. */
  resolution: string | null
  rootCause: string | null
  resolutionSummary: string | null
  fixedInVersion: string | null
  closedAt: string | null
}

export interface Proposal {
  title: string
  probableCause: string
  steps: string[]
  confidence: ProposalConfidence
  referenceKeys: string[]
}

export interface Suggestion {
  id: string
  status: SuggestionStatus
  stage: SuggestionStage | null
  similarBugs: SimilarBug[]
  proposals: Proposal[]
  requestedBy: string | null
  myRating: SuggestionRating | null
  createdAt: string
}

/** Still being generated: keep polling. */
export const isInProgress = (suggestion: Suggestion) =>
  suggestion.status === 'pending' || suggestion.status === 'generating'
