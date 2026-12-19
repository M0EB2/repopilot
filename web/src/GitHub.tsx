import { useEffect, useState } from "react";
import { loadAI, saveAI } from "./ai";
import { api } from "./api";

type Start = { code: string; url: string; interval: number };
type Me = { login: string | null; name?: string | null; avatar?: string | null; url?: string | null };

export default function GitHub() {
  const [me, setMe] = useState<Me>({ login: null });
  const [pending, setPending] = useState<Start>();
  const [error, setError] = useState("");
  const [ai, setAI] = useState(loadAI);

  useEffect(() => { api<Me>("/github/me").then(setMe).catch(() => {}); }, []);

  useEffect(() => {
    if (!pending) return;
    const timer = setTimeout(async () => {
      try {
        const r = await api<{ login: string | null; interval?: number }>("/github/poll", {});
        if (r.login) { setMe(await api<Me>("/github/me")); setPending(undefined); }
        else setPending({ ...pending, interval: r.interval ?? pending.interval });
      } catch (e) { setError((e as Error).message); setPending(undefined); }
    }, pending.interval * 1000);
    return () => clearTimeout(timer);
  }, [pending]);

  async function act(path: string) {
    setError("");
    try {
      if (path === "/github/start") setPending(await api<Start>(path, {}));
      else { await api(path, {}); setMe({ login: null }); }
    } catch (e) { setError((e as Error).message); }
  }
  const disconnect = () => { const next = { ...ai, key: "" }; saveAI(next); setAI(next); };

  const button = "w-full rounded-md border border-line px-3 py-2 hover:bg-panel";
  return (
    <div className="space-y-4 border-t border-line pt-4 text-sm">
      <div className="space-y-1">
        <p className="text-mist">AI</p>
        {ai.model ? (
          <>
            <p className="break-all">{ai.provider} · {ai.model}</p>
            <p className="text-xs text-mist">{ai.provider === "ollama" ? "Runs on this computer" : ai.key ? "Key held in this tab only" : "No key set"}</p>
            {ai.key && <button className={button} onClick={disconnect}>Forget key</button>}
          </>
        ) : <p className="text-xs text-mist">Not set. Choose one on Ask AI.</p>}
      </div>
      {me.login ? (
        <div className="space-y-2">
          <div className="flex items-center gap-3">
            {me.avatar && <img src={me.avatar} alt="" className="size-10 rounded-full" />}
            <div className="min-w-0">
              <p className="truncate font-semibold">{me.name || me.login}</p>
              <a href={me.url ?? "#"} target="_blank" rel="noreferrer" className="block truncate text-xs text-mist underline">@{me.login}</a>
            </div>
          </div>
          <p className="text-xs text-mist">Can read and write your public repositories, only when you confirm a pull request.</p>
          <button className={button} onClick={() => act("/github/logout")}>Sign out</button>
        </div>
      ) : pending ? (
        <p>Enter <strong className="font-mono text-amber">{pending.code}</strong> at{" "}
          <a className="underline" href={pending.url} target="_blank" rel="noreferrer">github.com/login/device</a></p>
      ) : (
        <button className={button} onClick={() => act("/github/start")}>Sign in with GitHub</button>
      )}
      {error && <p role="alert" className="text-rust">{error}</p>}
    </div>
  );
}
