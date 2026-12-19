import { useEffect, useState } from "react";
import { finishOpenRouter } from "./ai";
import { api, Repo, Target } from "./api";
import Ask from "./Ask";
import GitHub from "./GitHub";
import Health from "./Health";
import Investigations from "./Investigations";
import Overview from "./Overview";
import Repositories from "./Repositories";

const NAV = [
  { group: "Workspace", items: ["Overview", "Repositories", "Ask AI"] },
  { group: "Agent", items: ["Investigations", "Health"] },
];

export default function App() {
  const [page, setPage] = useState("Overview");
  const [repos, setRepos] = useState<Repo[]>([]);
  const [target, setTarget] = useState<Target>();
  const [error, setError] = useState("");
  const reload = async () => {
    try { setRepos(await api<Repo[]>("/repos")); setError(""); }
    catch (e) { setError((e as Error).message); }
  };
  useEffect(() => {
    reload();
    finishOpenRouter().then((done) => done && setPage("Ask AI")).catch((e) => setError(e.message));
  }, []);
  const openFile = (t: Target) => { setTarget({ ...t }); setPage("Repositories"); };

  return (
    <div className="min-h-screen md:flex">
      <aside className="flex flex-col gap-6 border-line p-4 md:sticky md:top-0 md:h-screen md:w-64 md:overflow-y-auto md:border-r">
        <p className="text-xl font-semibold"><span className="text-amber" aria-hidden>◤ </span>RepoPilot</p>
        <nav className="flex-1 space-y-5">
          {NAV.map(({ group, items }) => (
            <div key={group}>
              <p className="mb-1 px-3 text-sm text-mist">{group}</p>
              {items.map((item) => (
                <button key={item} onClick={() => setPage(item)} aria-current={page === item ? "page" : undefined}
                  className="block w-full rounded-md px-3 py-2 text-left hover:bg-panel aria-[current=page]:bg-panel aria-[current=page]:text-amber">
                  {item}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <GitHub />
      </aside>
      <main className="min-w-0 flex-1 p-6 md:p-8">
        <h1 className="mb-6 text-3xl font-semibold">{page}</h1>
        {error && <p role="alert" className="mb-4 text-rust">{error}</p>}
        {page === "Overview" ? <Overview />
          : page === "Ask AI" ? <Ask repos={repos} open={openFile} />
          : page === "Investigations" ? <Investigations repos={repos} />
          : page === "Health" ? <Health repos={repos} />
          : <Repositories repos={repos} reload={reload} target={target} />}
      </main>
    </div>
  );
}
