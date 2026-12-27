import { useState } from 'react'
import { AlertTriangle, CheckCircle2, Clock, Minus, Plus, ShieldCheck, ShoppingBag, Trash2, X } from 'lucide-react'
import { api } from '../api'
import type { Cart, Order, OrderPreview } from '../types'

interface CartDrawerProps {
  open: boolean
  cart: Cart
  onClose: () => void
  onCartUpdated: (cart: Cart) => void
  onOrderPlaced: (order: Order) => void
}

export function CartDrawer({ open, cart, onClose, onCartUpdated, onOrderPlaced }: CartDrawerProps) {
  const [preview, setPreview] = useState<OrderPreview | null>(null)
  const [highValueConfirmed, setHighValueConfirmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (!open) return null

  const handleQty = async (dishId: string, nextQty: number) => {
    setError('')
    setPreview(null)
    setHighValueConfirmed(false)
    try {
      const updated = await api.updateCartItem(dishId, nextQty)
      onCartUpdated(updated)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update quantity')
    }
  }

  const handleClear = async () => {
    setError('')
    setPreview(null)
    setHighValueConfirmed(false)
    const updated = await api.clearCart()
    onCartUpdated(updated)
  }

  const handlePreview = async () => {
    setBusy(true)
    setError('')
    setHighValueConfirmed(false)
    try {
      const p = await api.previewOrder()
      setPreview(p)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to preview order')
    } finally {
      setBusy(false)
    }
  }

  const handlePlaceOrder = async () => {
    if (!preview) return
    setBusy(true)
    setError('')
    try {
      const order = await api.placeOrder(
        preview.confirmation_id,
        preview.requires_high_value_reconfirm ? highValueConfirmed : false
      )
      setPreview(null)
      setHighValueConfirmed(false)
      const freshCart = await api.getCart()
      onCartUpdated(freshCart)
      onOrderPlaced(order)
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Order failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs">
      <div className="flex h-full w-full max-w-md flex-col bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <ShoppingBag className="h-5 w-5 text-orange-600" />
            <div>
              <h2 className="font-display text-base font-extrabold text-slate-900">Your Live Cart</h2>
              {cart.restaurant_name && (
                <p className="text-xs text-slate-500">{cart.restaurant_name}</p>
              )}
            </div>
          </div>
          <div className="flex items-center gap-1">
            {cart.items.length > 0 && (
              <button
                onClick={handleClear}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                title="Clear cart"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            )}
            <button
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          {cart.items.length === 0 ? (
            <div className="py-16 text-center">
              <ShoppingBag className="mx-auto h-10 w-10 text-orange-200" />
              <p className="mt-3 font-semibold text-slate-700">Your cart is empty</p>
              <p className="mt-1 text-xs text-slate-500">Ask Genie or browse restaurants to add dishes.</p>
            </div>
          ) : (
            <>
              <div className="space-y-2.5">
                {cart.items.map((item) => (
                  <div
                    key={item.dish_id}
                    className="flex items-center justify-between gap-3 rounded-2xl border border-slate-100 bg-slate-50/70 p-3"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-sm font-bold text-slate-900">{item.dish_name}</div>
                      <div className="text-xs text-slate-500">
                        ₹{item.unit_price} each · <span className="font-mono text-[10px]">{item.dish_id}</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 rounded-xl bg-white p-1 ring-1 ring-slate-200">
                      <button
                        onClick={() => handleQty(item.dish_id, item.quantity - 1)}
                        className="flex h-6 w-6 items-center justify-center rounded-lg text-slate-600 hover:bg-orange-50 hover:text-orange-600"
                      >
                        <Minus className="h-3.5 w-3.5" />
                      </button>
                      <span className="min-w-5 text-center text-xs font-bold">{item.quantity}</span>
                      <button
                        onClick={() => handleQty(item.dish_id, item.quantity + 1)}
                        className="flex h-6 w-6 items-center justify-center rounded-lg text-slate-600 hover:bg-orange-50 hover:text-orange-600"
                      >
                        <Plus className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <div className="w-14 text-right text-sm font-bold text-slate-900">
                      ₹{item.line_total}
                    </div>
                  </div>
                ))}
              </div>

              {/* Totals */}
              <div className="space-y-1.5 rounded-2xl border border-orange-100 bg-orange-50/40 p-4 text-sm">
                <div className="flex justify-between text-slate-600">
                  <span>Subtotal</span>
                  <span>₹{cart.subtotal}</span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>Delivery fee</span>
                  <span>₹{cart.delivery_fee}</span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>GST (5%)</span>
                  <span>₹{cart.taxes}</span>
                </div>
                <div className="flex justify-between border-t border-orange-100 pt-2 text-base font-extrabold text-slate-900">
                  <span>Total</span>
                  <span>₹{cart.total}</span>
                </div>
                <div className="flex items-center gap-1.5 pt-1 text-xs text-slate-500">
                  <Clock className="h-3.5 w-3.5 text-orange-500" />
                  Estimated delivery in {cart.eta_minutes ?? '--'} min ({cart.distance_km ?? '--'} km)
                </div>
              </div>

              {cart.requires_high_value_reconfirm && !preview && (
                <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>
                    Order exceeds ₹2,000. You will be asked to explicitly reconfirm before the order can be
                    placed.
                  </span>
                </div>
              )}

              {/* Preview Card */}
              {preview && (
                <div className="space-y-3 rounded-2xl border-2 border-emerald-200 bg-emerald-50/50 p-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-emerald-800">
                    <ShieldCheck className="h-4 w-4" />
                    Order Preview Verified (Single-Use Token)
                  </div>
                  <div className="text-xs text-slate-700">
                    <div>
                      <span className="font-semibold">Deliver to:</span> {preview.delivery_address}
                    </div>
                    <div className="mt-1 font-mono text-[10px] text-emerald-700">
                      confirmation_id: {preview.confirmation_id}
                    </div>
                  </div>
                  {preview.requires_high_value_reconfirm && (
                    <label className="flex cursor-pointer items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 p-2.5 text-xs font-semibold text-amber-900">
                      <input
                        type="checkbox"
                        checked={highValueConfirmed}
                        onChange={(e) => setHighValueConfirmed(e.target.checked)}
                        className="mt-0.5 accent-amber-600"
                      />
                      <span>
                        I explicitly reconfirm placing this high-value order of ₹{preview.total} (above ₹
                        {preview.high_value_threshold}).
                      </span>
                    </label>
                  )}
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer */}
        {cart.items.length > 0 && (
          <div className="border-t border-slate-100 p-5">
            {!preview ? (
              <button
                onClick={handlePreview}
                disabled={busy}
                className="w-full rounded-2xl bg-slate-900 py-3.5 text-sm font-bold text-white transition hover:bg-slate-800 disabled:opacity-60"
              >
                {busy ? 'Generating Confirmation...' : `Preview Order · ₹${cart.total}`}
              </button>
            ) : (
              <button
                onClick={handlePlaceOrder}
                disabled={busy || (preview.requires_high_value_reconfirm && !highValueConfirmed)}
                className="flex w-full items-center justify-center gap-2 rounded-2xl bg-emerald-600 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-emerald-700 disabled:opacity-50"
              >
                <CheckCircle2 className="h-4 w-4" />
                {busy ? 'Placing Order...' : `Confirm & Place Order · ₹${preview.total}`}
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

