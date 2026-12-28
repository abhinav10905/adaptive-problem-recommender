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

// Register a new user using the existing email/password flow.
export async function registerUser(data: RegisterData): Promise<User> {
  const response = await api.post<User>('/auth/register', data)
  return response.data
}

// Login using the existing OAuth2 password form.
export async function loginUser(
  credentials: LoginCredentials,
): Promise<User> {
  const formData = new URLSearchParams()

  formData.append('username', credentials.email)
  formData.append('password', credentials.password)

  const response = await api.post<TokenResponse>(
    '/auth/login',
    formData,
    {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    },
  )

  localStorage.setItem('access_token', response.data.access_token)

  const userResponse = await api.get<User>('/auth/me')
  return userResponse.data
}

// Exchange a Google Identity Services ID token for an APR access token.
export async function loginWithGoogle(
  credential: string,
): Promise<User> {
  const response = await api.post<TokenResponse>(
    '/auth/google',
    { credential },
  )

  localStorage.setItem('access_token', response.data.access_token)

  const userResponse = await api.get<User>('/auth/me')
  return userResponse.data
}

export async function getCurrentUser(): Promise<User> {
  const response = await api.get<User>('/auth/me')
  return response.data
}

export function logoutUser(): void {
  localStorage.removeItem('access_token')
}
