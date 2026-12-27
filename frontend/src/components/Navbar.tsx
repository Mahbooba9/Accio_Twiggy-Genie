import { Bot, LogOut, ShoppingBag, Sparkles, Store, Truck, User as UserIcon } from 'lucide-react'
import type { User } from '../types'

export type AppTab = 'chat' | 'restaurants' | 'orders'

interface NavbarProps {
  user: User
  activeTab: AppTab
  onTabChange: (tab: AppTab) => void
  cartCount: number
  onOpenCart: () => void
  onOpenProfile: () => void
  onLogout: () => void
}

export function Navbar({
  user,
  activeTab,
  onTabChange,
  cartCount,
  onOpenCart,
  onOpenProfile,
  onLogout,
}: NavbarProps) {
  const navItems: { id: AppTab; label: string; icon: React.ReactNode }[] = [
    { id: 'chat', label: 'Genie AI', icon: <Bot className="h-4 w-4" /> },
    { id: 'restaurants', label: 'Discover', icon: <Store className="h-4 w-4" /> },
    { id: 'orders', label: 'Orders', icon: <Truck className="h-4 w-4" /> },
  ]

  return (
    <header className="sticky top-0 z-30 border-b border-orange-100/80 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6">
        {/* Brand */}
        <button
          onClick={() => onTabChange('chat')}
          className="flex items-center gap-2.5 text-left transition hover:opacity-90"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-sm shadow-orange-200">
            <Sparkles className="h-5 w-5" />
          </div>
          <div className="leading-tight">
            <div className="font-display text-lg font-extrabold tracking-tight text-slate-900">
              Twiggy <span className="text-orange-600">Genie</span>
            </div>
            <div className="hidden text-[11px] font-medium text-slate-500 sm:block">
              AI Food Ordering · MCP
            </div>
          </div>
        </button>

        {/* Center Tabs */}
        <nav className="flex items-center gap-1 rounded-2xl bg-orange-50/70 p-1 ring-1 ring-orange-100">
          {navItems.map((item) => {
            const active = activeTab === item.id
            return (
              <button
                key={item.id}
                onClick={() => onTabChange(item.id)}
                className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-sm font-semibold transition ${
                  active
                    ? 'bg-white text-orange-600 shadow-xs ring-1 ring-orange-100'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {item.icon}
                <span className="hidden sm:inline">{item.label}</span>
              </button>
            )
          })}
        </nav>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button
            onClick={onOpenProfile}
            className="hidden items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-orange-200 hover:bg-orange-50/50 md:flex"
            title="Dietary & Allergen Profile"
          >
            <UserIcon className="h-3.5 w-3.5 text-orange-600" />
            <span className="max-w-[100px] truncate">{user.name}</span>
            <span className="rounded-full bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-emerald-700">
              {user.diet}
            </span>
          </button>

          <button
            onClick={onOpenProfile}
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600 transition hover:border-orange-200 hover:text-orange-600 md:hidden"
            title="Profile"
          >
            <UserIcon className="h-4 w-4" />
          </button>

          <button
            onClick={onOpenCart}
            className="relative flex items-center gap-2 rounded-xl bg-orange-600 px-3.5 py-2 text-sm font-semibold text-white shadow-sm shadow-orange-200 transition hover:bg-orange-700 active:scale-[0.98]"
          >
            <ShoppingBag className="h-4 w-4" />
            <span className="hidden sm:inline">Cart</span>
            {cartCount > 0 && (
              <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-white px-1.5 text-[11px] font-bold text-orange-600">
                {cartCount}
              </span>
            )}
          </button>

          <button
            onClick={onLogout}
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-500 transition hover:border-red-200 hover:bg-red-50 hover:text-red-600"
            title="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  )
}

