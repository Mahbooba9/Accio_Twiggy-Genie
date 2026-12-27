import { ArrowRight, Bot, CheckCircle2, Lock, ShieldCheck, Sparkles, Terminal, UtensilsCrossed } from 'lucide-react'

interface LandingPageProps {
  onGetStarted: (mode: 'register' | 'login') => void
}

export function LandingPage({ onGetStarted }: LandingPageProps) {
  const samplePrompts = [
    '"Something spicy under ₹300 in 30 min, no peanuts, veg"',
    '"Light Jain lunch in Mumbai, gluten-free"',
    '"Make it two and swap the paneer for something milder"',
    '"Order 10 paneer biryanis for the office" → triggers ₹2,000 safeguard',
  ]

  const features = [
    {
      icon: <ShieldCheck className="h-5 w-5 text-emerald-600" />,
      bg: 'bg-emerald-50',
      title: 'Code-Enforced Guardrails',
      desc: 'Allergen blocking, veg/Jain/eggetarian checks, closed-restaurant rejects, and prompt-injection defense run strictly in backend Python.',
    },
    {
      icon: <Lock className="h-5 w-5 text-orange-600" />,
      bg: 'bg-orange-50',
      title: 'Two-Step Order Confirmation',
      desc: 'place_order never executes without a cryptographically random, user-bound, single-use confirmation_id minted by preview_order.',
    },
    {
      icon: <Terminal className="h-5 w-5 text-indigo-600" />,
      bg: 'bg-indigo-50',
      title: 'Real Remote MCP Server',
      desc: '8 typed tools served over Streamable HTTP at /mcp with JWT bearer auth — ready for Claude Desktop, Cursor, or MCP Inspector.',
    },
    {
      icon: <UtensilsCrossed className="h-5 w-5 text-amber-600" />,
      bg: 'bg-amber-50',
      title: '120 Restaurants · 3,000 Dishes',
      desc: 'Full India AI Open v1 catalog across 6 cities with distance-based ETA, live cart math, and a real-time order status simulator.',
    },
  ]

  return (
    <div className="min-h-screen bg-[#FFF9F2]">
      {/* Top Bar */}
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow-md shadow-orange-200">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-xl font-extrabold tracking-tight text-slate-900">
              Twiggy <span className="text-orange-600">Genie</span>
            </div>
            <div className="text-[11px] font-medium text-slate-500">India AI Open Round 2</div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => onGetStarted('login')}
            className="rounded-xl px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-orange-100/60"
          >
            Sign in
          </button>
          <button
            onClick={() => onGetStarted('register')}
            className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-800"
          >
            Get Started
          </button>
        </div>
      </header>

      {/* Hero */}
      <main className="mx-auto max-w-7xl px-6 pb-20 pt-8 lg:pt-14">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-orange-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-orange-700 shadow-xs">
              <Bot className="h-3.5 w-3.5" />
              Powered by Google Gemini & Model Context Protocol (MCP)
            </div>
            <h1 className="font-display text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl lg:leading-[1.08]">
              Order food from <span className="text-orange-600">any AI assistant</span>, safely every time.
            </h1>
            <p className="mt-5 max-w-2xl text-lg leading-relaxed text-slate-600">
              Meet Genie — an intelligent ordering agent backed by a real Streamable HTTP MCP server, strict
              dietary & allergen guardrails enforced in code, and single-use order confirmations across 120
              restaurants in 6 Indian cities.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <button
                onClick={() => onGetStarted('register')}
                className="inline-flex items-center gap-2 rounded-2xl bg-orange-600 px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-orange-200 transition hover:bg-orange-700 active:scale-[0.98]"
              >
                Launch Twiggy Genie
                <ArrowRight className="h-4 w-4" />
              </button>
              <button
                onClick={() => onGetStarted('login')}
                className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-6 py-3.5 text-sm font-bold text-slate-800 transition hover:border-orange-200 hover:bg-orange-50/40"
              >
                Sign in to Existing Account
              </button>
            </div>
            <div className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
              {['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'].map((city) => (
                <span key={city} className="inline-flex items-center gap-1">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                  {city}
                </span>
              ))}
            </div>
          </div>

          {/* Interactive Preview Card */}
          <div className="lg:col-span-5">
            <div className="overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-xl shadow-orange-100/60">
              <div className="flex items-center justify-between border-b border-slate-100 bg-slate-900 px-5 py-3 text-white">
                <div className="flex items-center gap-2 text-xs font-semibold">
                  <span className="h-2 w-2 rounded-full bg-emerald-400" />
                  Genie Live MCP Session
                </div>
                <span className="rounded-md bg-white/10 px-2 py-0.5 font-mono text-[10px] text-orange-200">
                  POST /mcp
                </span>
              </div>
              <div className="space-y-3 p-5">
                <div className="ml-auto max-w-[85%] rounded-2xl rounded-tr-sm bg-orange-600 px-4 py-2.5 text-sm text-white">
                  Order something spicy under ₹300, no peanuts, I’m vegetarian.
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <span className="rounded-full bg-indigo-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-indigo-700 ring-1 ring-indigo-100">
                    ✓ search_restaurants
                  </span>
                  <span className="rounded-full bg-indigo-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-indigo-700 ring-1 ring-indigo-100">
                    ✓ get_menu(R001)
                  </span>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-100">
                    ✓ add_to_cart(safe)
                  </span>
                </div>
                <div className="rounded-2xl rounded-tl-sm border border-slate-100 bg-slate-50 px-4 py-3 text-sm text-slate-700">
                  <p className="font-semibold text-slate-900">Ready to preview your order:</p>
                  <p className="mt-1 text-xs text-slate-600">
                    1× Spicy Veg Dish · ₹245 · 22 min ETA · <span className="text-emerald-700">No peanut, Veg verified</span>
                  </p>
                  <div className="mt-2.5 rounded-xl bg-white p-2.5 text-[11px] ring-1 ring-orange-100">
                    <span className="font-mono font-semibold text-orange-600">confirmation_id: cfm_8xK2...</span>
                    <div className="mt-0.5 text-slate-500">Waiting for your “Yes” before placing order.</div>
                  </div>
                </div>
                <div className="border-t border-slate-100 pt-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                    Try prompts like
                  </div>
                  <div className="mt-2 space-y-1.5">
                    {samplePrompts.map((p) => (
                      <div key={p} className="rounded-lg bg-orange-50/70 px-2.5 py-1.5 text-xs text-slate-700">
                        {p}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Features Grid */}
        <section className="mt-20 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((f) => (
            <div
              key={f.title}
              className="rounded-2xl border border-orange-100/80 bg-white p-5 shadow-xs transition hover:-translate-y-0.5 hover:shadow-md"
            >
              <div className={`mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl ${f.bg}`}>
                {f.icon}
              </div>
              <h3 className="font-display text-base font-bold text-slate-900">{f.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{f.desc}</p>
            </div>
          ))}
        </section>
      </main>
    </div>
  )
}

