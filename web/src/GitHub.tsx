import { useEffect, useState } from "react";
import { api } from "./api";

type Start = { code: string; url: string; interval: number };

export default function GitHub() {
  const [login, setLogin] = useState<string | null>(null);
  const [pending, setPending] = useState<Start>();
  const [error, setError] = useState("");

  useEffect(() => { api<{ login: string | null }>("/github/me").then((r) => setLogin(r.login)).catch(() => {}); }, []);

  useEffect(() => {
    if (!pending) return;
    const timer = setTimeout(async () => {
      try {
        const r = await api<{ login: string | null; interval?: number }>("/github/poll", {});
        if (r.login) { setLogin(r.login); setPending(undefined); }
        else setPending({ ...pending, interval: r.interval ?? pending.interval });
      } catch (e) { setError((e as Error).message); setPending(undefined); }
    }, pending.interval * 1000);
    return () => clearTimeout(timer);
  }, [pending]);

  async function act(path: string) {
    setError("");
    try {
      if (path === "/github/start") setPending(await api<Start>(path, {}));
      else { await api(path, {}); setLogin(null); }
    } catch (e) { setError((e as Error).message); }
  }

  const button = "w-full rounded-md border border-line px-3 py-2 hover:bg-panel";
  return (
    <div className="space-y-2 border-t border-line pt-4 text-sm">
      {login ? (
        <>
          <p className="break-all">Signed in as {login}</p>
          <button className={button} onClick={() => act("/github/logout")}>Sign out</button>
        </>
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
