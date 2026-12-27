import { useEffect, useState } from 'react'
import { CheckCircle2, Clock, FastForward, RefreshCw, Truck, XCircle } from 'lucide-react'
import { api } from '../api'
import type { Order } from '../types'

const STEPS: Order['status'][] = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED']

interface OrdersPanelProps {
  refreshSignal: number
}

export function OrdersPanel({ refreshSignal }: OrdersPanelProps) {
  const [orders, setOrders] = useState<Order[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState<string | null>(null)

  const fetchOrders = async () => {
    try {
      const list = await api.listOrders()
      setOrders(list)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load orders')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchOrders()
    const timer = setInterval(fetchOrders, 8000)
    return () => clearInterval(timer)
  }, [refreshSignal])

  const handleAdvance = async (orderId: string) => {
    setBusyId(orderId)
    setError('')
    try {
      const updated = await api.advanceOrder(orderId)
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Cannot advance order')
    } finally {
      setBusyId(null)
    }
  }

  const handleCancel = async (orderId: string) => {
    setBusyId(orderId)
    setError('')
    try {
      const updated = await api.cancelOrder(orderId)
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Cannot cancel order')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-xl font-extrabold text-slate-900">Your Orders & Live Tracking</h2>
          <p className="text-xs text-slate-500">
            Lifecycle simulator auto-advances every 20s, or click “Advance” to demo each stage immediately.
          </p>
        </div>
        <button
          onClick={fetchOrders}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">{error}</div>
      )}

      {loading ? (
        <div className="h-40 animate-pulse rounded-3xl bg-orange-100/50" />
      ) : orders.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-orange-200 bg-white py-16 text-center">
          <Truck className="mx-auto h-10 w-10 text-orange-300" />
          <p className="mt-3 font-semibold text-slate-700">No orders yet</p>
          <p className="mt-1 text-xs text-slate-500">Place your first order through Genie AI or Discover!</p>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((order) => {
            const currentIdx = STEPS.indexOf(order.status)
            const cancelled = order.status === 'CANCELLED'
            const delivered = order.status === 'DELIVERED'
            const canCancel = order.status === 'PLACED' || order.status === 'ACCEPTED'

            return (
              <div
                key={order.id}
                className="overflow-hidden rounded-3xl border border-orange-100 bg-white p-5 shadow-xs"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-slate-500">{order.id}</span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                          cancelled
                            ? 'bg-red-100 text-red-700'
                            : delivered
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-orange-100 text-orange-800'
                        }`}
                      >
                        {order.status.replace(/_/g, ' ')}
                      </span>
                    </div>
                    <h3 className="mt-1 font-display text-lg font-extrabold text-slate-900">
                      {order.restaurant_name}
                    </h3>
                    <p className="text-xs text-slate-500">
                      {order.delivery_address_text} · ETA {order.eta_minutes} min
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    {!cancelled && !delivered && (
                      <button
                        onClick={() => handleAdvance(order.id)}
                        disabled={busyId === order.id}
                        className="inline-flex items-center gap-1 rounded-xl bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                      >
                        <FastForward className="h-3.5 w-3.5" /> Advance
                      </button>
                    )}
                    {canCancel && (
                      <button
                        onClick={() => handleCancel(order.id)}
                        disabled={busyId === order.id}
                        className="inline-flex items-center gap-1 rounded-xl border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-50"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Cancel
                      </button>
                    )}
                  </div>
                </div>

                {/* Progress Stepper */}
                {!cancelled && (
                  <div className="mt-5 grid grid-cols-5 gap-2">
                    {STEPS.map((step, idx) => {
                      const done = currentIdx >= idx
                      return (
                        <div key={step} className="space-y-1.5 text-center">
                          <div
                            className={`mx-auto flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold transition ${
                              done ? 'bg-emerald-600 text-white' : 'bg-slate-100 text-slate-400'
                            }`}
                          >
                            {done ? <CheckCircle2 className="h-4 w-4" /> : idx + 1}
                          </div>
                          <div
                            className={`text-[10px] font-semibold leading-tight ${
                              done ? 'text-emerald-700' : 'text-slate-400'
                            }`}
                          >
                            {step.replace(/_/g, ' ')}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}

                {/* Items */}
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs">
                  <div className="flex flex-wrap gap-2">
                    {order.items.map((item) => (
                      <span
                        key={item.dish_id}
                        className="rounded-lg bg-slate-50 px-2.5 py-1 font-medium text-slate-700 ring-1 ring-slate-200/70"
                      >
                        {item.quantity}× {item.dish_name}
                      </span>
                    ))}
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="inline-flex items-center gap-1 text-slate-400">
                      <Clock className="h-3.5 w-3.5" />
                      {new Date(order.created_at + 'Z').toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                    <span className="text-sm font-extrabold text-slate-900">₹{order.total}</span>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

