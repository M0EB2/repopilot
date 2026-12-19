import { FormEvent, useEffect, useState } from "react";
import { AI, connectOpenRouter, loadAI, saveAI } from "./ai";
import { api, Repo, Target } from "./api";
import Notes from "./Notes";

type Source = { path: string; start: number; end: number };
type Answer = { answer: string; sources: Source[] };
type Past = Answer & { id: string; time: string; question: string; model: string };
const field = "w-full rounded-md border border-line bg-panel px-3 py-2";

function Rich({ text }: { text: string }) {
  const parts = text.split(/```[\w+-]*\n?([\s\S]*?)```/g); // odd entries are code blocks
  return (
    <div className="space-y-3">
      {parts.map((part, i) => i % 2 ? (
        <pre key={i} className="overflow-auto rounded-lg border border-line bg-ink p-3 font-mono text-xs">{part.trim()}</pre>
      ) : part.trim() ? (
        <p key={i} className="whitespace-pre-wrap">
          {part.trim().split(/`([^`\n]+)`/g).map((s, j) => j % 2 ? <code key={j} className="rounded bg-line px-1 font-mono text-sm">{s}</code> : s)}
        </p>
      ) : null)}
    </div>
  );
}

function Sources({ repo, sources, open }: { repo: string; sources: Source[]; open: (t: Target) => void }) {
  return (
    <ul className="flex flex-wrap gap-2 font-mono text-xs">
      {sources.map((s) => (
        <li key={`${s.path}${s.start}${s.end}`}>
          <button onClick={() => open({ repo, ...s })} className="rounded border border-line px-2 py-1 hover:bg-line">
            {s.path}:{s.start}-{s.end}
          </button>
        </li>
      ))}
    </ul>
  );
}

export default function Ask({ repos, open }: { repos: Repo[]; open: (t: Target) => void }) {
  const [ai, setAI] = useState<AI>(loadAI);
  const [repo, setRepo] = useState("");
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Answer>();
  const [past, setPast] = useState<Past[]>([]);
  const [status, setStatus] = useState("");
  const [check, setCheck] = useState("");
  const [busy, setBusy] = useState(false);
  const update = (change: Partial<AI>) => { const next = { ...ai, ...change }; setAI(next); saveAI(next); setCheck(""); };
  const chosen = repo || repos[0]?.id;
  const refresh = () => chosen ? api<Past[]>(`/repos/${chosen}/asks`).then(setPast).catch(() => {}) : undefined;
  useEffect(() => { refresh(); }, [chosen]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setStatus(""); setResult(undefined);
    try {
      setResult(await api<Answer>(`/repos/${chosen}/ask`, { question, provider: ai.provider, model: ai.model, api_key: ai.key }));
      refresh();
    } catch (err) { setStatus((err as Error).message); }
    setBusy(false);
  }
  async function test() {
    setCheck("Testing…");
    try {
      await api("/ai/test", { provider: ai.provider, model: ai.model, api_key: ai.key });
      setCheck("Connected. The model replied.");
    } catch (err) { setCheck((err as Error).message); }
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
          <div className="flex flex-wrap items-center gap-3 md:col-span-2">
            {ai.provider === "openrouter" && (
              <button type="button" onClick={connectOpenRouter} className="rounded-md border border-amber px-4 py-2 text-amber">
                {ai.key ? "Reconnect OpenRouter" : "Connect OpenRouter"}
              </button>
            )}
            <button type="button" onClick={test} disabled={!ai.model} className="rounded-md border border-line px-4 py-2 disabled:opacity-60">
              Test connection
            </button>
            {check && <span role="status" className={check.startsWith("Connected") ? "text-amber" : "text-mist"}>{check}</span>}
          </div>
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
        {result && chosen && (
          <section className="space-y-3 rounded-xl border border-line bg-panel p-4">
            <Rich text={result.answer} />
            <h2 className="font-semibold">Code sent to the model</h2>
            <Sources repo={chosen} sources={result.sources} open={open} />
          </section>
        )}
      </form>
      {chosen && <Notes key={chosen} repo={chosen} suggestion={result?.answer ?? ""} />}
      {past.length > 0 && chosen && (
        <section className="max-w-3xl space-y-2">
          <h2 className="font-semibold">Past questions</h2>
          {past.map((p) => (
            <details key={p.id} className="rounded-lg border border-line p-3">
              <summary>{p.question.split("\n")[0].slice(0, 90)} <span className="text-mist">{new Date(p.time).toLocaleString()}</span></summary>
              <p className="my-2 text-sm text-mist">Model: {p.model}</p>
              <Rich text={p.answer} />
              <div className="mt-3"><Sources repo={chosen} sources={p.sources} open={open} /></div>
            </details>
          ))}
        </section>
      )}
    </div>
  );
}
