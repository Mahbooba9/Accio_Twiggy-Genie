import type {
  Address,
  AuthResponse,
  Cart,
  ChatMessage,
  DietType,
  Facets,
  MenuResponse,
  Order,
  OrderPreview,
  Restaurant,
  ToolCallTrace,
  User,
} from './types'

export const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
const TOKEN_KEY = 'twiggy_genie_token'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number
  code?: string
  constructor(message: string, status: number, code?: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  }
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (res.status === 204) return undefined as T

  let body: unknown = null
  try {
    body = await res.json()
  } catch {
    // non-json response
  }

  if (!res.ok) {
    const detail = (body as { detail?: unknown })?.detail
    if (typeof detail === 'string') {
      throw new ApiError(detail, res.status)
    }
    if (detail && typeof detail === 'object') {
      const obj = detail as { message?: string; code?: string }
      throw new ApiError(obj.message || 'Request failed', res.status, obj.code)
    }
    if (Array.isArray(detail) && detail[0]?.msg) {
      throw new ApiError(String(detail[0].msg), res.status)
    }
    throw new ApiError(`Request failed (${res.status})`, res.status)
  }
  return body as T
}

export const api = {
  // Auth
  register: (payload: {
    email: string
    name: string
    password: string
    diet: DietType
    allergens: string[]
    default_budget: number
    default_city: string
  }) => request<AuthResponse>('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),

  me: () => request<User>('/api/auth/me'),

  generateEvalToken: (payload: {
    diet: DietType
    allergens: string[]
    city: string
    budget: number
  }) => request<{ token: string }>('/api/eval/token', { method: 'POST', body: JSON.stringify(payload) }),

  // Profile & Addresses
  updateProfile: (payload: Partial<Pick<User, 'name' | 'diet' | 'allergens' | 'default_budget' | 'default_city'>>) =>
    request<User>('/api/profile', { method: 'PUT', body: JSON.stringify(payload) }),

  addAddress: (payload: { label: string; line1: string; city: string; is_default: boolean }) =>
    request<Address>('/api/addresses', { method: 'POST', body: JSON.stringify(payload) }),

  deleteAddress: (id: string) => request<void>(`/api/addresses/${id}`, { method: 'DELETE' }),

  // Restaurants & Menus
  facets: () => request<Facets>('/api/restaurants/meta/facets'),

  searchRestaurants: (params: {
    query?: string
    city?: string
    cuisine?: string
    veg_only?: boolean
    max_price?: number
    min_rating?: number
    max_eta_minutes?: number
    open_only?: boolean
  }) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    return request<Restaurant[]>(`/api/restaurants?${qs.toString()}`)
  },

  getMenu: (
    restaurantId: string,
    params: { veg_only?: boolean; jain_only?: boolean; max_price?: number; exclude_unsafe?: boolean; query?: string } = {}
  ) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    return request<MenuResponse>(`/api/restaurants/${restaurantId}/menu?${qs.toString()}`)
  },

  // Cart
  getCart: () => request<Cart>('/api/cart'),

  addToCart: (dish_id: string, quantity = 1, replace_cart = false) =>
    request<Cart>('/api/cart/items', {
      method: 'POST',
      body: JSON.stringify({ dish_id, quantity, replace_cart }),
    }),

  updateCartItem: (dishId: string, quantity: number) =>
    request<Cart>(`/api/cart/items/${dishId}`, {
      method: 'PUT',
      body: JSON.stringify({ quantity }),
    }),

  clearCart: () => request<Cart>('/api/cart', { method: 'DELETE' }),

  previewOrder: (address_id?: string) =>
    request<OrderPreview>('/api/cart/preview', {
      method: 'POST',
      body: JSON.stringify({ address_id: address_id || null }),
    }),

  // Orders
  listOrders: () => request<Order[]>('/api/orders'),

  placeOrder: (confirmation_id: string, confirm_high_value = false) =>
    request<Order>('/api/orders', {
      method: 'POST',
      body: JSON.stringify({ confirmation_id, confirm_high_value }),
    }),

  cancelOrder: (orderId: string) => request<Order>(`/api/orders/${orderId}/cancel`, { method: 'POST' }),

  advanceOrder: (orderId: string) => request<Order>(`/api/orders/${orderId}/advance`, { method: 'POST' }),

  // Chat
  chatHistory: () => request<ChatMessage[]>('/api/chat/history'),

  clearChatHistory: () => request<void>('/api/chat/history', { method: 'DELETE' }),

  async streamChat(
    message: string,
    handlers: {
      onTool?: (trace: ToolCallTrace) => void
      onToken?: (text: string) => void
      onCart?: (cart: Cart) => void
      onDone?: (payload: { reply: string; tool_calls: ToolCallTrace[]; cart: Cart }) => void
      onError?: (err: string) => void
    }
  ): Promise<void> {
    const token = getStoredToken()
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ message }),
    })

    if (!res.ok || !res.body) {
      let msg = `Chat request failed (${res.status})`
      try {
        const j = await res.json()
        if (j?.detail) msg = typeof j.detail === 'string' ? j.detail : j.detail.message || msg
      } catch {
        // ignore
      }
      handlers.onError?.(msg)
      return
    }

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const chunks = buffer.split('\n\n')
      buffer = chunks.pop() || ''

      for (const chunk of chunks) {
        const lines = chunk.split('\n')
        let eventType = 'message'
        let dataLine = ''
        for (const line of lines) {
          if (line.startsWith('event:')) eventType = line.slice(6).trim()
          else if (line.startsWith('data:')) dataLine += line.slice(5).trim()
        }
        if (!dataLine) continue
        try {
          const parsed = JSON.parse(dataLine)
          if (eventType === 'tool') handlers.onTool?.(parsed as ToolCallTrace)
          else if (eventType === 'token') handlers.onToken?.(parsed.text || '')
          else if (eventType === 'cart') handlers.onCart?.(parsed as Cart)
          else if (eventType === 'done') handlers.onDone?.(parsed)
          else if (eventType === 'error') handlers.onError?.(parsed.message || 'Agent error')
        } catch {
          // ignore malformed chunk
        }
      }
    }
  },
}

