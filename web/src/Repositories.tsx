import { FormEvent, useState } from "react";
import { api, Repo, RepoFile } from "./api";

export default function Repositories({ repos, reload }: { repos: Repo[]; reload: () => Promise<void> }) {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [open, setOpen] = useState<{ id: string; files: RepoFile[] }>();
  const [file, setFile] = useState<{ path: string; content: string }>();
  const [symbols, setSymbols] = useState<{ name: string; kind: string; start: number; end: number }[]>([]);

  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<{ path: string; line: number; kind: string; text: string }[]>();

  const [mine, setMine] = useState<{ name: string; url: string }[]>([]);

  const [tests, setTests] = useState<{ passed: boolean; stage: string; output: string }>();
  const [testing, setTesting] = useState(false);
  async function runTests() {
    setTesting(true);
    setTests(undefined);
    await run(async () => setTests(await api(`/repos/${open!.id}/test`, {})));
    setTesting(false);
  }

  async function run(task: () => Promise<void>) {
    setError("");
    try { await task(); } catch (e) { setError((e as Error).message); }
  }
  async function add(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    await run(async () => { await api("/repos", { url }); setUrl(""); await reload(); });
    setBusy(false);
  }
  const show = (id: string) => run(async () => {
    setFile(undefined);
    setSymbols([]);
    setHits(undefined);
    setTests(undefined);
    setOpen({ id, files: await api<RepoFile[]>(`/repos/${id}/files`) });
  });
  const read = (path: string) => run(async () => {
    const query = `?path=${encodeURIComponent(path)}`;
    setFile(await api(`/repos/${open!.id}/file${query}`));
    setSymbols(await api(`/repos/${open!.id}/symbols${query}`));
  });

  return (
    <div className="space-y-6">
      <form onSubmit={add} className="flex flex-wrap gap-3">
        <input value={url} onChange={(e) => setUrl(e.target.value)} required aria-label="GitHub repository URL"
          placeholder="https://github.com/owner/repo"
          className="min-w-60 flex-1 rounded-md border border-line bg-panel px-3 py-2" />
        <button disabled={busy} className="rounded-md bg-amber px-4 py-2 font-semibold text-ink disabled:opacity-60">
          {busy ? "Adding repository…" : "Add repository"}
        </button>
      </form>
      <button onClick={() => run(async () => setMine(await api("/github/repos")))} className="text-sm underline">
        Choose from my GitHub repositories
      </button>
      {mine.length > 0 && (
        <select aria-label="My repositories" className="block w-full rounded-md border border-line bg-panel px-3 py-2"
          value={url} onChange={(e) => setUrl(e.target.value)}>
          <option value="">Pick one, then click Add repository</option>
          {mine.map((r) => <option key={r.url} value={r.url}>{r.name}</option>)}
        </select>
      )}
      {error && <p role="alert" className="text-rust">{error}</p>}
      <div className="flex flex-wrap gap-2">
        {repos.map((r) => (
          <button key={r.id} onClick={() => show(r.id)} aria-pressed={open?.id === r.id}
            className="rounded-md border border-line px-3 py-2 aria-pressed:border-amber">
            {r.id.replace("__", "/")}
          </button>
        ))}
      </div>
      {open && (
        <div className="space-y-2">
          <button onClick={runTests} disabled={testing} className="rounded-md border border-line px-4 py-2 disabled:opacity-60">
            {testing ? "Running tests… the first run can take several minutes" : "Run tests in Docker"}
          </button>
          {tests && (
            <>
              <p className={tests.passed ? "text-amber" : "text-rust"}>
                {tests.passed ? "Tests passed" : tests.stage === "setup" ? "Setup failed" : "Tests failed"}
              </p>
              <pre className="max-h-64 overflow-auto rounded-lg border border-line p-3 font-mono text-xs">{tests.output}</pre>
            </>
          )}
        </div>
      )}
      {open && (
        <form className="flex gap-3" onSubmit={(e) => { e.preventDefault(); run(async () =>
          setHits(await api(`/repos/${open.id}/search?q=${encodeURIComponent(query)}`))); }}>
          <input value={query} onChange={(e) => setQuery(e.target.value)} required aria-label="Search this repository"
            placeholder="Search names or text" className="min-w-0 flex-1 rounded-md border border-line bg-panel px-3 py-2" />
          <button className="rounded-md border border-amber px-4 py-2 text-amber">Search</button>
        </form>
      )}
      {open && hits && (
        <ul className="max-h-64 overflow-auto rounded-lg border border-line p-2 font-mono text-xs">
          {hits.length === 0 && <li className="p-2 text-mist">No matches. Try a shorter word.</li>}
          {hits.map((h, i) => (
            <li key={i}>
              <button onClick={() => read(h.path)} className="w-full break-all rounded px-2 py-1 text-left hover:bg-line">
                <span className="text-amber">{h.path}:{h.line}</span> <span className="text-mist">{h.kind}</span> {h.text}
              </button>
            </li>
          ))}
        </ul>
      )}
      {open && (
        <div className="grid gap-4 lg:grid-cols-[20rem_minmax(0,1fr)]">
          <ul className="max-h-[60vh] overflow-auto rounded-lg border border-line bg-panel p-2 font-mono text-xs">
            {open.files.map((f) => (
              <li key={f.path}>
                <button onClick={() => read(f.path)} className="w-full break-all rounded px-2 py-1 text-left hover:bg-line">{f.path}</button>
              </li>
            ))}
          </ul>
          <div className="min-w-0 space-y-3">
            {symbols.length > 0 && (
              <ul aria-label="Classes and functions" className="flex max-h-32 flex-wrap gap-2 overflow-auto font-mono text-xs">
                {symbols.map((s) => (
                  <li key={`${s.name}${s.start}`} className="rounded border border-line px-2 py-1">
                    {s.kind} <span className="text-amber">{s.name}</span> lines {s.start}-{s.end}
                  </li>
                ))}
              </ul>
            )}
          <pre className="max-h-[60vh] overflow-auto rounded-lg border border-line p-4 font-mono text-xs leading-5">
            {file ? file.content : "Choose a file to read it."}
          </pre>
          </div>
        </div>
      )}
    </div>
  );
}
