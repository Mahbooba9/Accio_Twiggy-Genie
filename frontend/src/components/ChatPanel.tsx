import { useEffect, useRef, useState } from 'react'
import {
  Bot,
  CheckCircle2,
  Loader2,
  Mic,
  MicOff,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wrench,
  XCircle,
} from 'lucide-react'
import { api } from '../api'
import type { Cart, ChatMessage, ToolCallTrace, User } from '../types'

interface ChatPanelProps {
  user: User
  cart: Cart
  onCartUpdated: (cart: Cart) => void
  onOpenCart: () => void
}

const SUGGESTIONS = [
  'Order something spicy under ₹300 that arrives quickly',
  'Show me high-rated restaurants open right now',
  'Add a Jain-friendly light lunch option',
  'Make it two',
  'Preview my order',
]

export function ChatPanel({ user, cart, onCartUpdated, onOpenCart }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [activeTools, setActiveTools] = useState<ToolCallTrace[]>([])
  const [streamDraft, setStreamDraft] = useState('')
  const [error, setError] = useState('')
  const [listening, setListening] = useState(false)
  const bottomRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    api
      .chatHistory()
      .then(setMessages)
      .catch(() => {})
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamDraft, activeTools])

  const sendMessage = async (textOverride?: string) => {
    const text = (textOverride ?? input).trim()
    if (!text || streaming) return

    setError('')
    setInput('')
    setStreaming(true)
    setActiveTools([])
    setStreamDraft('')

    const optimisticUser: ChatMessage = {
      id: `local-${Date.now()}`,
      role: 'user',
      content: text,
      tool_calls: [],
      created_at: new Date().toISOString(),
    }
    setMessages((prev) => [...prev, optimisticUser])

    let collectedTools: ToolCallTrace[] = []
    let collectedText = ''

    await api.streamChat(text, {
      onTool: (trace) => {
        collectedTools = [...collectedTools, trace]
        setActiveTools([...collectedTools])
      },
      onToken: (piece) => {
        collectedText += piece
        setStreamDraft(collectedText)
      },
      onCart: (nextCart) => {
        onCartUpdated(nextCart)
      },
      onDone: (payload) => {
        const assistantMsg: ChatMessage = {
          id: `asst-${Date.now()}`,
          role: 'assistant',
          content: payload.reply || collectedText,
          tool_calls: payload.tool_calls || collectedTools,
          created_at: new Date().toISOString(),
        }
        setMessages((prev) => [...prev, assistantMsg])
        setStreamDraft('')
        setActiveTools([])
        if (payload.cart) onCartUpdated(payload.cart)
      },
      onError: (msg) => {
        setError(msg)
        setStreamDraft('')
        setActiveTools([])
      },
    })

    setStreaming(false)
  }

  const handleClear = async () => {
    await api.clearChatHistory()
    setMessages([])
    setError('')
  }

  // Bonus: browser speech-to-text voice ordering
  const toggleVoice = () => {
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: unknown; webkitSpeechRecognition?: unknown }).SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: unknown }).webkitSpeechRecognition
    if (!SpeechRec) {
      setError('Voice input is not supported in this browser.')
      return
    }
    if (listening) {
      setListening(false)
      return
    }
    try {
      const rec = new (SpeechRec as new () => {
        lang: string
        interimResults: boolean
        onresult: (e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void
        onerror: () => void
        onend: () => void
        start: () => void
      })()
      rec.lang = 'en-IN'
      rec.interimResults = false
      rec.onresult = (e) => {
        const transcript = e.results?.[0]?.[0]?.transcript
        if (transcript) setInput((prev) => (prev ? `${prev} ${transcript}` : transcript))
      }
      rec.onerror = () => setListening(false)
      rec.onend = () => setListening(false)
      setListening(true)
      rec.start()
    } catch {
      setListening(false)
    }
  }

  return (
    <div className="grid gap-5 lg:grid-cols-12">
      {/* Main Chat Pane */}
      <div className="flex h-[calc(100vh-140px)] min-h-[540px] flex-col overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-xs lg:col-span-8">
        {/* Chat Header */}
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-orange-500 to-amber-500 text-white">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2 font-display text-sm font-extrabold text-slate-900">
                Genie Assistant
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                  <ShieldCheck className="h-3 w-3" /> MCP Guardrails Active
                </span>
              </div>
              <div className="text-[11px] text-slate-500">
                Diet: <strong className="uppercase">{user.diet}</strong> · Allergens:{' '}
                <strong>{user.allergens.length ? user.allergens.join(', ') : 'none'}</strong> · City:{' '}
                <strong>{user.default_city}</strong>
              </div>
            </div>
          </div>
          {messages.length > 0 && (
            <button
              onClick={handleClear}
              className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-500 hover:bg-red-50 hover:text-red-600"
              title="Clear chat"
            >
              <Trash2 className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Clear</span>
            </button>
          )}
        </div>

        {/* Messages */}
        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-5">
          {messages.length === 0 && !streaming && (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-3xl bg-orange-50 text-orange-600">
                <Sparkles className="h-7 w-7" />
              </div>
              <h3 className="mt-4 font-display text-lg font-extrabold text-slate-900">
                What are you craving, {user.name.split(' ')[0]}?
              </h3>
              <p className="mt-1 max-w-md text-xs leading-relaxed text-slate-500">
                I call Twiggy’s real MCP tools with your dietary and allergen guardrails enforced on every
                request. I’ll always preview your order and wait for your confirmation.
              </p>
              <div className="mt-5 flex max-w-lg flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => sendMessage(s)}
                    className="rounded-full border border-orange-200 bg-orange-50/70 px-3.5 py-1.5 text-xs font-medium text-orange-800 transition hover:bg-orange-100"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg) => (
            <div key={msg.id} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
              {msg.role === 'assistant' && msg.tool_calls && msg.tool_calls.length > 0 && (
                <div className="mb-1.5 flex max-w-[90%] flex-wrap gap-1.5">
                  {msg.tool_calls.map((tc, i) => (
                    <span
                      key={i}
                      title={JSON.stringify(tc.arguments)}
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-mono text-[10px] font-semibold ring-1 ${
                        tc.ok
                          ? 'bg-indigo-50 text-indigo-700 ring-indigo-100'
                          : 'bg-red-50 text-red-700 ring-red-100'
                      }`}
                    >
                      {tc.ok ? (
                        <CheckCircle2 className="h-3 w-3 text-emerald-600" />
                      ) : (
                        <XCircle className="h-3 w-3 text-red-600" />
                      )}
                      {tc.name}
                      {tc.result_summary ? ` · ${tc.result_summary}` : ''}
                    </span>
                  ))}
                </div>
              )}

              <div
                className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'rounded-tr-sm bg-orange-600 text-white shadow-xs'
                    : 'rounded-tl-sm border border-slate-100 bg-slate-50 text-slate-800'
                }`}
              >
                {msg.content}
              </div>
            </div>
          ))}

          {/* Live streaming indicator */}
          {streaming && (
            <div className="flex flex-col items-start gap-2">
              {activeTools.length > 0 && (
                <div className="flex max-w-[90%] flex-wrap gap-1.5">
                  {activeTools.map((tc, i) => (
                    <span
                      key={i}
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-mono text-[10px] font-semibold ring-1 ${
                        tc.ok
                          ? 'bg-indigo-50 text-indigo-700 ring-indigo-100'
                          : 'bg-red-50 text-red-700 ring-red-100'
                      }`}
                    >
                      <Wrench className="h-3 w-3" />
                      {tc.name} · {tc.result_summary}
                    </span>
                  ))}
                </div>
              )}
              {streamDraft ? (
                <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-tl-sm border border-slate-100 bg-slate-50 px-4 py-2.5 text-sm leading-relaxed text-slate-800">
                  {streamDraft}
                </div>
              ) : (
                <div className="inline-flex items-center gap-2 rounded-2xl border border-orange-100 bg-orange-50/70 px-4 py-2 text-xs font-medium text-orange-700">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Thinking & calling MCP tools...
                </div>
              )}
            </div>
          )}

          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault()
            sendMessage()
          }}
          className="border-t border-slate-100 bg-white p-3 sm:p-4"
        >
          <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50/80 p-1.5 pl-4 focus-within:border-orange-500 focus-within:bg-white focus-within:ring-2 focus-within:ring-orange-100">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={streaming}
              placeholder='Try "something spicy under ₹300" or "make it two"...'
              className="flex-1 bg-transparent text-sm outline-none placeholder:text-slate-400"
            />
            <button
              type="button"
              onClick={toggleVoice}
              className={`flex h-9 w-9 items-center justify-center rounded-xl transition ${
                listening
                  ? 'animate-pulse bg-red-600 text-white'
                  : 'text-slate-500 hover:bg-slate-200 hover:text-slate-800'
              }`}
              title="Voice ordering (Speech-to-Text)"
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
            <button
              type="submit"
              disabled={streaming || !input.trim()}
              className="flex h-9 w-9 items-center justify-center rounded-xl bg-orange-600 text-white transition hover:bg-orange-700 disabled:opacity-40"
            >
              {streaming ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            </button>
          </div>
        </form>
      </div>

      {/* Live Side Cart & Guardrail Summary */}
      <aside className="space-y-4 lg:col-span-4">
        <div className="rounded-3xl border border-orange-100 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-sm font-extrabold text-slate-900">Live Cart</h3>
            <span className="rounded-full bg-orange-100 px-2 py-0.5 text-[11px] font-bold text-orange-700">
              {cart.item_count} item{cart.item_count === 1 ? '' : 's'}
            </span>
          </div>

          {cart.items.length === 0 ? (
            <p className="mt-4 text-xs text-slate-500">
              Items Genie adds via <code className="font-mono">add_to_cart</code> appear here in real time.
            </p>
          ) : (
            <div className="mt-4 space-y-2.5">
              <div className="text-xs font-semibold text-orange-600">{cart.restaurant_name}</div>
              {cart.items.map((item) => (
                <div key={item.dish_id} className="flex items-center justify-between text-xs">
                  <span className="text-slate-700">
                    {item.quantity}× {item.dish_name}
                  </span>
                  <span className="font-bold text-slate-900">₹{item.line_total}</span>
                </div>
              ))}
              <div className="flex justify-between border-t border-slate-100 pt-2 text-sm font-extrabold text-slate-900">
                <span>Total (incl. fees)</span>
                <span>₹{cart.total}</span>
              </div>
              <button
                onClick={onOpenCart}
                className="mt-2 w-full rounded-xl bg-orange-600 py-2.5 text-xs font-bold text-white transition hover:bg-orange-700"
              >
                Open Cart & Preview Order
              </button>
            </div>
          )}
        </div>

        <div className="rounded-3xl border border-emerald-100 bg-emerald-50/60 p-5">
          <div className="flex items-center gap-2 text-xs font-extrabold text-emerald-900">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            Active Backend Guardrails
          </div>
          <ul className="mt-3 space-y-2 text-xs text-emerald-900/80">
            <li>
              • Diet strictly locked to <strong className="uppercase">{user.diet}</strong>
            </li>
            <li>
              • Allergens blocked:{' '}
              <strong>{user.allergens.length ? user.allergens.join(', ') : 'none configured'}</strong>
            </li>
            <li>• Orders above ₹2,000 require explicit second confirmation</li>
            <li>• Single-use confirmation_id required before place_order</li>
            <li>• Prompt injections inside menu data stripped & ignored</li>
          </ul>
        </div>
      </aside>
    </div>
  )
}

