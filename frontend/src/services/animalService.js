
import { apiRequest } from './api'

export async function getAnimals(token) {
  if (!token) {
    throw new Error('Authentication is required to load livestock.')
  }

  const response = await apiRequest('/animals', { token })

  if (!Array.isArray(response?.animals)) {
    throw new Error('Invalid livestock response received.')
  }

  return response.animals
}
