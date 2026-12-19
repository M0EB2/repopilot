export type Repo = {
  id: string; files: number; lines: number; languages: Record<string, number>;
  notes: number; investigations: number; updated: string;
};
export type RepoFile = { path: string; lines: number };
export type Target = { repo: string; path: string; start: number; end: number };

export async function api<T>(url: string, body?: unknown): Promise<T> {
  const res = await fetch("/api" + url, body ? {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  } : undefined);
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : "Can't reach the RepoPilot server. Is it running?");
  }
  return res.json();
}
