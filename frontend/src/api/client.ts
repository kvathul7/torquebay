import axios, { AxiosError } from 'axios'

/**
 * Same-origin API client. In production Spring Boot serves both this bundle and
 * /api, so relative URLs and the session cookie need no configuration at all.
 */
export const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 60000,
  headers: { Accept: 'application/json' },
})

export interface ApiErrorBody {
  status?: number
  error?: string
  message?: string
  path?: string
  fields?: Record<string, string>
}

/** Everything the UI needs to show about a failure, in one shape. */
export class AppError extends Error {
  code: string
  status: number
  fields?: Record<string, string>

  constructor(message: string, code: string, status: number, fields?: Record<string, string>) {
    super(message)
    this.code = code
    this.status = status
    this.fields = fields
  }
}

/** Listeners notified when the server says the session has gone. */
type UnauthorizedHandler = () => void
let onUnauthorized: UnauthorizedHandler | null = null
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null) {
  onUnauthorized = handler
}

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    // The backend is a child process on loopback; a transport failure means it
    // has stopped, which is worth saying plainly rather than "Network Error".
    if (!error.response) {
      return Promise.reject(new AppError(
        'The TorqueBay service is not responding. If this persists, close the ' +
        'application and open it again.',
        'BACKEND_UNREACHABLE', 0))
    }

    const { status, data } = error.response
    const code = data?.error || 'ERROR'
    const message = data?.message || defaultMessage(status)

    if (status === 401 && code === 'UNAUTHENTICATED') {
      onUnauthorized?.()
    }
    return Promise.reject(new AppError(message, code, status, data?.fields))
  },
)

function defaultMessage(status: number): string {
  switch (status) {
    case 400: return 'That request could not be processed. Please check the details.'
    case 401: return 'Please sign in to continue.'
    case 403: return 'Your role does not permit this action.'
    case 404: return 'That record could not be found.'
    case 409: return 'That action conflicts with the current data.'
    case 413: return 'That file is too large.'
    default:  return 'Something went wrong. Please try again.'
  }
}

export function errorMessage(e: unknown): string {
  if (e instanceof AppError) return e.message
  if (e instanceof Error) return e.message
  return 'Something went wrong.'
}

/** Opens a generated PDF or CSV in a new window without leaving the app. */
export async function openDocument(path: string, filename?: string) {
  const response = await api.get(path, { responseType: 'blob' })
  const blob = new Blob([response.data], {
    type: String(response.headers['content-type'] ?? 'application/octet-stream'),
  })
  const url = URL.createObjectURL(blob)
  if (filename) {
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
  } else {
    window.open(url, '_blank', 'noopener')
  }
  // Give the viewer time to read the blob before revoking it.
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}
