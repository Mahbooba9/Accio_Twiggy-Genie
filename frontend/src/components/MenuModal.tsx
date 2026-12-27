import { useEffect, useState } from 'react'
import { AlertTriangle, Clock, Flame, Plus, ShieldCheck, Star, X } from 'lucide-react'
import { api } from '../api'
import type { Cart, Dish, MenuResponse, Restaurant } from '../types'

interface MenuModalProps {
  restaurant: Restaurant
  onClose: () => void
  onCartUpdated: (cart: Cart) => void
}

export function MenuModal({ restaurant, onClose, onCartUpdated }: MenuModalProps) {
  const [menu, setMenu] = useState<MenuResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [hideUnsafe, setHideUnsafe] = useState(false)
  const [vegOnly, setVegOnly] = useState(false)
  const [jainOnly, setJainOnly] = useState(false)
  const [error, setError] = useState('')
  const [addingId, setAddingId] = useState<string | null>(null)
  const [successMsg, setSuccessMsg] = useState('')

  useEffect(() => {
    setLoading(true)
    setError('')
    api
      .getMenu(restaurant.id, {
        veg_only: vegOnly || undefined,
        jain_only: jainOnly || undefined,
        exclude_unsafe: hideUnsafe,
      })
      .then(setMenu)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load menu'))
      .finally(() => setLoading(false))
  }, [restaurant.id, vegOnly, jainOnly, hideUnsafe])

  const handleAdd = async (dish: Dish) => {
    setAddingId(dish.id)
    setError('')
    setSuccessMsg('')
    try {
      const updated = await api.addToCart(dish.id, 1, false)
      onCartUpdated(updated)
      setSuccessMsg(`Added ${dish.name} to cart.`)
      setTimeout(() => setSuccessMsg(''), 2000)
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Could not add dish'
      if (message.toLowerCase().includes('currently has items from')) {
        if (window.confirm(`${message}\n\nReplace your existing cart with items from ${restaurant.name}?`)) {
          try {
            const replaced = await api.addToCart(dish.id, 1, true)
            onCartUpdated(replaced)
            setSuccessMsg(`Replaced cart and added ${dish.name}.`)
          } catch (e2) {
            setError(e2 instanceof Error ? e2.message : 'Could not replace cart')
          }
        }
      } else {
        setError(message)
      }
    } finally {
      setAddingId(null)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-3 backdrop-blur-xs sm:p-6">
      <div className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-3xl bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-slate-100 bg-orange-50/50 px-6 py-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-display text-xl font-extrabold text-slate-900">{restaurant.name}</h2>
              <span className="font-mono text-xs text-slate-400">{restaurant.id}</span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                  restaurant.is_open ? 'bg-emerald-100 text-emerald-800' : 'bg-red-100 text-red-800'
                }`}
              >
                {restaurant.is_open ? 'OPEN' : 'CLOSED'}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-600">
              {restaurant.cuisine} · {restaurant.city} · Hours: {restaurant.open_hours} · ETA{' '}
              {restaurant.estimated_eta_minutes ?? '--'} min ({restaurant.distance_km ?? '--'} km)
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                onClick={() => setHideUnsafe((v) => !v)}
                className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold transition ${
                  hideUnsafe ? 'bg-emerald-600 text-white' : 'bg-white text-slate-700 ring-1 ring-slate-200'
                }`}
              >
                <ShieldCheck className="h-3.5 w-3.5" /> Safe For My Profile Only
              </button>
              <button
                onClick={() => setVegOnly((v) => !v)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                  vegOnly ? 'bg-emerald-600 text-white' : 'bg-white text-slate-700 ring-1 ring-slate-200'
                }`}
              >
                Veg Only
              </button>
              <button
                onClick={() => setJainOnly((v) => !v)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                  jainOnly ? 'bg-amber-600 text-white' : 'bg-white text-slate-700 ring-1 ring-slate-200'
                }`}
              >
                Jain Friendly
              </button>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-xl p-1.5 text-slate-400 transition hover:bg-white hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {(error || successMsg || !restaurant.is_open) && (
          <div className="space-y-2 border-b border-slate-100 px-6 py-2.5">
            {!restaurant.is_open && (
              <div className="flex items-center gap-2 rounded-xl bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                This restaurant is currently closed. Backend guardrails block ordering from it.
              </div>
            )}
            {error && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700">
                {error}
              </div>
            )}
            {successMsg && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-700">
                {successMsg}
              </div>
            )}
          </div>
        )}

        {/* Dishes */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <div className="grid gap-3 sm:grid-cols-2">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="h-28 animate-pulse rounded-2xl bg-slate-100" />
              ))}
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {(menu?.dishes || []).map((dish) => {
                const blocked = !dish.is_safe_for_user || !restaurant.is_open
                return (
                  <div
                    key={dish.id}
                    className={`flex flex-col justify-between rounded-2xl border p-4 transition ${
                      blocked
                        ? 'border-red-100 bg-red-50/30'
                        : 'border-slate-200/80 bg-white hover:border-orange-200 hover:shadow-xs'
                    }`}
                  >
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span
                              className={`h-2.5 w-2.5 rounded-sm border ${
                                dish.veg_type === 'veg'
                                  ? 'border-emerald-600 bg-emerald-500'
                                  : dish.veg_type === 'egg'
                                    ? 'border-amber-600 bg-amber-400'
                                    : 'border-red-600 bg-red-500'
                              }`}
                              title={dish.veg_type}
                            />
                            <h4 className="text-sm font-bold text-slate-900">{dish.name}</h4>
                            <span className="font-mono text-[10px] text-slate-400">{dish.id}</span>
                          </div>
                          <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                            <span className="font-bold text-slate-800">₹{dish.price}</span>
                            <span className="inline-flex items-center gap-0.5">
                              <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
                              {dish.rating.toFixed(1)}
                            </span>
                            <span className="inline-flex items-center gap-0.5">
                              <Clock className="h-3 w-3" />
                              {dish.prep_minutes}m prep
                            </span>
                            {dish.spice_level > 0 && (
                              <span className="inline-flex items-center gap-0.5 text-orange-600">
                                <Flame className="h-3 w-3" />
                                Spice {dish.spice_level}/5
                              </span>
                            )}
                          </div>
                        </div>
                        <button
                          onClick={() => handleAdd(dish)}
                          disabled={addingId === dish.id}
                          className={`inline-flex shrink-0 items-center gap-1 rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                            blocked
                              ? 'bg-slate-200 text-slate-600 hover:bg-red-100 hover:text-red-700'
                              : 'bg-orange-600 text-white hover:bg-orange-700'
                          }`}
                          title={
                            blocked
                              ? 'Blocked by guardrail — click to verify backend rejection'
                              : 'Add to cart'
                          }
                        >
                          <Plus className="h-3.5 w-3.5" />
                          {addingId === dish.id ? '...' : 'Add'}
                        </button>
                      </div>

                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {dish.jain_friendly && (
                          <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700 ring-1 ring-amber-200">
                            Jain-friendly
                          </span>
                        )}
                        {dish.allergens.map((a) => (
                          <span
                            key={a}
                            className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium capitalize text-slate-600"
                          >
                            Contains {a.replace('_', ' ')}
                          </span>
                        ))}
                      </div>

                      {!dish.is_safe_for_user && (
                        <div className="mt-2 rounded-lg bg-red-50 px-2.5 py-1.5 text-[11px] font-medium text-red-700">
                          {dish.safety_reasons[0]}
                        </div>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

