import { FormEvent, useEffect, useState } from "react";
import { api, Repo, RepoFile, Target } from "./api";

type Sym = { name: string; kind: string; start: number; end: number };
type Hit = { path: string; line: number; kind: string; text: string };
type Tests = { passed: boolean; stage: string; output: string };
const box = "rounded-md border border-line bg-panel px-3 py-2";
const small = "rounded-md border border-line px-3 py-1 text-sm hover:bg-panel disabled:opacity-60";

export default function Repositories({ repos, reload, target }: { repos: Repo[]; reload: () => Promise<void>; target?: Target }) {
  const [url, setUrl] = useState("");
  const [working, setWorking] = useState("");
  const [error, setError] = useState("");
  const [mine, setMine] = useState<{ name: string; url: string }[]>([]);
  const [removing, setRemoving] = useState("");
  const [openId, setOpenId] = useState("");
  const [files, setFiles] = useState<RepoFile[]>([]);
  const [file, setFile] = useState<{ path: string; content: string }>();
  const [mark, setMark] = useState<{ start: number; end: number }>();
  const [symbols, setSymbols] = useState<Sym[]>([]);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Hit[]>();
  const [tests, setTests] = useState<Tests>();

  async function run(label: string, task: () => Promise<void>) {
    setError(""); setWorking(label);
    try { await task(); } catch (e) { setError((e as Error).message); }
    setWorking("");
  }
  async function openRepo(id: string) {
    setFiles(await api<RepoFile[]>(`/repos/${id}/files`));
    setOpenId(id); setFile(undefined); setSymbols([]); setHits(undefined); setTests(undefined); setMark(undefined);
  }
  async function readFile(id: string, path: string, start?: number, end?: number) {
    const query = `?path=${encodeURIComponent(path)}`;
    setFile(await api(`/repos/${id}/file${query}`));
    setSymbols(await api(`/repos/${id}/symbols${query}`));
    setMark(start ? { start, end: end ?? start } : undefined);
  }

  useEffect(() => {
    if (target) run("Opening…", async () => { await openRepo(target.repo); await readFile(target.repo, target.path, target.start, target.end); });
  }, [target]);
  useEffect(() => {
    if (file && mark) document.getElementById(`L${mark.start}`)?.scrollIntoView({ block: "center" });
  }, [file, mark]);

  const add = (e: FormEvent) => {
    e.preventDefault();
    run("Adding repository…", async () => { await api("/repos", { url }); setUrl(""); await reload(); });
  };
  const update = (id: string) => run(`Updating ${id}…`, async () => {
    await api(`/repos/${id}/update`, {}); await reload(); if (openId === id) await openRepo(id);
  });
  const remove = (id: string) => run(`Removing ${id}…`, async () => {
    await api(`/repos/${id}/delete`, {}); setRemoving("");
    if (openId === id) { setOpenId(""); setFiles([]); setFile(undefined); }
    await reload();
  });
  const runTests = () => run("Running tests… the first run can take several minutes", async () => {
    setTests(undefined); setTests(await api(`/repos/${openId}/test`, {}));
  });
  const find = (e: FormEvent) => {
    e.preventDefault();
    run("Searching…", async () => setHits(await api(`/repos/${openId}/search?q=${encodeURIComponent(query)}`)));
  };
  const top = (r: Repo) => Object.entries(r.languages).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([n]) => n).join(", ");

  return (
    <div className="space-y-6">
      <form onSubmit={add} className="flex flex-wrap gap-3">
        <input value={url} onChange={(e) => setUrl(e.target.value)} required aria-label="GitHub repository URL"
          placeholder="https://github.com/owner/repo" className={`min-w-60 flex-1 ${box}`} />
        <button disabled={!!working} className="rounded-md bg-amber px-4 py-2 font-semibold text-ink disabled:opacity-60">Add repository</button>
      </form>
      <button onClick={() => run("Loading…", async () => setMine(await api("/github/repos")))} className="text-sm underline">
        Choose from my GitHub repositories
      </button>
      {mine.length > 0 && (
        <select aria-label="My repositories" className={`block w-full ${box}`} value={url} onChange={(e) => setUrl(e.target.value)}>
          <option value="">Pick one, then click Add repository</option>
          {mine.map((r) => <option key={r.url} value={r.url}>{r.name}</option>)}
        </select>
      )}
      {working && <p role="status" className="text-mist">{working}</p>}
      {error && <p role="alert" className="text-rust">{error}</p>}

      {repos.length === 0 && <p className="text-mist">No repositories yet. Paste a GitHub URL above.</p>}
      <ul className="grid gap-3 md:grid-cols-2">
        {repos.map((r) => (
          <li key={r.id} className={`space-y-2 rounded-xl border bg-panel p-4 ${openId === r.id ? "border-amber" : "border-line"}`}>
            <p className="break-all font-semibold">{r.id.replace("__", "/")}</p>
            <p className="text-sm text-mist">
              {r.files.toLocaleString()} files · {r.lines.toLocaleString()} lines · {top(r) || "no code"}<br />
              Updated {new Date(r.updated).toLocaleDateString()} · {r.notes} notes · {r.investigations} investigations
            </p>
            <div className="flex flex-wrap gap-2">
              <button className={small} disabled={!!working} onClick={() => run("Opening…", () => openRepo(r.id))}>Open</button>
              <button className={small} disabled={!!working} onClick={() => update(r.id)}>Update</button>
              {removing === r.id ? (
                <>
                  <button className={`${small} border-rust text-rust`} disabled={!!working} onClick={() => remove(r.id)}>
                    Confirm: delete it, its notes and its history
                  </button>
                  <button className={small} onClick={() => setRemoving("")}>Cancel</button>
                </>
              ) : <button className={small} onClick={() => setRemoving(r.id)}>Remove</button>}
            </div>
          </li>
        ))}
      </ul>

      {openId && (
        <section className="space-y-4">
          <h2 className="text-xl font-semibold">{openId.replace("__", "/")}</h2>
          <button onClick={runTests} disabled={!!working} className={small}>Run tests in Docker</button>
          {tests && (
            <>
              <p className={tests.passed ? "text-amber" : "text-rust"}>
                {tests.passed ? "Tests passed" : tests.stage === "setup" ? "Setup failed" : "Tests failed"}
              </p>
              <pre className="max-h-64 overflow-auto rounded-lg border border-line p-3 font-mono text-xs">{tests.output}</pre>
            </>
          )}
          <form className="flex gap-3" onSubmit={find}>
            <input value={query} onChange={(e) => setQuery(e.target.value)} required aria-label="Search this repository"
              placeholder="Search names or text" className={`min-w-0 flex-1 ${box}`} />
            <button className="rounded-md border border-amber px-4 py-2 text-amber">Search</button>
          </form>
          {hits && (
            <ul className="max-h-64 overflow-auto rounded-lg border border-line p-2 font-mono text-xs">
              {hits.length === 0 && <li className="p-2 text-mist">No matches. Try a shorter word.</li>}
              {hits.map((h, i) => (
                <li key={i}>
                  <button onClick={() => run("Opening…", () => readFile(openId, h.path, h.line))}
                    className="w-full break-all rounded px-2 py-1 text-left hover:bg-line">
                    <span className="text-amber">{h.path}:{h.line}</span> <span className="text-mist">{h.kind}</span> {h.text}
                  </button>
                </li>
              ))}
            </ul>
          )}
          <div className="grid gap-4 lg:grid-cols-[20rem_minmax(0,1fr)]">
            <ul className="max-h-[60vh] overflow-auto rounded-lg border border-line bg-panel p-2 font-mono text-xs">
              {files.map((f) => (
                <li key={f.path}>
                  <button onClick={() => run("Opening…", () => readFile(openId, f.path))}
                    className="w-full break-all rounded px-2 py-1 text-left hover:bg-line">{f.path}</button>
                </li>
              ))}
            </ul>
            <div className="min-w-0 space-y-3">
              {symbols.length > 0 && (
                <ul aria-label="Classes and functions" className="flex max-h-32 flex-wrap gap-2 overflow-auto font-mono text-xs">
                  {symbols.map((s) => (
                    <li key={`${s.name}${s.start}`}>
                      <button onClick={() => setMark({ start: s.start, end: s.end })} className="rounded border border-line px-2 py-1 hover:bg-line">
                        {s.kind} <span className="text-amber">{s.name}</span> lines {s.start}-{s.end}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              <div className="max-h-[60vh] overflow-auto rounded-lg border border-line font-mono text-xs leading-5">
                {file ? file.content.split("\n").map((text, i) => {
                  const n = i + 1;
                  const on = mark && n >= mark.start && n <= mark.end;
                  return (
                    <div key={n} id={`L${n}`} className={`flex ${on ? "bg-line" : ""}`}>
                      <span className="w-12 shrink-0 select-none pr-3 text-right text-mist">{n}</span>
                      <span className="whitespace-pre">{text}</span>
                    </div>
                  );
                }) : <p className="p-4 text-mist">Choose a file to read it.</p>}
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
