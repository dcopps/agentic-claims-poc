import { vi, type Mock } from 'vitest'

// The usage limit's refusals as the backend sends them (Prompt 34). The
// sentences are the backend's; they appear here only as test data, to prove
// the pages show whatever sentence arrives and write none of their own.
export const CALLER_LIMIT_SENTENCE =
  'You have started several runs in a short time. Please wait a few minutes and try again.'
export const DAILY_LIMIT_SENTENCE =
  'Today’s limit for this demonstration has been reached. Please try again tomorrow.'

// A fetch stub like `stubFetch`, with a status per route: [match, status, body].
// The first match wins; anything unmatched is a 404.
export function stubFetchWithStatus(routes: Array<[string, number, unknown]>): Mock {
  const fn = vi.fn((input: unknown) => {
    const url = typeof input === 'string' ? input : ((input as { url?: string })?.url ?? '')
    for (const [match, status, body] of routes) {
      if (url.includes(match)) {
        const text = typeof body === 'string' ? body : JSON.stringify(body)
        return Promise.resolve(new Response(text, { status }))
      }
    }
    return Promise.resolve(new Response('{"detail":"not found"}', { status: 404 }))
  })
  ;(globalThis as unknown as { fetch: unknown }).fetch = fn
  return fn
}
