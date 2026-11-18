import { isLimitRefusal } from '../api/client'

// Why a run could not be started, as the Claims page's trigger records it for
// the run page (the trigger navigates before the request is answered, so the
// run page is where a refusal is first seen). `limitReached` marks the usage
// limit's refusal (Prompt 34), which the run page shows as the backend's
// sentence alone rather than as a failure.
export interface RunStartError {
  message: string
  limitReached: boolean
}

export function runStartErrorKey(correlationId: string): [string, string] {
  return ['runError', correlationId]
}

export function toRunStartError(err: unknown): RunStartError {
  return {
    message: err instanceof Error ? err.message : String(err),
    limitReached: isLimitRefusal(err),
  }
}
