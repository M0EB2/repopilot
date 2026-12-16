import { FormEvent, useEffect, useState } from "react";
import { api } from "./api";

export default function Notes({ repo, suggestion }: { repo: string; suggestion: string }) {
  const [notes, setNotes] = useState<string[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");

  useEffect(() => { api<string[]>(`/repos/${repo}/notes`).then(setNotes).catch((e) => setError(e.message)); }, [repo]);
  useEffect(() => { setEditing(undefined); }, [repo]);
  useEffect(() => { setDraft(suggestion.slice(0, 500)); }, [suggestion]);

  const [editing, setEditing] = useState<{ index: number; text: string }>();

  async function save(next: string[]) {
    setError("");
    try { setNotes(await api<string[]>(`/repos/${repo}/notes`, { notes: next })); return true; }
    catch (e) { setError((e as Error).message); return false; }
  }
  async function add(e: FormEvent) {
    e.preventDefault();
    if (await save([...notes, draft])) setDraft("");
  }

  return (
    <section className="max-w-3xl space-y-2 rounded-xl border border-line p-4">
      <h2 className="font-semibold">Repository memory</h2>
      <p className="text-sm text-mist">Sent to your AI with each question and investigation. Check answers before saving them.</p>
      <ul className="space-y-1 text-sm">
        {notes.map((n, i) => (
          <li key={i} className="flex gap-3">
            {editing?.index === i ? (
              <>
                <textarea autoFocus rows={3} maxLength={500} value={editing.text} aria-label="Edit note"
                  onChange={(e) => setEditing({ index: i, text: e.target.value })}
                  className="min-w-0 flex-1 rounded-md border border-line bg-panel px-3 py-2" />
                <button className="text-amber disabled:opacity-50" disabled={!editing.text.trim()} onClick={async () => {
                  if (await save(notes.map((old, j) => (j === i ? editing.text : old)))) setEditing(undefined);
                }}>Save</button>
                <button onClick={() => setEditing(undefined)} className="text-mist">Cancel</button>
              </>
            ) : (
              <>
                <span className="flex-1 whitespace-pre-wrap break-words">{n}</span>
                <button onClick={() => setEditing({ index: i, text: n })} className="text-amber">Edit</button>
                <button onClick={() => { setEditing(undefined); save(notes.filter((_, j) => j !== i)); }} className="text-rust">Remove</button>
              </>
            )}
          </li>
        ))}
      </ul>
      <form onSubmit={add} className="flex gap-3">
        <textarea required maxLength={500} rows={2} value={draft} onChange={(e) => setDraft(e.target.value)}
          aria-label="New note" placeholder="Tests are in src/test/java" className="min-w-0 flex-1 rounded-md border border-line bg-panel px-3 py-2" />
        <button className="rounded-md border border-amber px-4 text-amber">Save note</button>
      </form>
      {error && <p role="alert" className="text-rust">{error}</p>}
    </section>
  );
}
