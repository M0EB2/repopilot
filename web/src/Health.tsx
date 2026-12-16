import { useEffect, useState } from "react";
import { api, Repo } from "./api";

type Finding = { severity: string; kind: string; path: string; line: number; detail: string };

export default function Health({ repos }: { repos: Repo[] }) {
  const [repo, setRepo] = useState("");
  const [findings, setFindings] = useState<Finding[]>();
  const [error, setError] = useState("");
  const chosen = repo || repos[0]?.id;

  useEffect(() => {
    if (!chosen) return;
    let stale = false;
    setFindings(undefined); setError("");
    api<Finding[]>(`/repos/${chosen}/health`)
      .then((r) => !stale && setFindings(r))
      .catch((e) => !stale && setError(e.message));
    return () => { stale = true; };
  }, [chosen]);

  if (!chosen) return <p className="text-mist">Add a repository first.</p>;
  const kinds = [...new Set(findings?.map((f) => f.kind))];
  return (
    <div className="max-w-3xl space-y-4">
      <select value={chosen} onChange={(e) => setRepo(e.target.value)} aria-label="Repository"
        className="w-full rounded-md border border-line bg-panel px-3 py-2">
        {repos.map((r) => <option key={r.id} value={r.id}>{r.id.replace("__", "/")}</option>)}
      </select>
      {error && <p role="alert" className="text-rust">{error}</p>}
      {!findings && !error && <p className="text-mist">Scanning…</p>}
      {findings?.length === 0 && <p>No findings from these checks.</p>}
      {kinds.map((kind) => {
        const group = findings!.filter((f) => f.kind === kind);
        return (
          <details key={kind} className="rounded-lg border border-line bg-panel p-3">
            <summary>
              {kind} ({group.length}){" "}
              <span className={group[0].severity === "medium" ? "text-amber" : "text-mist"}>{group[0].severity}</span>
            </summary>
            <ul className="mt-2 space-y-1 font-mono text-xs">
              {group.map((f) => (
                <li key={`${f.path}${f.line}`} className="break-all">{f.path}:{f.line} <span className="text-mist">{f.detail}</span></li>
              ))}
            </ul>
          </details>
        );
      })}
    </div>
  );
}
