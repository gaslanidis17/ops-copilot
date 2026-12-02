import { useState, type FormEvent } from "react";
import { BookOpen, Loader2, Wrench } from "lucide-react";
import { askQuestion } from "../api";
import type { AskResponse } from "../types";

const SUGGESTIONS = [
  "Why is Eastvale late so often?",
  "What should we do about Eastvale's dinner peak?",
  "Which city is doing best, and why?",
  "Do heavy orders cause lateness in Riverton?",
];

export function AskPanel() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<AskResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(q: string) {
    if (q.trim().length < 3 || loading) return;
    setQuestion(q);
    setLoading(true);
    setError(null);
    try {
      setResult(await askQuestion(q));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    submit(question);
  };

  return (
    <div className="rounded-xl border border-[#3b82f655] bg-[var(--color-surface)] p-5">
      <div className="mb-3 flex items-center gap-2">
        <h3 className="text-sm font-semibold">Ask a question</h3>
        <span className="text-xs text-[var(--color-text-muted)]">· Claude answers from the data above and the ops playbook</span>
      </div>

      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          className="flex-1 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-2 text-sm outline-none focus:border-[#3b82f6]"
          placeholder="e.g. Why is Eastvale late so often?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button
          type="submit"
          disabled={loading}
          className="flex items-center gap-2 rounded-lg bg-[#3b82f6] px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
        >
          {loading && <Loader2 size={16} className="animate-spin" />}
          {loading ? "Thinking" : "Ask"}
        </button>
      </form>

      <div className="mt-3 flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button key={s} onClick={() => submit(s)}
            className="rounded-full border border-[var(--color-border)] px-3 py-1 text-xs text-[var(--color-text-muted)] hover:text-[var(--color-text)]">
            {s}
          </button>
        ))}
      </div>

      {error && <p className="mt-4 text-sm text-[#ef4444]">{error}</p>}

      {result && !loading && (
        <div className="mt-5 space-y-4">
          <p className="text-sm leading-relaxed">{result.answer}</p>

          {result.key_numbers.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {result.key_numbers.map((n) => (
                <div key={n.label} className="rounded-lg bg-[var(--color-bg)] px-3 py-2">
                  <p className="text-xs text-[var(--color-text-muted)]">{n.label}</p>
                  <p className="text-sm font-semibold">{n.value}</p>
                </div>
              ))}
            </div>
          )}

          {/* Which playbook rules the advice came from (the retrieved passages). */}
          {result.sources.length > 0 && (
            <div className="border-t border-[var(--color-border)] pt-3">
              <p className="mb-2 flex items-center gap-1 text-xs text-[var(--color-text-muted)]">
                <BookOpen size={12} /> Playbook used
              </p>
              <div className="flex flex-wrap gap-2">
                {result.sources.map((src) => (
                  <span key={src} className="rounded-md bg-[var(--color-bg)] px-2 py-1 text-xs">{src}</span>
                ))}
              </div>
            </div>
          )}

          {/* Showing the tool calls makes the answer checkable: these are the exact queries behind it. */}
          {result.tool_calls.length > 0 && (
            <div className="border-t border-[var(--color-border)] pt-3">
              <p className="mb-2 flex items-center gap-1 text-xs text-[var(--color-text-muted)]">
                <Wrench size={12} /> Tools called
              </p>
              {result.tool_calls.map((c, i) => (
                <code key={i} className="block text-xs text-[var(--color-text-muted)]">
                  {c.name}({Object.entries(c.input).map(([k, v]) => `${k}=${v}`).join(", ")})
                </code>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
