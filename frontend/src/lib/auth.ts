import axios from 'axios'
import api from './api'

export interface User {
  id: string
  username: string
  email: string
  is_active: boolean
}

export interface LoginCredentials {
  email: string
  password: string
}

export interface RegisterData {
  username: string
  email: string
  password: string
}

interface TokenResponse {
  access_token: string
  token_type: string
}

export function getAuthErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) {
    return fallback
  }

  if (!error.response) {
    return 'Unable to reach the server. Please check your connection and API URL.'
  }

  const detail = error.response.data?.detail

  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }

  if (Array.isArray(detail) && detail.length > 0) {
    const firstMsg = detail[0]?.msg
    if (typeof firstMsg === 'string' && firstMsg.trim()) {
      return firstMsg
    }
  }

  return fallback
}

// Register a new user using the email/password flow.
export async function registerUser(data: RegisterData): Promise<User> {
  const response = await api.post<User>('/auth/register', {
    username: data.username.trim(),
    email: data.email.trim(),
    password: data.password,
  })
  return response.data
}

// Login and fetch the authenticated user profile.
export async function loginUser(
  credentials: LoginCredentials,
): Promise<User> {
  const response = await api.post<TokenResponse>('/auth/login', {
    email: credentials.email.trim(),
    password: credentials.password,
  })

  localStorage.setItem('access_token', response.data.access_token)

  try {
    const userResponse = await api.get<User>('/auth/me')
    return userResponse.data
  } catch (error) {
    localStorage.removeItem('access_token')
    throw error
  }
}

export async function getCurrentUser(): Promise<User> {
  const response = await api.get<User>('/auth/me')
  return response.data
}

export function logoutUser(): void {
  localStorage.removeItem('access_token')
}
