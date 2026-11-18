import { afterEach, describe, expect, it, vi } from 'vitest'
import { CALLER_LIMIT_SENTENCE, stubFetchWithStatus } from '../test/limitFixtures'
import { ApiError, isLimitRefusal, testAgent } from './client'

// Prompt 34: the pages tell the usage limit's refusal from every other failure
// by the status, never by matching the sentence.
describe('isLimitRefusal', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('is true for a 429', () => {
    expect(isLimitRefusal(new ApiError(429, CALLER_LIMIT_SENTENCE, true))).toBe(true)
    expect(isLimitRefusal(new ApiError(429, '429 Too Many Requests'))).toBe(true)
  })

  it('is true for a 503 only when the backend itself said why', () => {
    expect(isLimitRefusal(new ApiError(503, 'The system cannot check…', true))).toBe(true)
    // A proxy or a waking server answers 503 with no detail: a fault, not a limit.
    expect(isLimitRefusal(new ApiError(503, '503 Service Unavailable'))).toBe(false)
  })

  it('is false for every other failure', () => {
    expect(isLimitRefusal(new ApiError(409, 'closed', true))).toBe(false)
    expect(isLimitRefusal(new ApiError(404, 'not found', true))).toBe(false)
    expect(isLimitRefusal(new Error('network down'))).toBe(false)
    expect(isLimitRefusal('429')).toBe(false)
  })

  it('reads the status and the sentence from a refused request', async () => {
    stubFetchWithStatus([['/api/agents/test/', 429, { detail: CALLER_LIMIT_SENTENCE }]])
    const err = await testAgent('doc-parser', {}).catch((e: unknown) => e)
    expect(isLimitRefusal(err)).toBe(true)
    expect((err as ApiError).message).toBe(CALLER_LIMIT_SENTENCE)
    expect((err as ApiError).fromBackend).toBe(true)
  })

  it('marks a failure with no JSON detail as not from the backend', async () => {
    stubFetchWithStatus([['/api/agents/test/', 503, 'upstream connect error']])
    const err = await testAgent('doc-parser', {}).catch((e: unknown) => e)
    expect((err as ApiError).status).toBe(503)
    expect((err as ApiError).fromBackend).toBe(false)
    expect(isLimitRefusal(err)).toBe(false)
  })
})
