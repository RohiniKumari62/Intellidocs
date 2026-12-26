import { supabase } from "./supabase.js";

const OFFLINE = "Can't reach IntelliDocs. Check your connection, then try again.";

async function request(path, options = {}) {
  const { data } = await supabase.auth.getSession();
  let response;
  try {
    response = await fetch(`/api${path}`, {
      ...options,
      headers: { ...options.headers, Authorization: `Bearer ${data.session?.access_token ?? ""}` },
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error(OFFLINE, { cause: error });
  }
  if (response.ok) return response;
  if (response.status === 401) await supabase.auth.signOut({ scope: "local" });
  const body = await response.json().catch(() => ({}));
  throw new Error(typeof body.detail === "string" ? body.detail : "Something went wrong. Try again.");
}

export async function api(path, options) {
  const response = await request(path, options);
  return response.status === 204 ? null : response.json();
}

export function uploadFile(file) {
  const body = new FormData();
  body.append("file", file);
  return api("/documents", { method: "POST", body });
}

/** Ask a question and call `on[kind](data)` for each part of the answer as it arrives. */
export async function ask(body, on, signal) {
  const response = await request("/ask", {
    method: "POST", signal, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  let finished = false;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const events = buffer.split("\n\n");
      buffer = events.pop();
      for (const event of events) {
        const [, kind, data] = event.match(/^event: (\w+)\ndata: (.*)$/s) ?? [];
        if (kind === "error") throw new Error(JSON.parse(data));
        if (kind === "done") finished = true;
        if (kind) on[kind]?.(JSON.parse(data));
      }
    }
  } catch (error) {
    if (error instanceof TypeError) throw new Error(OFFLINE, { cause: error });
    throw error;
  }
  if (!finished) throw new Error("The answer was cut off. Ask again.");
}
