import { FormEvent, useEffect, useState } from "react";
import { loadAI } from "./ai";
import { api, Repo } from "./api";

type Result = { fix_id?: string; fixed: boolean; diff: string; review?: { approved: boolean | null; comments: string }; attempts: { explanation?: string; result: string; output: string }[] };
type Run = { id: string; time: string; bug: string; model: string; fixed: boolean; diff: string;
  review?: { approved: boolean | null; comments: string } };
const field = "w-full rounded-md border border-line bg-panel px-3 py-2";

export default function Investigations({ repos }: { repos: Repo[] }) {
  const ai = loadAI();
  const [repo, setRepo] = useState("");
  const [bug, setBug] = useState("");
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const chosen = repo || repos[0]?.id;

  const [issues, setIssues] = useState<{ number: number; title: string; body: string }[]>([]);
  const [confirm, setConfirm] = useState(false);
  const [pr, setPr] = useState("");
  const [runs, setRuns] = useState<Run[]>([]);
  const refresh = () => chosen && api<Run[]>(`/repos/${chosen}/history`).then(setRuns).catch(() => {});
  useEffect(() => { refresh(); }, [chosen]);

  async function loadIssues() {
    setError("");
    try {
      const found = await api<typeof issues>(`/repos/${chosen}/issues`);
      setIssues(found);
      if (!found.length) setError("This repository has no open issues.");
    } catch (err) { setError((err as Error).message); }
  }
  async function openPr() {
    setError("");
    try {
      const title = `RepoPilot fix: ${bug.split("\n")[0].slice(0, 60)}`;
      setPr((await api<{ url: string }>(`/fixes/${result!.fix_id}/pull-request`, { title })).url);
    } catch (err) { setError((err as Error).message); }
    setConfirm(false);
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError(""); setResult(undefined); setPr(""); setConfirm(false);
    try {
      setResult(await api<Result>(`/repos/${chosen}/debug`, { bug, provider: ai.provider, model: ai.model, api_key: ai.key }));
    } catch (err) { setError((err as Error).message); }
    setBusy(false);
    refresh();
  }

  if (!ai.model) return <p className="text-mist">Choose your AI and model on the Ask AI page first.</p>;
  if (!chosen) return <p className="text-mist">Add a repository first.</p>;
  return (
    <div>
    <form onSubmit={submit} className="max-w-3xl space-y-4">
      <p className="text-mist">Using {ai.model} ({ai.provider})</p>
      <select value={chosen} onChange={(e) => { setRepo(e.target.value); setIssues([]); setResult(undefined); }} aria-label="Repository" className={field}>
        {repos.map((r) => <option key={r.id} value={r.id}>{r.id.replace("__", "/")}</option>)}
      </select>
      <button type="button" onClick={loadIssues} className="text-sm underline">Load open GitHub issues</button>
      {issues.length > 0 && (
        <select aria-label="Open issues" defaultValue="" className={field} onChange={(e) => {
          const issue = issues.find((i) => i.number === Number(e.target.value));
          if (issue) setBug(`${issue.title}\n\n${issue.body}`);
        }}>
          <option value="">Pick an issue to use as the bug report</option>
          {issues.map((i) => <option key={i.number} value={i.number}>#{i.number} {i.title}</option>)}
        </select>
      )}
      <textarea required rows={4} value={bug} onChange={(e) => setBug(e.target.value)} aria-label="Bug report"
        placeholder="What goes wrong, and in which class or function?" className={field} />
      <button disabled={busy} className="rounded-md bg-amber px-4 py-2 font-semibold text-ink disabled:opacity-60">
        {busy ? "Investigating… this can take several minutes" : "Investigate"}
      </button>
      {error && <p role="alert" className="text-rust">{error}</p>}
      {result && (
        <>
          <p className={result.fixed ? "text-amber" : "text-rust"}>
            {result.fixed ? "Proposed fix passes the tests. Review it before using it." : "No fix found."}
          </p>
          {result.review && (
            <p className="rounded-lg border border-line p-3">
              <strong>{result.review.approved ? "AI review approved. " : "Not reviewed. "}</strong>
              {result.review.comments}
            </p>
          )}
          {result.attempts.map((a, i) => (
            <details key={i} className="rounded-lg border border-line p-3">
              <summary>Attempt {i + 1}: {a.result}</summary>
              <p className="my-2">{a.explanation}</p>
              <pre className="max-h-48 overflow-auto font-mono text-xs">{a.output}</pre>
            </details>
          ))}
          {result.diff && (
            <>
              <pre className="overflow-auto rounded-lg border border-line bg-panel p-3 font-mono text-xs">{result.diff}</pre>
              <a download="repopilot.patch" href={`data:text/plain;charset=utf-8,${encodeURIComponent(result.diff)}`}
                className="inline-block rounded-md border border-amber px-4 py-2 text-amber">Download patch</a>
              {pr ? (
                <p><a href={pr} target="_blank" rel="noreferrer" className="text-amber underline">View the pull request</a></p>
              ) : result.fix_id && (
                <button type="button" onClick={confirm ? openPr : () => setConfirm(true)}
                  className="ml-3 rounded-md border border-line px-4 py-2">
                  {confirm ? "Confirm: create a branch and pull request on GitHub" : "Open pull request"}
                </button>
              )}
            </>
          )}
        </>
      )}
    </form>
    <History runs={runs} />
    </div>
  );
}

function History({ runs }: { runs: Run[] }) {
  if (!runs.length) return null;
  return (
    <section className="mt-8 max-w-3xl space-y-2">
      <h2 className="font-semibold">Past investigations</h2>
      {runs.map((r) => (
        <details key={r.id} className="rounded-lg border border-line p-3">
          <summary>
            <span className={r.fixed ? "text-amber" : "text-rust"}>{r.fixed ? "Fixed" : "Not fixed"}</span>{" "}
            {r.bug.split("\n")[0].slice(0, 80)} <span className="text-mist">{new Date(r.time).toLocaleString()}</span>
          </summary>
          <p className="my-2 text-sm text-mist">Model: {r.model}</p>
          {r.review && <p className="text-sm">{r.review.comments}</p>}
          {r.diff && <pre className="mt-2 max-h-64 overflow-auto font-mono text-xs">{r.diff}</pre>}
        </details>
      ))}
    </section>
  );
}
