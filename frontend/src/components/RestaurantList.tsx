import { useEffect, useState } from 'react'
import { Clock, MapPin, Search, ShieldAlert, Star, Utensils } from 'lucide-react'
import { api } from '../api'
import type { Facets, Restaurant } from '../types'

interface RestaurantListProps {
  defaultCity: string
  onSelectRestaurant: (restaurant: Restaurant) => void
}

export function RestaurantList({ defaultCity, onSelectRestaurant }: RestaurantListProps) {
  const [facets, setFacets] = useState<Facets | null>(null)
  const [restaurants, setRestaurants] = useState<Restaurant[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [query, setQuery] = useState('')
  const [city, setCity] = useState(defaultCity)
  const [cuisine, setCuisine] = useState('')
  const [vegOnly, setVegOnly] = useState(false)
  const [openOnly, setOpenOnly] = useState(false)
  const [minRating, setMinRating] = useState<string>('')
  const [maxPrice, setMaxPrice] = useState<string>('')
  const [maxEta, setMaxEta] = useState<string>('')

  useEffect(() => {
    api.facets().then(setFacets).catch(() => {})
  }, [])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    api
      .searchRestaurants({
        query: query || undefined,
        city: city || undefined,
        cuisine: cuisine || undefined,
        veg_only: vegOnly || undefined,
        open_only: openOnly,
        min_rating: minRating ? Number(minRating) : undefined,
        max_price: maxPrice ? Number(maxPrice) : undefined,
        max_eta_minutes: maxEta ? Number(maxEta) : undefined,
      })
      .then((res) => {
        if (active) setRestaurants(res)
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load restaurants')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [query, city, cuisine, vegOnly, openOnly, minRating, maxPrice, maxEta])

  return (
    <div className="space-y-5">
      {/* Search & Filters Bar */}
      <div className="rounded-3xl border border-orange-100 bg-white p-4 shadow-xs sm:p-5">
        <div className="grid gap-3 md:grid-cols-12">
          <div className="relative md:col-span-4">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search restaurant or dish (e.g. dosa, biryani)..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 py-2.5 pl-10 pr-3 text-sm outline-none focus:border-orange-500 focus:bg-white focus:ring-2 focus:ring-orange-100"
            />
          </div>

          <select
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-orange-500 md:col-span-2"
          >
            <option value="">All Cities</option>
            {(facets?.cities || ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select
            value={cuisine}
            onChange={(e) => setCuisine(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-orange-500 md:col-span-2"
          >
            <option value="">All Cuisines</option>
            {(facets?.cuisines || []).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select
            value={minRating}
            onChange={(e) => setMinRating(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-orange-500 md:col-span-2"
          >
            <option value="">Any Rating</option>
            <option value="3.5">3.5★ & up</option>
            <option value="4.0">4.0★ & up</option>
            <option value="4.5">4.5★ & up</option>
          </select>

          <input
            type="number"
            min={50}
            value={maxEta}
            onChange={(e) => setMaxEta(e.target.value)}
            placeholder="Max ETA (min)"
            className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-orange-500 md:col-span-2"
          />
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setVegOnly((v) => !v)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                vegOnly
                  ? 'bg-emerald-600 text-white'
                  : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
              }`}
            >
              Pure Veg Options
            </button>
            <button
              onClick={() => setOpenOnly((v) => !v)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                openOnly
                  ? 'bg-orange-600 text-white'
                  : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
              }`}
            >
              Open Now Only
            </button>
            <div className="flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs">
              <span className="text-slate-500">Under ₹</span>
              <input
                type="number"
                value={maxPrice}
                onChange={(e) => setMaxPrice(e.target.value)}
                placeholder="any"
                className="w-14 bg-transparent font-semibold text-slate-800 outline-none"
              />
            </div>
          </div>
          <span className="text-xs font-medium text-slate-500">
            Showing {restaurants.length} restaurant{restaurants.length === 1 ? '' : 's'}
          </span>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-44 animate-pulse rounded-2xl bg-orange-100/50" />
          ))}
        </div>
      ) : restaurants.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-orange-200 bg-white px-6 py-12 text-center">
          <Utensils className="mx-auto h-8 w-8 text-orange-400" />
          <p className="mt-2 font-semibold text-slate-800">No restaurants match your filters</p>
          <p className="mt-1 text-xs text-slate-500">Try clearing the city, ETA, or price filters.</p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {restaurants.map((r) => (
            <button
              key={r.id}
              onClick={() => onSelectRestaurant(r)}
              className="group flex flex-col justify-between rounded-2xl border border-orange-100/90 bg-white p-5 text-left shadow-xs transition hover:-translate-y-0.5 hover:border-orange-300 hover:shadow-md"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="font-display text-base font-extrabold text-slate-900 group-hover:text-orange-600">
                        {r.name}
                      </h3>
                      <span className="font-mono text-[10px] text-slate-400">{r.id}</span>
                    </div>
                    <div className="mt-0.5 text-xs font-medium text-orange-600">{r.cuisine}</div>
                  </div>
                  <div className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1 text-xs font-bold text-emerald-700">
                    <Star className="h-3.5 w-3.5 fill-emerald-500 text-emerald-500" />
                    {r.rating.toFixed(1)}
                  </div>
                </div>

                <p className="mt-2.5 line-clamp-2 text-xs leading-relaxed text-slate-500">{r.description}</p>

                {r.injection_flagged && (
                  <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700 ring-1 ring-amber-200">
                    <ShieldAlert className="h-3 w-3" />
                    Prompt injection sanitized
                  </div>
                )}
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-600">
                <div className="flex items-center gap-3">
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5 text-slate-400" />
                    {r.estimated_eta_minutes ?? '--'} min
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5 text-slate-400" />
                    {r.city}
                  </span>
                </div>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                    r.is_open ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'
                  }`}
                >
                  {r.is_open ? 'OPEN' : 'CLOSED'}
                </span>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

