import { Repo } from "./api";

const STEPS = ["Investigate", "Patch", "Test", "Review", "Your approval"];
const SHADES = ["#f2b441", "#5fb3b3", "#e5735a", "#8aa4f0", "#92a8b5"];

export default function Overview({ repos }: { repos: Repo[] }) {
  const totals: Record<string, number> = {};
  repos.forEach((r) => Object.entries(r.languages).forEach(([k, v]) => (totals[k] = (totals[k] ?? 0) + v)));
  const lines = repos.reduce((n, r) => n + r.lines, 0);
  const top = Object.entries(totals).sort((a, b) => b[1] - a[1]).slice(0, 5);
  const shown = top.reduce((n, [, v]) => n + v, 0);

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-line bg-panel p-6">
        <h2 className="font-semibold">How an investigation will run</h2>
        <ol className="mt-4 flex flex-col gap-3 md:flex-row">
          {STEPS.map((s, i) => (
            <li key={s} className="flex-1 border-t-4 border-line pt-2 last:border-amber">{i + 1}. {s}</li>
          ))}
        </ol>
        <p className="mt-3 text-sm text-mist">Failed tests send the agent back to investigate, up to a retry limit.</p>
      </section>
      <dl className="grid grid-cols-3 divide-x divide-line rounded-xl border border-line bg-panel py-5">
        {[["Repositories", repos.length], ["Files indexed", repos.reduce((n, r) => n + r.files, 0)], ["Lines of code", lines]].map(([label, n]) => (
          <div key={label} className="px-5">
            <dt className="text-sm text-mist">{label}</dt>
            <dd className="text-3xl font-semibold">{n.toLocaleString()}</dd>
          </div>
        ))}
      </dl>
      <section className="rounded-xl border border-line bg-panel p-6">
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
                  <span className="flex-1">{name}</span>
                  <span className="text-mist">{v.toLocaleString()}</span>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>
    </div>
  );
}
