import { useEffect, useState } from "react";
import { api } from "./api";

type Data = {
  repos: number; files: number; lines: number; languages: Record<string, number>;
  investigations: { total: number; fixed: number; recent: { repo: string; bug: string; fixed: boolean; time: string; model: string }[] };
  benchmark: null | { model: string; total: number; valid: number; fixed: number };
};
const STEPS = ["Investigate", "Patch", "Test", "Review", "Your approval"];
const SHADES = ["#f2b441", "#5fb3b3", "#e5735a", "#8aa4f0", "#92a8b5"];
const panel = "rounded-xl border border-line bg-panel p-5";

export default function Overview() {
  const [data, setData] = useState<Data>();
  const [error, setError] = useState("");
  useEffect(() => { api<Data>("/overview").then(setData).catch((e) => setError(e.message)); }, []);
  if (error) return <p role="alert" className="text-rust">{error}</p>;
  if (!data) return <p className="text-mist">Loading…</p>;

  const top = Object.entries(data.languages).sort((a, b) => b[1] - a[1]).slice(0, 5);
  const shown = top.reduce((n, [, v]) => n + v, 0);
  const { investigations: inv, benchmark: bench } = data;
  const stats: [string, string, string][] = [
    ["Repositories", data.repos.toLocaleString(), `${data.files.toLocaleString()} files indexed`],
    ["Lines of code", data.lines.toLocaleString(), top[0] ? `Mostly ${top[0][0]}` : "Add a repository"],
    ["Investigations", inv.total ? `${inv.fixed} of ${inv.total} fixed` : "None yet", "Proposed fixes that passed the tests"],
    ["Benchmark", bench ? `${bench.fixed} of ${bench.valid} fixed` : "Not run yet", bench ? `${bench.model}${bench.total > bench.valid ? `, ${bench.total - bench.valid} not scored` : ""}` : "Run python bench.py"],
  ];

  return (
    <div className="space-y-6">
      <dl className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map(([label, value, note]) => (
          <div key={label} className={panel}>
            <dt className="text-sm text-mist">{label}</dt>
            <dd className="text-2xl font-semibold">{value}</dd>
            <dd className="break-words text-xs text-mist">{note}</dd>
          </div>
        ))}
      </dl>
      <div className="grid gap-6 lg:grid-cols-2">
        <section className={panel}>
          <h2 className="font-semibold">Recent investigations</h2>
          {inv.recent.length === 0 ? <p className="mt-3 text-mist">None yet. Try one on the Investigations page.</p> : (
            <ul className="mt-3 space-y-3">
              {inv.recent.map((r) => (
                <li key={r.time + r.repo}>
                  <span className={r.fixed ? "text-amber" : "text-rust"}>{r.fixed ? "Fixed" : "Not fixed"}</span>{" "}
                  {r.bug.split("\n")[0].slice(0, 70)}
                  <br /><span className="text-xs text-mist">{r.repo.replace("__", "/")} · {new Date(r.time).toLocaleString()}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className={panel}>
          <h2 className="font-semibold">Top languages by lines</h2>
          {top.length === 0 ? <p className="mt-3 text-mist">Add a repository to see its languages.</p> : (
            <>
              <div className="mt-4 flex h-3 overflow-hidden rounded-full">
                {top.map(([name, v], i) => <span key={name} style={{ width: `${(v / shown) * 100}%`, background: SHADES[i] }} />)}
              </div>
              <ul className="mt-4 space-y-2">
                {top.map(([name, v], i) => (
                  <li key={name} className="flex items-center gap-3">
                    <span className="size-3 rounded-sm" style={{ background: SHADES[i] }} />
                    <span className="flex-1">{name}</span><span className="text-mist">{v.toLocaleString()}</span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      </div>
      <section className={panel}>
        <h2 className="font-semibold">How an investigation runs</h2>
        <ol className="mt-4 flex flex-col gap-3 md:flex-row">
          {STEPS.map((s, i) => <li key={s} className="flex-1 border-t-4 border-line pt-2 last:border-amber">{i + 1}. {s}</li>)}
        </ol>
        <p className="mt-3 text-sm text-mist">Failed tests send the agent back to investigate, up to 3 attempts.</p>
      </section>
    </div>
  );
}
