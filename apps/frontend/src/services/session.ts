const RUN_ID_KEY = 'current_run_id'

export function getCurrentRunId(): string | null {
  return localStorage.getItem(RUN_ID_KEY)
}

export function setCurrentRunId(runId: string): void {
  localStorage.setItem(RUN_ID_KEY, runId)
}

export function clearCurrentRunId(): void {
  localStorage.removeItem(RUN_ID_KEY)
}
