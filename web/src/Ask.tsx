import { FormEvent, useState } from "react";
import { AI, connectOpenRouter, loadAI, saveAI } from "./ai";
import { api, Repo } from "./api";
import Notes from "./Notes";

type Answer = { answer: string; sources: { path: string; start: number; end: number }[] };
const field = "w-full rounded-md border border-line bg-panel px-3 py-2";

export default function Ask({ repos }: { repos: Repo[] }) {
  const [ai, setAI] = useState<AI>(loadAI);
  const [repo, setRepo] = useState("");
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Answer>();
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const update = (change: Partial<AI>) => { const next = { ...ai, ...change }; setAI(next); saveAI(next); };
  const chosen = repo || repos[0]?.id;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setStatus(""); setResult(undefined);
    try {
      setResult(await api<Answer>(`/repos/${chosen}/ask`, { question, provider: ai.provider, model: ai.model, api_key: ai.key }));
    } catch (err) { setStatus((err as Error).message); }
    setBusy(false);
  }

  return (
    <div className="space-y-6">
    <form onSubmit={submit} className="max-w-3xl space-y-4">
      <fieldset className="grid gap-3 rounded-xl border border-line p-4 md:grid-cols-2">
        <legend className="px-2 font-semibold">Your AI</legend>
        <label>Provider
          <select value={ai.provider} className={field} onChange={(e) => update({ provider: e.target.value, key: "", model: "" })}>
            <option value="openrouter">OpenRouter</option><option value="openai">OpenAI</option>
            <option value="anthropic">Anthropic</option><option value="ollama">Ollama (on this computer)</option>
          </select>
        </label>
        <label>Model ID
          <input required value={ai.model} className={field} onChange={(e) => update({ model: e.target.value })}
            placeholder="Copy from your provider's model list" />
        </label>
        {ai.provider !== "ollama" && (
          <label className="md:col-span-2">API key
            <input required type="password" value={ai.key} className={field} onChange={(e) => update({ key: e.target.value })} />
          </label>
        )}
        {ai.provider === "openrouter" && (
          <button type="button" onClick={connectOpenRouter} className="rounded-md border border-amber px-4 py-2 text-amber">
            {ai.key ? "Reconnect OpenRouter" : "Connect OpenRouter"}
          </button>
        )}
      </fieldset>
      {repos.length === 0 ? <p className="text-mist">Add a repository first.</p> : (
        <>
          <select value={chosen} onChange={(e) => { setRepo(e.target.value); setResult(undefined); }} aria-label="Repository" className={field}>
            {repos.map((r) => <option key={r.id} value={r.id}>{r.id.replace("__", "/")}</option>)}
          </select>
          <textarea required rows={3} value={question} onChange={(e) => setQuestion(e.target.value)} aria-label="Question"
            placeholder="Where is the order total calculated?" className={field} />
          <button disabled={busy} className="rounded-md bg-amber px-4 py-2 font-semibold text-ink disabled:opacity-60">
            {busy ? "Asking…" : "Ask"}
          </button>
        </>
      )}
      {status && <p role="alert" className="text-rust">{status}</p>}
      {result && (
        <section className="space-y-3 rounded-xl border border-line bg-panel p-4">
          <p className="whitespace-pre-wrap">{result.answer}</p>
          <h2 className="font-semibold">Code sent to the model</h2>
          <ul className="font-mono text-xs text-mist">
            {result.sources.map((s) => <li key={`${s.path}${s.start}${s.end}`}>{s.path}:{s.start}-{s.end}</li>)}
          </ul>
        </section>
      )}
    </form>
    {chosen && <Notes key={chosen} repo={chosen} suggestion={result?.answer ?? ""} />}
    </div>
  );
}
