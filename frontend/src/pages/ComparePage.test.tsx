import { screen, within } from '@testing-library/react'
import { Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { DiffSummary } from '../api/types'
import { renderWithProviders, stubFetch } from '../test/utils'
import { ComparePage } from './ComparePage'

const DIFF: DiffSummary = {
  settlement_changed: true,
  settlement_a: '82500.00',
  settlement_b: null,
  escalation_changed: true,
  escalate_a: false,
  escalate_b: true,
  fired_rules_added: ['validator_not_covered'],
  fired_rules_removed: [],
  guardrail_changed: true,
  guardrail_passed_a: true,
  guardrail_passed_b: null,
}

function renderCompare() {
  stubFetch([['/compare', { run_a: {}, run_b: {}, diff: DIFF }]])
  return renderWithProviders(
    <Routes>
      <Route path="/claims/:claimId/compare/:a/:b" element={<ComparePage />} />
    </Routes>,
    { route: '/claims/c1/compare/cid-a/cid-b' },
  )
}

// Prompt 37: a run that ended at the Validator's verdict has no Guardrail
// result and no figure; the comparison says so in words.
describe('ComparePage', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('reads "not run" for a missing Guardrail result and a dash for a missing figure', async () => {
    renderCompare()
    const table = await screen.findByRole('table', { name: 'Comparison diff' })
    const cells = (label: string) =>
      within(within(table).getByText(label).closest('tr')!)
        .getAllByRole('cell')
        .map((td) => td.textContent)
    expect(cells('Guardrail passed')).toEqual(['Guardrail passed', 'true', 'not run'])
    expect(cells('Settlement')).toEqual(['Settlement', '82500.00', '—'])
    expect(table).not.toHaveTextContent('null')
    expect(table).toHaveTextContent('+validator_not_covered')
  })
})
