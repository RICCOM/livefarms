
const API_BASE_URL = '/api/v1'

export async function apiRequest(
  endpoint,
  {
    method = 'GET',
    body,
    token,
    headers = {},
  } = {},
) {
  const requestHeaders = {
    Accept: 'application/json',
    ...headers,
  }

  if (body !== undefined) {
    requestHeaders['Content-Type'] = 'application/json'
  }

  if (token) {
    requestHeaders.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method,
    headers: requestHeaders,
    body: body === undefined ? undefined : JSON.stringify(body),
  })

  const contentType = response.headers.get('content-type') || ''

  const data = contentType.includes('application/json')
    ? await response.json()
    : null

  if (!response.ok) {
    const error = new Error(
      data?.error || data?.message || `Request failed (${response.status})`,
    )

    error.status = response.status
    error.data = data

    throw error
  }

  return data
}
