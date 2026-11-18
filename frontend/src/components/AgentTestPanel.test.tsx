import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { CALLER_LIMIT_SENTENCE, stubFetchWithStatus } from '../test/limitFixtures'
import { renderWithProviders, stubFetch } from '../test/utils'
import { AgentTestPanel } from './AgentTestPanel'

describe('AgentTestPanel', () => {
  beforeEach(() =>
    stubFetch([
      [
        '/api/agents/test/doc-parser',
        { output: { claim_type: 'water_damage' }, meta: { model: 'haiku' } },
      ],
    ]),
  )
  afterEach(() => vi.unstubAllGlobals())

  it('runs the agent and renders the typed result', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <AgentTestPanel agent="doc-parser" label="Doc-Parser" sample='{"narrative":"Burst pipe."}' />,
    )
    await user.click(screen.getByRole('button', { name: /run doc-parser/i }))
    await waitFor(() => expect(screen.getByText(/water_damage/)).toBeInTheDocument())
    expect(screen.getByText(/haiku/)).toBeInTheDocument()
  })

  it('surfaces a JSON parse error without calling the API', async () => {
    const fetchMock = stubFetch([['/api/agents/test/doc-parser', {}]])
    const user = userEvent.setup()
    renderWithProviders(<AgentTestPanel agent="doc-parser" label="Doc-Parser" sample="not json" />)
    await user.click(screen.getByRole('button', { name: /run doc-parser/i }))
    // The error paragraph appears; the API is never called for invalid JSON.
    expect(await screen.findByText(/json/i, { selector: 'p' })).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  // Prompt 34: the usage limit's refusal is the backend's sentence in the
  // notice, where the button was pressed, and never as a red failure.
  it('shows the usage limit’s sentence in the notice and no failure text', async () => {
    stubFetchWithStatus([['/api/agents/test/doc-parser', 429, { detail: CALLER_LIMIT_SENTENCE }]])
    const user = userEvent.setup()
    renderWithProviders(
      <AgentTestPanel agent="doc-parser" label="Doc-Parser" sample='{"narrative":"Burst pipe."}' />,
    )
    await user.click(screen.getByRole('button', { name: /run doc-parser/i }))
    const notice = await screen.findByTestId('limit-notice')
    expect(notice).toHaveTextContent(CALLER_LIMIT_SENTENCE)
    expect(notice.textContent).toBe(CALLER_LIMIT_SENTENCE)
    expect(screen.getAllByText(CALLER_LIMIT_SENTENCE)).toHaveLength(1)
    expect(screen.getByRole('button', { name: /run doc-parser/i })).toBeEnabled()
  })

  it('keeps an ordinary failure out of the notice', async () => {
    stubFetchWithStatus([['/api/agents/test/doc-parser', 404, { detail: 'unknown variant' }]])
    const user = userEvent.setup()
    renderWithProviders(
      <AgentTestPanel agent="doc-parser" label="Doc-Parser" sample='{"narrative":"Burst pipe."}' />,
    )
    await user.click(screen.getByRole('button', { name: /run doc-parser/i }))
    expect(await screen.findByText('unknown variant')).toBeInTheDocument()
    expect(screen.queryByTestId('limit-notice')).not.toBeInTheDocument()
  })

  it('clears the notice when the next probe is allowed', async () => {
    stubFetchWithStatus([['/api/agents/test/doc-parser', 429, { detail: CALLER_LIMIT_SENTENCE }]])
    const user = userEvent.setup()
    renderWithProviders(
      <AgentTestPanel agent="doc-parser" label="Doc-Parser" sample='{"narrative":"Burst pipe."}' />,
    )
    await user.click(screen.getByRole('button', { name: /run doc-parser/i }))
    await screen.findByTestId('limit-notice')
    stubFetch([['/api/agents/test/doc-parser', { output: { claim_type: 'water_damage' } }]])
    await user.click(screen.getByRole('button', { name: /run doc-parser/i }))
    await waitFor(() => expect(screen.getByText(/water_damage/)).toBeInTheDocument())
    expect(screen.queryByTestId('limit-notice')).not.toBeInTheDocument()
  })
})
