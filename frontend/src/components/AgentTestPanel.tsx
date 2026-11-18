import { useState } from 'react'
import { isLimitRefusal, testAgent } from '../api/client'
import { Button, Card, JsonBlock, LimitNotice } from './ui'

// One agent's test-bench panel. The request body is a JSON textarea (pre-filled
// with a valid sample); submit posts to the agent's test endpoint and renders the
// typed output + LLM-call metadata. Out-of-band: no claim, no audit entry.
// `note` is optional per-agent helper copy (e.g. Doc-Parser's sentinel caveat).
export function AgentTestPanel({
  agent,
  label,
  sample,
  note,
}: {
  agent: string
  label: string
  sample: string
  note?: string
}) {
  const [body, setBody] = useState(sample)
  const [result, setResult] = useState<unknown>(null)
  const [error, setError] = useState<string | null>(null)
  // The usage limit's refusal (Prompt 34) is shown as the backend's sentence in
  // the notice style, apart from a request that failed.
  const [limit, setLimit] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const run = async () => {
    setError(null)
    setLimit(null)
    setBusy(true)
    try {
      const parsed = JSON.parse(body)
      setResult(await testAgent(agent, parsed))
    } catch (err) {
      if (isLimitRefusal(err)) setLimit(err.message)
      else setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card title={label}>
      {note && <p className="mb-2 text-xs text-slate-500">{note}</p>}
      <textarea
        aria-label={`${label} input`}
        className="w-full rounded border border-slate-300 p-2 font-mono text-xs"
        rows={5}
        value={body}
        onChange={(e) => setBody(e.target.value)}
      />
      {error && <p className="mt-1 text-sm text-red-600">{error}</p>}
      {limit && (
        <div className="mt-1">
          <LimitNotice message={limit} />
        </div>
      )}
      <div className="mt-2">
        <Button onClick={run} disabled={busy}>
          {busy ? 'Running…' : `Run ${label}`}
        </Button>
      </div>
      {result !== null && (
        <div className="mt-3">
          <JsonBlock value={result} />
        </div>
      )}
    </Card>
  )
}
