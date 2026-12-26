
import { apiRequest } from './api'

export function register(userData) {
  return apiRequest('/auth/register', {
    method: 'POST',
    body: userData,
  })
}

export function login(credentials) {
  return apiRequest('/auth/login', {
    method: 'POST',
    body: credentials,
  })
}

export function getCurrentUser(token) {
  return apiRequest('/auth/me', {
    method: 'GET',
    token,
  })
}
