
import { apiRequest } from './api'

function requireToken(token) {
  if (!token) {
    throw new Error('Authentication is required.')
  }
}

function requireBoardingId(boardingId) {
  if (!Number.isInteger(boardingId) || boardingId <= 0) {
    throw new Error('A valid boarding ID is required.')
  }
}

export async function getBoardings(token) {
  requireToken(token)

  const response = await apiRequest('/boardings', { token })

  if (!Array.isArray(response?.boardings)) {
    throw new Error('Invalid boarding response received.')
  }

  return response.boardings
}

export async function createBoardingRequest(token, payload) {
  requireToken(token)

  const response = await apiRequest('/boardings', {
    method: 'POST',
    token,
    body: payload,
  })

  return response.boarding
}

export async function proposeBoardingRate(
  token,
  boardingId,
  monthlyRate,
) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/propose-rate`,
    {
      method: 'POST',
      token,
      body: { monthly_rate: monthlyRate },
    },
  )

  return response.rate_proposal
}

export async function acceptBoardingRate(token, boardingId) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/accept-rate`,
    { method: 'POST', token },
  )

  return response.boarding
}

export async function declineBoardingRate(
  token,
  boardingId,
  responseNote,
) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/decline-rate`,
    {
      method: 'POST',
      token,
      body: responseNote
        ? { response_note: responseNote }
        : {},
    },
  )

  return response.boarding
}

export async function approveBoarding(token, boardingId) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/approve`,
    { method: 'POST', token },
  )

  return response.boarding
}

export async function rejectBoarding(
  token,
  boardingId,
  rejectionReason,
) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/reject`,
    {
      method: 'POST',
      token,
      body: rejectionReason
        ? { rejection_reason: rejectionReason }
        : {},
    },
  )

  return response.boarding
}

export async function activateBoarding(token, boardingId) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/activate`,
    { method: 'POST', token },
  )

  return response.boarding
}

export async function completeBoarding(token, boardingId) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/complete`,
    { method: 'POST', token },
  )

  return response.boarding
}

export async function cancelBoarding(
  token,
  boardingId,
  cancellationReason,
) {
  requireToken(token)
  requireBoardingId(boardingId)

  const response = await apiRequest(
    `/boardings/${boardingId}/cancel`,
    {
      method: 'POST',
      token,
      body: cancellationReason
        ? { cancellation_reason: cancellationReason }
        : {},
    },
  )

  return response.boarding
}
