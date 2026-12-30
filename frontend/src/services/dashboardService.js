
import { apiRequest } from './api'

function requireArray(data, key, endpoint) {
  if (!Array.isArray(data?.[key])) {
    throw new Error(`Invalid response received from ${endpoint}.`)
  }

  return data[key]
}

export async function getDashboardData(token, role) {
  if (!token) {
    throw new Error('Authentication is required to load the dashboard.')
  }

  const requests = [
    apiRequest('/animals', { token }),
    apiRequest('/boardings', { token }),
  ]

  let farmsEndpoint = null

  if (role === 'farm_manager') {
    farmsEndpoint = '/farms/assigned'
  } else if (role === 'farmer') {
    farmsEndpoint = '/farms/discover'
  }

  if (farmsEndpoint) {
    requests.push(apiRequest(farmsEndpoint, { token }))
  }

  const [
    animalsResponse,
    boardingsResponse,
    farmsResponse,
  ] = await Promise.all(requests)

  const animals = requireArray(
    animalsResponse,
    'animals',
    '/animals',
  )

  const boardings = requireArray(
    boardingsResponse,
    'boardings',
    '/boardings',
  )

  const farms = farmsEndpoint
    ? requireArray(farmsResponse, 'farms', farmsEndpoint)
    : []

  return {
    animals,
    boardings,
    farms,
    metrics: {
      livestock: animals.length,
      boardings: boardings.length,
      farms: farms.length,
    },
  }
}
