import 'katex/dist/katex.min.css'
import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import rehypeKatex from 'rehype-katex'
import remarkMath from 'remark-math'

const API_URL = 'http://127.0.0.1:8000/ask'

const MODULES = [
  { name: 'OCaml', topics: ['Basics', 'Tail Recursion', 'Higher-Order Functions', 'Pattern Matching'] },
  { name: 'Rust', topics: ['Ownership', 'Borrowing', 'Lifetimes', 'Traits'] },
  { name: 'Automata', topics: ['NFAs & DFAs', 'ε-closure', 'Regex', 'CFGs & Parsing'] },
]

function ModulePanel() {
  const [open, setOpen] = useState(null)
  return (
    <aside className="hidden lg:flex flex-col w-64 flex-shrink-0 bg-slate-900/60 backdrop-blur-md border-r border-slate-700/50 p-4 gap-2">
      {/* Logo mark */}
      <div className="flex items-center gap-2 mb-4 px-1">
        <div className="w-7 h-7 rounded-full bg-[#E21833] flex items-center justify-center text-white font-black text-xs">
          M
        </div>
        <span className="text-[#FFD200] font-bold text-sm tracking-wide uppercase">Course Modules</span>
      </div>

      {MODULES.map((mod) => (
        <div key={mod.name} className="rounded-lg overflow-hidden">
          <button
            onClick={() => setOpen(open === mod.name ? null : mod.name)}
            className="w-full flex items-center justify-between px-3 py-2 text-sm font-semibold text-slate-200 bg-slate-800/60 hover:bg-slate-700/60 transition-colors rounded-lg"
          >
            <span>{mod.name}</span>
            <svg
              className={`w-3.5 h-3.5 text-slate-400 transition-transform ${open === mod.name ? 'rotate-180' : ''}`}
              fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}
            >
              <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
            </svg>
          </button>

          {open === mod.name && (
            <ul className="mt-1 ml-3 flex flex-col gap-1">
              {mod.topics.map((t) => (
                <li key={t} className="flex items-center gap-2 px-2 py-1 text-xs text-slate-400">
                  <span className="w-1 h-1 rounded-full bg-[#FFD200]/60 flex-shrink-0" />
                  {t}
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}

      <div className="mt-auto pt-4 border-t border-slate-700/50">
        <p className="text-xs text-slate-500 leading-relaxed">
          Content indexed live from{' '}
          <span className="text-slate-400">bakalian.cs.umd.edu</span>
        </p>
      </div>
    </aside>
  )
}

function MessageBubble({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} items-end gap-2`}>
      {!isUser && (
        <div className="w-7 h-7 rounded-full bg-[#FFD200] flex-shrink-0 flex items-center justify-center mb-0.5">
          <span className="text-slate-900 font-black text-xs">T</span>
        </div>
      )}

      <div
        className={`max-w-[75%] px-4 py-3 rounded-2xl text-sm leading-relaxed ${
          isUser
            ? 'bg-[#E21833] text-white rounded-br-sm'
            : 'bg-slate-800/80 backdrop-blur-sm border border-slate-700/50 text-slate-100 rounded-bl-sm'
        }`}
      >
        {isUser ? (
          msg.text
        ) : (
          <ReactMarkdown
            remarkPlugins={[remarkMath]}
            rehypePlugins={[rehypeKatex]}
            components={{
              code({ className, children }) {
                return (
                  <code className={`${className ?? ''} bg-slate-900/70 text-[#FFD200] px-1.5 py-0.5 rounded text-xs font-mono`}>
                    {children}
                  </code>
                )
              },
              pre({ children }) {
                return (
                  <pre className="bg-slate-900/70 border border-slate-700 rounded-lg p-3 overflow-x-auto text-xs my-2">
                    {children}
                  </pre>
                )
              },
              strong({ children }) {
                return <strong className="text-[#FFD200] font-semibold">{children}</strong>
              },
              ul({ children }) {
                return <ul className="list-disc list-inside space-y-1 my-1">{children}</ul>
              },
              ol({ children }) {
                return <ol className="list-decimal list-inside space-y-1 my-1">{children}</ol>
              },
            }}
          >
            {msg.text}
          </ReactMarkdown>
        )}
      </div>

      {isUser && (
        <div className="w-7 h-7 rounded-full bg-slate-700 flex-shrink-0 flex items-center justify-center mb-0.5">
          <span className="text-slate-300 font-bold text-xs">U</span>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([
    {
      role: 'ai',
      text: "**Welcome to TerpTutor!** I'm your AI Teaching Assistant for **CMSC330 — Organization of Programming Languages** at UMD.\n\nI can help you understand:\n- **OCaml** — functional programming, pattern matching, tail recursion\n- **Rust** — ownership, borrowing, lifetimes\n- **Automata** — NFAs, DFAs, ε-closure, context-free grammars\n\nAsk me any conceptual question. I will not provide code or homework solutions — but I'll make sure you *understand the theory*.",
    },
  ])
  const [loading, setLoading] = useState(false)
  const [inputValue, setInputValue] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  async function handleSubmit() {
    const question = inputValue.trim()
    if (!question || loading) return

    setMessages((prev) => [...prev, { role: 'user', text: question }])
    setInputValue('')
    setLoading(true)

    try {
      const res = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      })
      const data = await res.json()
      setMessages((prev) => [...prev, { role: 'ai', text: data.answer }])
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'ai', text: '**Error:** Could not reach the backend. Is `make dev-backend` running?' },
      ])
    } finally {
      setLoading(false)
    }
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey && !loading) {
      e.preventDefault()
      handleSubmit()
    }
  }

  return (
    <div className="flex h-screen bg-slate-950 text-white overflow-hidden">
      <ModulePanel />

      {/* Main content */}
      <div className="flex flex-col flex-1 min-w-0">
        {/* Header */}
        <header className="flex-shrink-0 flex items-center justify-between px-6 py-3 bg-slate-900/80 backdrop-blur-md border-b border-slate-700/50">
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1.5">
              <span className="text-[#E21833] font-black text-lg leading-none">UMD</span>
              <span className="text-slate-500 text-lg leading-none">|</span>
              <span className="text-[#FFD200] font-bold text-lg leading-none">TerpTutor</span>
            </div>
            <span className="hidden sm:inline-block text-xs text-slate-500 bg-slate-800 px-2 py-0.5 rounded-full border border-slate-700">
              CMSC330
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span className="flex items-center gap-1.5 text-xs text-emerald-400">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              AI Online
            </span>
          </div>
        </header>

        {/* Chat area */}
        <div className="flex-1 overflow-y-auto px-4 py-6 space-y-5">
          {/* Glass container */}
          <div className="max-w-3xl mx-auto space-y-5">
            {messages.map((msg, i) => (
              <MessageBubble key={i} msg={msg} />
            ))}

            {loading && (
              <div className="flex items-end gap-2">
                <div className="w-7 h-7 rounded-full bg-[#FFD200] flex-shrink-0 flex items-center justify-center">
                  <span className="text-slate-900 font-black text-xs">T</span>
                </div>
                <div className="bg-slate-800/80 backdrop-blur-sm border border-slate-700/50 rounded-2xl rounded-bl-sm px-4 py-3 flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-slate-400 animate-bounce [animation-delay:-0.3s]" />
                  <span className="w-2 h-2 rounded-full bg-slate-400 animate-bounce [animation-delay:-0.15s]" />
                  <span className="w-2 h-2 rounded-full bg-slate-400 animate-bounce" />
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>
        </div>

        {/* Input bar */}
        <div className="flex-shrink-0 px-4 py-4 bg-slate-900/80 backdrop-blur-md border-t border-slate-700/50">
          <div className="max-w-3xl mx-auto flex gap-2">
            <textarea
              rows={1}
              className="flex-1 bg-slate-800/80 text-white placeholder-slate-500 rounded-xl px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-[#E21833]/60 disabled:opacity-50 resize-none border border-slate-700/50 leading-relaxed"
              placeholder="Ask about OCaml, Rust, automata, or any CMSC330 concept…"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={loading}
              autoFocus
            />
            <button
              onClick={handleSubmit}
              disabled={loading}
              className="flex-shrink-0 bg-[#E21833] hover:bg-[#c01429] disabled:opacity-40 disabled:cursor-not-allowed text-white px-5 py-2.5 rounded-xl text-sm font-semibold transition-colors self-end"
            >
              Send
            </button>
          </div>
          <p className="max-w-3xl mx-auto mt-2 text-xs text-slate-600 text-center">
            TerpTutor will not provide code or homework solutions — conceptual guidance only.
          </p>
        </div>
      </div>
    </div>
  )
}
