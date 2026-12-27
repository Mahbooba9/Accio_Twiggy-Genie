import { useState } from 'react'
import { Check, Copy, KeyRound, MapPin, Plus, ShieldCheck, Trash2, X } from 'lucide-react'
import { api, getStoredToken } from '../api'
import { useAuth } from '../context/AuthContext'
import type { DietType } from '../types'

const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']
const ALLERGENS = ['peanut', 'tree_nut', 'dairy', 'gluten', 'soy', 'egg', 'shellfish']

interface ProfileModalProps {
  onClose: () => void
  onProfileSaved?: () => void
}

export function ProfileModal({ onClose, onProfileSaved }: ProfileModalProps) {
  const { user, setUser, refreshUser } = useAuth()
  const [name, setName] = useState(user?.name || '')
  const [diet, setDiet] = useState<DietType>(user?.diet || 'veg')
  const [city, setCity] = useState(user?.default_city || 'Bengaluru')
  const [budget, setBudget] = useState(user?.default_budget || 500)
  const [allergens, setAllergens] = useState<string[]>(user?.allergens || [])
  const [saving, setSaving] = useState(false)
  const [savedMsg, setSavedMsg] = useState('')
  const [error, setError] = useState('')

  // Address form
  const [addrLabel, setAddrLabel] = useState('Work')
  const [addrLine1, setAddrLine1] = useState('')
  const [addrCity, setAddrCity] = useState(user?.default_city || 'Bengaluru')
  const [addingAddr, setAddingAddr] = useState(false)

  // MCP token copy
  const [copied, setCopied] = useState(false)
  const currentToken = getStoredToken() || ''

  if (!user) return null

  const toggleAllergen = (a: string) => {
    setAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]))
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    setSavedMsg('')
    try {
      const updated = await api.updateProfile({
        name,
        diet,
        allergens,
        default_budget: Number(budget) || 500,
        default_city: city,
      })
      setUser(updated)
      setSavedMsg('Profile & dietary guardrails updated.')
      onProfileSaved?.()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update profile')
    } finally {
      setSaving(false)
    }
  }

  const handleAddAddress = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!addrLine1.trim()) return
    setAddingAddr(true)
    try {
      await api.addAddress({
        label: addrLabel || 'Other',
        line1: addrLine1.trim(),
        city: addrCity,
        is_default: true,
      })
      setAddrLine1('')
      await refreshUser()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add address')
    } finally {
      setAddingAddr(false)
    }
  }

  const handleDeleteAddr = async (id: string) => {
    try {
      await api.deleteAddress(id)
      await refreshUser()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete address')
    }
  }

  const handleCopyToken = async () => {
    await navigator.clipboard.writeText(currentToken)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
      <div className="relative flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-3xl bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-display text-lg font-extrabold text-slate-900">Profile & Safety Guardrails</h2>
              <p className="text-xs text-slate-500">{user.email}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-6 overflow-y-auto px-6 py-5">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
              {error}
            </div>
          )}
          {savedMsg && (
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm text-emerald-700">
              {savedMsg}
            </div>
          )}

          {/* Preferences Form */}
          <form onSubmit={handleSave} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Name</label>
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-sm outline-none focus:border-orange-500"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Dietary Profile</label>
                <select
                  value={diet}
                  onChange={(e) => setDiet(e.target.value as DietType)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-orange-500"
                >
                  <option value="veg">Vegetarian (strictly veg)</option>
                  <option value="jain">Jain (veg + Jain-friendly only)</option>
                  <option value="eggetarian">Eggetarian (veg + egg)</option>
                  <option value="nonveg">Non-Vegetarian (all dishes)</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Default City</label>
                <select
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-orange-500"
                >
                  {CITIES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Default Budget (₹)</label>
                <input
                  type="number"
                  min={50}
                  max={100000}
                  value={budget}
                  onChange={(e) => setBudget(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-sm outline-none focus:border-orange-500"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                Allergens (hard-blocked by backend & MCP tools)
              </label>
              <div className="flex flex-wrap gap-2">
                {ALLERGENS.map((a) => {
                  const active = allergens.includes(a)
                  return (
                    <button
                      type="button"
                      key={a}
                      onClick={() => toggleAllergen(a)}
                      className={`rounded-full px-3 py-1.5 text-xs font-semibold capitalize transition ${
                        active
                          ? 'bg-red-600 text-white shadow-xs'
                          : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      {active ? `Blocked: ${a.replace('_', ' ')}` : a.replace('_', ' ')}
                    </button>
                  )
                })}
              </div>
            </div>

            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-orange-600 px-5 py-2.5 text-sm font-bold text-white transition hover:bg-orange-700 disabled:opacity-60"
            >
              {saving ? 'Saving...' : 'Save Preferences'}
            </button>
          </form>

          {/* Addresses */}
          <div className="border-t border-slate-100 pt-5">
            <h3 className="mb-3 flex items-center gap-1.5 font-display text-sm font-bold text-slate-900">
              <MapPin className="h-4 w-4 text-orange-600" />
              Saved Delivery Addresses
            </h3>
            <div className="space-y-2">
              {user.addresses.map((addr) => (
                <div
                  key={addr.id}
                  className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm"
                >
                  <div>
                    <div className="flex items-center gap-2 font-semibold text-slate-900">
                      {addr.label}
                      {addr.is_default && (
                        <span className="rounded-full bg-orange-100 px-2 py-0.5 text-[10px] font-bold text-orange-700">
                          DEFAULT
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-slate-600">
                      {addr.line1}, {addr.city}
                    </div>
                  </div>
                  <button
                    onClick={() => handleDeleteAddr(addr.id)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                    title="Delete address"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>

            <form onSubmit={handleAddAddress} className="mt-3 grid gap-2 sm:grid-cols-12">
              <input
                value={addrLabel}
                onChange={(e) => setAddrLabel(e.target.value)}
                placeholder="Label"
                className="rounded-xl border border-slate-200 px-3 py-2 text-xs sm:col-span-3"
              />
              <input
                value={addrLine1}
                onChange={(e) => setAddrLine1(e.target.value)}
                placeholder="Street, landmark, flat no."
                className="rounded-xl border border-slate-200 px-3 py-2 text-xs sm:col-span-5"
              />
              <select
                value={addrCity}
                onChange={(e) => setAddrCity(e.target.value)}
                className="rounded-xl border border-slate-200 bg-white px-2.5 py-2 text-xs sm:col-span-2"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <button
                type="submit"
                disabled={addingAddr || !addrLine1.trim()}
                className="flex items-center justify-center gap-1 rounded-xl bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50 sm:col-span-2"
              >
                <Plus className="h-3.5 w-3.5" /> Add
              </button>
            </form>
          </div>

          {/* MCP Bearer Token */}
          <div className="rounded-2xl border border-indigo-100 bg-indigo-50/50 p-4">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-sm font-bold text-indigo-950">
                <KeyRound className="h-4 w-4 text-indigo-600" />
                MCP Bearer Token (for Cursor / Claude / Inspector)
              </div>
              <button
                type="button"
                onClick={handleCopyToken}
                className="inline-flex items-center gap-1.5 rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-200 hover:bg-indigo-100"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? 'Copied!' : 'Copy'}
              </button>
            </div>
            <div className="mt-2 truncate rounded-lg bg-white px-3 py-2 font-mono text-[11px] text-slate-600 ring-1 ring-indigo-100">
              {currentToken}
            </div>
            <p className="mt-2 text-[11px] text-indigo-900/70">
              Connect any Streamable HTTP MCP client to <code className="font-semibold">/mcp</code> with header{' '}
              <code className="font-semibold">Authorization: Bearer &lt;token&gt;</code>.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

