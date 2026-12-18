// The three scripted demonstration claims the form's buttons pre-fill. Their
// one source is backend/data/demo_claims.json, which the seed module (and so
// the MCP `run_scenario` tool) and the verification script read (Prompt 37).
// The frontend builds from its own tree on every host, so it reads the copy
// beside this file; demoClaims.test.ts reads the backend's file from disk and
// fails when the two differ, the way run.test.ts holds the thresholds.
// Submitting one creates a NEW claim (a fresh claim_id).

import type { ClaimSubmission } from '../api/types'
import source from './demoClaims.json'

export interface DemoClaim {
  label: string
  submission: ClaimSubmission
}

// The JSON's string fields are wider than the submission's unions (claim type,
// scenario tag). The copy test pins the file's content, and ClaimForm.test.tsx
// submits each one, so the cast is checked rather than trusted.
export const demoClaims: DemoClaim[] = source.claims.map((claim) => ({
  label: claim.label,
  submission: claim.submission as ClaimSubmission,
}))
