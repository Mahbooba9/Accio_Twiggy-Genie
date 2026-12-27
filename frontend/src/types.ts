export type DietType = 'veg' | 'jain' | 'eggetarian' | 'nonveg'

export interface Address {
  id: string
  label: string
  line1: string
  city: string
  lat: number
  lng: number
  is_default: boolean
}

export interface User {
  id: string
  email: string
  name: string
  diet: DietType
  allergens: string[]
  default_budget: number
  default_city: string
  is_eval_user: boolean
  created_at: string
  addresses: Address[]
}

export interface AuthResponse {
  token: string
  user: User
}

export interface Restaurant {
  id: string
  name: string
  city: string
  cuisine: string
  description: string
  lat: number
  lng: number
  rating: number
  open_hours: string
  is_open: boolean
  price_band: number
  distance_km: number | null
  estimated_eta_minutes: number | null
  avg_prep_minutes: number | null
  injection_flagged: boolean
}

export interface Dish {
  id: string
  restaurant_id: string
  name: string
  veg_type: 'veg' | 'egg' | 'nonveg'
  jain_friendly: boolean
  spice_level: number
  allergens: string[]
  price: number
  prep_minutes: number
  rating: number
  is_available: boolean
  eta_minutes: number | null
  is_safe_for_user: boolean
  safety_reasons: string[]
}

export interface MenuResponse {
  restaurant: Restaurant
  dishes: Dish[]
  total_dishes: number
}

export interface CartItem {
  dish_id: string
  dish_name: string
  restaurant_id: string
  restaurant_name: string
  veg_type: string
  jain_friendly: boolean
  spice_level: number
  allergens: string[]
  unit_price: number
  quantity: number
  line_total: number
  prep_minutes: number
}

export interface Cart {
  restaurant_id: string | null
  restaurant_name: string | null
  restaurant_is_open: boolean | null
  items: CartItem[]
  item_count: number
  subtotal: number
  delivery_fee: number
  taxes: number
  total: number
  distance_km: number | null
  eta_minutes: number | null
  requires_high_value_reconfirm: boolean
}

export interface OrderPreview {
  confirmation_id: string
  expires_at: string
  restaurant_id: string
  restaurant_name: string
  delivery_address: string
  items: CartItem[]
  subtotal: number
  delivery_fee: number
  taxes: number
  total: number
  distance_km: number
  eta_minutes: number
  requires_high_value_reconfirm: boolean
  high_value_threshold: number
  message: string
}

export interface OrderItem {
  dish_id: string
  dish_name: string
  unit_price: number
  quantity: number
  line_total: number
}

export interface Order {
  id: string
  restaurant_id: string
  restaurant_name: string
  delivery_address_text: string
  status: 'PLACED' | 'ACCEPTED' | 'PREPARING' | 'OUT_FOR_DELIVERY' | 'DELIVERED' | 'CANCELLED'
  subtotal: number
  delivery_fee: number
  taxes: number
  total: number
  eta_minutes: number
  created_at: string
  updated_at: string
  items: OrderItem[]
}

export interface ToolCallTrace {
  name: string
  arguments: Record<string, unknown>
  result_summary: string
  ok: boolean
  duration_ms: number
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  tool_calls: ToolCallTrace[]
  created_at: string
}

export interface Facets {
  cities: string[]
  cuisines: string[]
  allergens: string[]
  diets: DietType[]
}

