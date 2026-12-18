// This test reads a file from the backend tree, so it needs Node's types; the
// app's tsconfig stays browser-only (the pattern of copy/run.test.ts).
/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { demoClaims } from './demoClaims'
import copy from './demoClaims.json'

// Prompt 37: one source for the scripted claims. The frontend's copy must be
// the backend's file, key for key, so a button never submits wording the
// verification script and the MCP tool do not.
describe('the scripted demonstration claims', () => {
  const backendFile = JSON.parse(
    readFileSync(resolve(__dirname, '../../../backend/data/demo_claims.json'), 'utf8'),
  )

  it('are a copy of backend/data/demo_claims.json, with nothing changed', () => {
    expect(copy).toEqual(backendFile)
  })

  it('give the form each claim’s label and submission as the file holds them', () => {
    expect(demoClaims).toEqual(
      backendFile.claims.map((claim: { label: string; submission: unknown }) => ({
        label: claim.label,
        submission: claim.submission,
      })),
    )
    expect(demoClaims.map((d) => d.submission.scenario_tag)).toEqual([
      'auto_approve',
      'threshold_escalation',
      'guardrail_escalation',
    ])
  })
})
