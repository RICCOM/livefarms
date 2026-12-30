import { apiRequest } from './api'

export async function getDiscoverableFarms(token) {
  if (!token) {
    throw new Error('Authentication is required to discover farms.')
  }

  const response = await apiRequest('/farms/discover', { token })

  if (!Array.isArray(response?.farms)) {
    throw new Error('Invalid farm discovery response received.')
  }

  return response.farms
}
