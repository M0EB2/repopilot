export type AI = { provider: string; model: string; key: string };

// sessionStorage: the key is forgotten when the tab closes.
export const loadAI = (): AI => JSON.parse(sessionStorage.getItem("ai") ?? "null") ?? { provider: "openrouter", model: "", key: "" };
export const saveAI = (ai: AI) => sessionStorage.setItem("ai", JSON.stringify(ai));

const encode = (bytes: Uint8Array) =>
  btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

export async function connectOpenRouter() {
  const verifier = encode(crypto.getRandomValues(new Uint8Array(32)));
  sessionStorage.setItem("verifier", verifier);
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  const params = new URLSearchParams({
    callback_url: location.origin + "/", code_challenge: encode(new Uint8Array(hash)), code_challenge_method: "S256",
  });
  location.href = `https://openrouter.ai/auth?${params}`;
}

export async function finishOpenRouter() {
  const code = new URLSearchParams(location.search).get("code");
  const verifier = sessionStorage.getItem("verifier");
  if (!code || !verifier) return false;
  sessionStorage.removeItem("verifier");
  history.replaceState(null, "", "/");
  const res = await fetch("https://openrouter.ai/api/v1/auth/keys", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, code_verifier: verifier, code_challenge_method: "S256" }),
  });
  if (!res.ok) throw new Error("OpenRouter sign-in failed. Try connecting again.");
  saveAI({ ...loadAI(), provider: "openrouter", key: (await res.json()).key });
  return true;
}
