import { computed, reactive } from 'vue'
import { authApi } from '../api'

export const authState = reactive({
  user: null,
  initialized: false,
  checking: false,
})

export const isAdmin = computed(() => authState.user?.role === 'admin')

let sessionRequest = null

export function fetchSession() {
  if (sessionRequest) return sessionRequest

  authState.checking = true
  sessionRequest = authApi
    .me()
    .then(({ data }) => {
      authState.user = data
    })
    .catch(() => {
      authState.user = null
    })
    .finally(() => {
      authState.initialized = true
      authState.checking = false
      sessionRequest = null
    })

  return sessionRequest
}

export async function login(credentials) {
  const { data } = await authApi.login(credentials)
  authState.user = data
  authState.initialized = true
  return data
}

export async function logout() {
  try {
    await authApi.logout()
  } finally {
    authState.user = null
    authState.initialized = true
  }
}
