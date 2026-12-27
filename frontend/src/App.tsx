import { useCallback, useEffect, useState } from 'react'
import { Loader2 } from 'lucide-react'
import { api } from './api'
import { AuthModal } from './components/AuthModal'
import { CartDrawer } from './components/CartDrawer'
import { ChatPanel } from './components/ChatPanel'
import { LandingPage } from './components/LandingPage'
import { MenuModal } from './components/MenuModal'
import { AppTab, Navbar } from './components/Navbar'
import { OrdersPanel } from './components/OrdersPanel'
import { ProfileModal } from './components/ProfileModal'
import { RestaurantList } from './components/RestaurantList'
import { AuthProvider, useAuth } from './context/AuthContext'
import type { Cart, Order, Restaurant } from './types'

const EMPTY_CART: Cart = {
  restaurant_id: null,
  restaurant_name: null,
  restaurant_is_open: null,
  items: [],
  item_count: 0,
  subtotal: 0,
  delivery_fee: 0,
  taxes: 0,
  total: 0,
  distance_km: null,
  eta_minutes: null,
  requires_high_value_reconfirm: false,
}

function DashboardApp() {
  const { user, loading, logout } = useAuth()
  const [authModal, setAuthModal] = useState<'login' | 'register' | null>(null)
  const [activeTab, setActiveTab] = useState<AppTab>('chat')
  const [cart, setCart] = useState<Cart>(EMPTY_CART)
  const [cartOpen, setCartOpen] = useState(false)
  const [profileOpen, setProfileOpen] = useState(false)
  const [selectedRestaurant, setSelectedRestaurant] = useState<Restaurant | null>(null)
  const [ordersRefresh, setOrdersRefresh] = useState(0)
  const [toast, setToast] = useState('')

  const loadCart = useCallback(async () => {
    if (!user) return
    try {
      const c = await api.getCart()
      setCart(c)
    } catch {
      // ignore
    }
  }, [user])

  useEffect(() => {
    loadCart()
  }, [loadCart])

  const handleOrderPlaced = (order: Order) => {
    setOrdersRefresh((n) => n + 1)
    setActiveTab('orders')
    setToast(`Order ${order.id} placed! Tracking live status now.`)
    setTimeout(() => setToast(''), 4000)
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FFF9F2]">
        <Loader2 className="h-8 w-8 animate-spin text-orange-600" />
      </div>
    )
  }

  if (!user) {
    return (
      <>
        <LandingPage onGetStarted={(mode) => setAuthModal(mode)} />
        {authModal && <AuthModal initialMode={authModal} onClose={() => setAuthModal(null)} />}
      </>
    )
  }

  return (
    <div className="min-h-screen bg-[#FFF9F2]">
      <Navbar
        user={user}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        cartCount={cart.item_count}
        onOpenCart={() => setCartOpen(true)}
        onOpenProfile={() => setProfileOpen(true)}
        onLogout={logout}
      />

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 rounded-2xl bg-emerald-600 px-5 py-3 text-sm font-bold text-white shadow-lg">
          {toast}
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {activeTab === 'chat' && (
          <ChatPanel
            user={user}
            cart={cart}
            onCartUpdated={setCart}
            onOpenCart={() => setCartOpen(true)}
          />
        )}
        {activeTab === 'restaurants' && (
          <RestaurantList
            defaultCity={user.default_city}
            onSelectRestaurant={(r) => setSelectedRestaurant(r)}
          />
        )}
        {activeTab === 'orders' && <OrdersPanel refreshSignal={ordersRefresh} />}
      </main>

      {selectedRestaurant && (
        <MenuModal
          restaurant={selectedRestaurant}
          onClose={() => setSelectedRestaurant(null)}
          onCartUpdated={(nextCart) => setCart(nextCart)}
        />
      )}

      <CartDrawer
        open={cartOpen}
        cart={cart}
        onClose={() => setCartOpen(false)}
        onCartUpdated={setCart}
        onOrderPlaced={handleOrderPlaced}
      />

      {profileOpen && (
        <ProfileModal
          onClose={() => setProfileOpen(false)}
          onProfileSaved={() => loadCart()}
        />
      )}
    </div>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <DashboardApp />
    </AuthProvider>
  )
}

