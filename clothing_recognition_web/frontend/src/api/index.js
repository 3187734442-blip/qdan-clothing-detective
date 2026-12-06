import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 30000,
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginRequest = error.config?.url?.includes('/auth/login')
    if (error.response?.status === 401 && !isLoginRequest) {
      const currentPath = window.location.pathname
      if (currentPath !== '/login') {
        const redirect = `${currentPath}${window.location.search}${window.location.hash}`
        window.location.replace(`/login?redirect=${encodeURIComponent(redirect)}`)
      }
    }
    return Promise.reject(error)
  },
)

export const authApi = {
  login: (credentials) => api.post('/auth/login', credentials),
  logout: () => api.post('/auth/logout'),
  me: () => api.get('/auth/me'),
}

export const recordsApi = {
  stats: () => api.get('/records/stats'),
  list: (page = 1, pageSize = 10) =>
    api.get('/records/', { params: { page, page_size: pageSize } }),
  detail: (id) => api.get(`/records/${encodeURIComponent(id)}`),
  exportCsv: (params) =>
    api.get('/records/export', { params, responseType: 'blob', timeout: 60000 }),
}

export const outfitApi = {
  advice: (category) => api.get('/outfit/advice', { params: { category } }),
}

export const wardrobeApi = {
  list: (params) => api.get('/wardrobe/', { params }),
  create: ({ recordId, category, note, file, isFavorite = false } = {}) => {
    const form = new FormData()
    if (recordId) form.append('record_id', recordId)
    if (category) form.append('category', category)
    if (note) form.append('note', note)
    if (file) form.append('file', file)
    form.append('is_favorite', String(Boolean(isFavorite)))
    return api.post('/wardrobe/', form, { timeout: 60000 })
  },
  update: (id, payload) => api.put(`/wardrobe/${encodeURIComponent(id)}`, payload),
  remove: (id) => api.delete(`/wardrobe/${encodeURIComponent(id)}`),
}

export const predictApi = {
  predict: (file, mode, onUploadProgress) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/predict/', formData, {
      params: { mode },
      onUploadProgress,
      timeout: 120000,
    })
  },
}

export const adminApi = {
  modelStatus: () => api.get('/admin/model-status'),
  models: () => api.get('/admin/models'),
  modelHistory: (key) => api.get(`/admin/models/${encodeURIComponent(key)}/history`),
}

export function getApiError(error, fallback = '操作失败，请稍后重试') {
  const detail = error?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg || String(item)).join('；') || fallback
  }
  if (detail && typeof detail === 'object') return detail.message || fallback
  if (error?.code === 'ERR_NETWORK') return '无法连接服务器，请确认后端服务已启动'
  if (error?.code === 'ECONNABORTED') return '请求超时，请稍后重试'
  return fallback
}

export default api
