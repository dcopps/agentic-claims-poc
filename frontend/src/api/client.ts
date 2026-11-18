// Typed fetch wrappers over the backend API. One small module so every component
// shares the same base URL and error handling. No state library — plain fetch.

import type {
  AuditEntry,
  ChainVerification,
  ClaimRecord,
  ClaimStatus,
  ClaimSubmission,
  HumanDecisionBody,
  McpCatalogue,
  PipelineResult,
  PolicyIndex,
  RunComparison,
  RunListItem,
  RunSummary,
} from './types'

export const API_BASE = import.meta.env.VITE_API_BASE_URL ?? ''

// A failed request, with the status kept so a page can tell "not found" from
// every other failure without parsing the message (Prompt 32). Callers that
// only read `.message` are unchanged: it is still the backend's detail.
export class ApiError extends Error {
  readonly status: number
  // True when the message is the backend's own `detail`, false when the
  // response carried none and the message is the bare status line.
  readonly fromBackend: boolean

  constructor(status: number, detail: string, fromBackend = false) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.fromBackend = fromBackend
  }
}

const TOO_MANY_REQUESTS = 429
const SERVICE_UNAVAILABLE = 503

// Whether a failure is the backend's usage limit speaking (Prompt 34): a 429,
// or a 503 that carries the backend's own sentence. A 503 with no detail is a
// proxy or a waking server, which is a fault, not a limit. The sentence itself
// is the backend's; no limit wording is written in the frontend.
export function isLimitRefusal(err: unknown): err is ApiError {
  if (!(err instanceof ApiError)) return false
  return err.status === TOO_MANY_REQUESTS || (err.status === SERVICE_UNAVAILABLE && err.fromBackend)
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    // Surface the backend's detail message so the UI can show why a request
    // failed (a 409 active-run, a 422 validation error, etc.).
    let detail = `${res.status} ${res.statusText}`
    let fromBackend = false
    try {
      const body = await res.json()
      if (typeof body?.detail === 'string' && body.detail) {
        detail = body.detail
        fromBackend = true
      }
    } catch {
      // non-JSON error body — keep the status line
    }
    throw new ApiError(res.status, detail, fromBackend)
  }
  return (await res.json()) as T
}

export function submitClaim(submission: ClaimSubmission): Promise<ClaimRecord> {
  return request<ClaimRecord>('/api/claims', {
    method: 'POST',
    body: JSON.stringify(submission),
  })
}

export function listClaims(status?: ClaimStatus): Promise<ClaimRecord[]> {
  const query = status ? `?status=${status}` : ''
  return request<ClaimRecord[]>(`/api/claims${query}`)
}

export function listClaimRuns(claimId: string): Promise<RunSummary[]> {
  return request<RunSummary[]>(`/api/claims/${claimId}/runs`)
}

export function runPipeline(
  claimId: string,
  correlationId: string,
  variant = 'default',
): Promise<PipelineResult> {
  return request<PipelineResult>(
    `/api/pipeline/run/${claimId}?variant=${variant}&correlation_id=${correlationId}`,
    { method: 'POST' },
  )
}

export function replayPipeline(
  claimId: string,
  correlationId: string,
  variant: string,
): Promise<PipelineResult> {
  return request<PipelineResult>(
    `/api/pipeline/replay/${claimId}?variant=${variant}&correlation_id=${correlationId}`,
    { method: 'POST' },
  )
}

export function compareRuns(a: string, b: string): Promise<RunComparison> {
  return request<RunComparison>(`/api/runs/compare/${a}/${b}`)
}

export function getClaim(claimId: string): Promise<ClaimRecord> {
  return request<ClaimRecord>(`/api/claims/${claimId}`)
}

// The latest runs across every claim (Prompt 32), or with `prefix` the runs
// whose id starts with it — how the Audit page resolves a short id.
export function listRuns(
  options: { limit?: number; prefix?: string } = {},
): Promise<RunListItem[]> {
  const params = new URLSearchParams()
  if (options.prefix !== undefined) params.set('prefix', options.prefix)
  if (options.limit !== undefined) params.set('limit', String(options.limit))
  const query = params.toString()
  return request<RunListItem[]>(`/api/runs${query ? `?${query}` : ''}`)
}

export function getRun(correlationId: string): Promise<PipelineResult> {
  return request<PipelineResult>(`/api/runs/${correlationId}`)
}

export function listAuditEntries(correlationId: string): Promise<AuditEntry[]> {
  return request<AuditEntry[]>(`/api/audit?correlation_id=${correlationId}`)
}

export function verifyChain(correlationId: string): Promise<ChainVerification> {
  return request<ChainVerification>(`/api/audit/verify/${correlationId}`)
}

export function submitHumanDecision(
  claimId: string,
  body: HumanDecisionBody,
): Promise<ClaimRecord> {
  return request<ClaimRecord>(`/api/claims/${claimId}/human-decision`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function testAgent<T>(agent: string, body: unknown, variant = 'default'): Promise<T> {
  return request<T>(`/api/agents/test/${agent}?variant=${variant}`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function streamUrl(correlationId: string): string {
  return `${API_BASE}/api/pipeline/stream/${correlationId}`
}

// --- Phase 10: MCP catalogue and activity feed --------------------------------

export function getMcpCatalogue(): Promise<McpCatalogue> {
  return request('/api/mcp/tools')
}

export function mcpActivityUrl(): string {
  return `${API_BASE}/api/mcp/activity`
}

// The URL an MCP client connects to. With no explicit API base (the dev proxy
// case) the backend is on this origin, so the page's origin is the right host.
export function mcpEndpointUrl(): string {
  return `${API_BASE || window.location.origin}/mcp`
}

// --- Prompt 27: the indexed policy ------------------------------------------------

export function getPolicy(): Promise<PolicyIndex> {
  return request('/api/policy')
}
