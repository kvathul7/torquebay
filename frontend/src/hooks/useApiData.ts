import { useCallback, useEffect, useState } from 'react'
import { api, errorMessage } from '../api/client'

/**
 * Loads a GET endpoint and keeps loading/error state with it. Every list screen
 * uses this, so refresh-after-save is one call rather than bespoke plumbing.
 */
export function useApiData<T>(path: string, params?: Record<string, unknown>, enabled = true) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(enabled)
  const [error, setError] = useState('')

  const serialisedParams = JSON.stringify(params ?? {})

  const reload = useCallback(async () => {
    if (!enabled) {
      setLoading(false)
      return
    }
    setError('')
    try {
      const { data: body } = await api.get<T>(path, { params: JSON.parse(serialisedParams) })
      setData(body)
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setLoading(false)
    }
  }, [path, serialisedParams, enabled])

  useEffect(() => {
    let cancelled = false
    const run = async () => {
      setLoading(true)
      await reload()
      if (cancelled) return
    }
    run()
    return () => { cancelled = true }
  }, [reload])

  return { data, loading, error, reload, setData }
}

/** Convenience wrapper for endpoints that return an array. */
export function useApiList<T>(path: string, params?: Record<string, unknown>, enabled = true) {
  const result = useApiData<T[]>(path, params, enabled)
  return { ...result, items: result.data ?? [] }
}
