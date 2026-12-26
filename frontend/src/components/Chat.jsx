import { ArrowUp, Check, ChevronDown, Copy, FileText, Square, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { Link, useLocation, useNavigate, useParams } from "react-router";

import { api, ask } from "../lib/api.js";
import { markSupport } from "../lib/highlight.js";
import { useWorkspace } from "../lib/workspace.jsx";
import { Alert, Spinner } from "./ui.jsx";

const place = (s) => (s.page ? `${s.filename}, page ${s.page}` : s.filename);

function Answer({ turn, showPassage }) {
  const [copied, setCopied] = useState(false);
  const sources = turn.sources ?? [];
  // Turn [1] into a link that only this page understands, then draw those links as buttons.
  const text = turn.answer.replace(/\[(\d+)\]/g, (whole, n) => (sources.some((s) => s.number === Number(n)) ? `[${n}](#passage-${n})` : ""));
  const files = [...new Map(sources.map((s) => [place(s), s])).values()];
  return (
    <div>
      <div className="answer text-[1.0625rem] leading-relaxed">
        <Markdown components={{
          a: ({ href, children }) => {
            const source = sources.find((s) => href === `#passage-${s.number}`);
            return source ? <button type="button" className="cite" aria-label={`Show source ${source.number}: ${place(source)}`} onClick={() => showPassage({ ...source, answer: turn.answer })}>{source.number}</button> : <span>{children}</span>;
          },
          img: () => null,
        }}>{text}</Markdown>
      </div>
      {turn.done && (
        <div className="mt-4 flex flex-wrap items-center gap-2">
          {files.map((s) => (
            <button key={place(s)} type="button" onClick={() => showPassage({ ...s, answer: turn.answer })} className="flex min-h-9 max-w-full items-center gap-2 rounded-lg border border-line px-3 text-sm hover:bg-surface"><FileText size={15} className="shrink-0 text-soft" /><span className="truncate">{place(s)}</span></button>
          ))}
          <button type="button" className="icon-btn size-9" aria-label="Copy answer" title="Copy answer" onClick={async () => {
            try {
              await navigator.clipboard.writeText(turn.answer.replace(/\s*\[\d+\]/g, ""));
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            } catch {
              setCopied(false);
            }
          }}>{copied ? <Check size={16} /> : <Copy size={16} />}</button>
        </div>
      )}
    </div>
  );
}

function Passage({ source, close }) {
  const heading = useRef(null);
  useEffect(() => heading.current.focus(), [source]);
  return (
    <aside aria-label="Source passage" className="fixed inset-x-0 bottom-0 z-20 max-h-[70dvh] overflow-y-auto rounded-t-2xl border-t border-line bg-white p-6 shadow-[0_-8px_30px_rgb(27_36_33/.18)] xl:static xl:max-h-none xl:w-96 xl:shrink-0 xl:rounded-none xl:border-t-0 xl:border-l xl:shadow-none"
      onKeyDown={(e) => e.key === "Escape" && close()}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 ref={heading} tabIndex={-1} className="font-bold break-words outline-none">{source.filename}</h2>
          <p className="text-soft">{source.page ? `Page ${source.page}` : "Text from this file"}</p>
        </div>
        <button type="button" className="icon-btn" aria-label="Close source" onClick={close}><X size={20} /></button>
      </div>
      <p className="mt-5 font-serif text-lg leading-loose whitespace-pre-line text-soft">
        {markSupport(source.text, source.answer).map((part, i) => (part.marked ? <mark key={i} className="bg-mark/70 box-decoration-clone px-0.5 text-ink">{part.text}</mark> : part.text))}
      </p>
    </aside>
  );
}

function Scope({ ready, picked, setPicked }) {
  const names = ready.filter((d) => picked.includes(d.id));
  return (
    <details className="relative" onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && e.currentTarget.removeAttribute("open")}>
      <summary className="flex min-h-9 max-w-64 list-none items-center gap-1.5 rounded-lg px-2 text-sm text-soft hover:bg-surface [&::-webkit-details-marker]:hidden"><FileText size={15} className="shrink-0" /><span className="truncate">{!names.length ? "All documents" : names.length === 1 ? names[0].name : `${names.length} documents`}</span><ChevronDown size={15} className="shrink-0" /></summary>
      <fieldset tabIndex={-1} className="absolute bottom-full left-0 mb-2 max-h-72 w-72 overflow-y-auto rounded-xl border border-line bg-white p-2 shadow-lg">
        <legend className="sr-only">Search in</legend>
        <label className="flex min-h-10 items-center gap-3 rounded-lg px-2 hover:bg-surface"><input type="checkbox" className="size-4 accent-green" checked={!names.length} onChange={() => setPicked([])} />All documents</label>
        {ready.map((d) => <label key={d.id} className="flex min-h-10 items-center gap-3 rounded-lg px-2 hover:bg-surface"><input type="checkbox" className="size-4 shrink-0 accent-green" checked={picked.includes(d.id)} onChange={() => setPicked(picked.includes(d.id) ? picked.filter((x) => x !== d.id) : [...picked, d.id])} /><span className="truncate">{d.name}</span></label>)}
      </fieldset>
    </details>
  );
}

function Welcome({ documents, library, error, uploadSample, uploads, send }) {
  if (error && !library) return <Alert>{error}</Alert>;
  if (!library) return <Spinner label="Loading your documents" />;
  const sample = documents.some((d) => d.status === "ready" && d.name === "Sample employee handbook.pdf");
  const ready = documents.some((d) => d.status === "ready");
  const working = documents.some((d) => d.status === "processing") || uploads.some((u) => !u.error);
  return (
    <div>
      <h1 className="font-serif text-4xl leading-tight font-semibold text-balance">{ready ? "What do you want to find out?" : "Start with a document"}</h1>
      {ready ? <p className="mt-3 text-lg text-soft">Ask in your own words. The answer will link to the passage it came from.</p> : <>
        <p className="mt-3 max-w-lg text-lg text-soft">Add a contract, a policy, class notes or any PDF, Word or text file. Then ask about it.</p>
        <div className="mt-6 flex flex-wrap items-center gap-3">
          {working ? <Spinner label="Reading your document" /> : <><Link to="/documents" className="btn">Add a document</Link><button type="button" className="btn-plain" onClick={uploadSample}>Use a sample handbook</button></>}
        </div></>}
      {sample && <ul className="mt-6 grid gap-2 sm:grid-cols-2">{["How many days of annual leave do I get?", "What should I do if my laptop is stolen?", "Can I work from home?", "What is the hotel limit when I travel?"].map((q) => <li key={q}><button type="button" className="min-h-12 w-full rounded-lg border border-line px-4 py-2.5 text-left hover:bg-surface" onClick={() => send(q)}>{q}</button></li>)}</ul>}
    </div>
  );
}

export default function Chat() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { key: visit } = useLocation(); // new on every navigation, even to the same page
  const [seenVisit, setSeenVisit] = useState(visit);
  const workspace = useWorkspace();
  const { documents, loadChats } = workspace;
  const [turns, setTurns] = useState([]);
  const [loadError, setLoadError] = useState("");
  const [shownId, setShownId] = useState(undefined); // the chat whose turns are on screen
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [passage, setPassage] = useState(null);
  const [picked, setPicked] = useState([]);
  const running = useRef(null);
  const input = useRef(null);
  const end = useRef(null);
  const ready = documents.filter((d) => d.status === "ready");

  if (visit !== seenVisit) {
    setSeenVisit(visit);
    if (!id) {
      // "New question" was chosen: clear the page.
      setShownId(undefined);
      setTurns([]);
      setLoadError("");
      setPassage(null);
    }
  }

  useEffect(() => {
    if (!id || id === shownId) return undefined;
    let live = true;
    running.current?.abort();
    api(`/conversations/${id}`).then(
      (chat) => live && (setTurns(chat.messages.map((m) => ({ ...m, key: m.id, done: true }))), setLoadError(""), setPassage(null), setShownId(id)),
      (error) => live && (setTurns([]), setLoadError(error.message), setShownId(id)),
    );
    return () => {
      live = false;
    };
  }, [id, shownId]);
  useEffect(() => () => running.current?.abort(), []);
  useEffect(() => {
    if (!id) running.current?.abort();
  }, [id, visit]);
  const last = turns.at(-1);
  useEffect(() => {
    if (turns.length) end.current?.scrollIntoView({ block: "end" });
  }, [turns.length, last?.answer, last?.done]);

  const send = async (text) => {
    const asked = text.trim();
    if (!asked || busy) return;
    const key = crypto.randomUUID();
    const change = (values) => setTurns((all) => all.map((t) => (t.key === key ? { ...t, ...(typeof values === "function" ? values(t) : values) } : t)));
    const control = new AbortController();
    running.current = control;
    setQuestion("");
    if (input.current) input.current.style.height = "auto";
    setBusy(true);
    setTurns((all) => [...all, { key, question: asked, answer: "", sources: [] }]);
    try {
      await ask(
        { question: asked, conversation_id: id ? Number(id) : null, document_ids: picked.filter((p) => ready.some((d) => d.id === p)) },
        {
          passages: (sources) => change({ sources }),
          text: (part) => change((t) => ({ answer: t.answer + part })),
          done: (result) => {
            change({ answer: result.answer, sources: result.sources, done: true });
            loadChats();
            if (!id) {
              setShownId(String(result.conversation_id));
              navigate(`/chat/${result.conversation_id}`, { replace: true });
            }
          },
        },
        control.signal,
      );
    } catch (error) {
      change({ failed: error.name === "AbortError" ? "Stopped. This answer wasn't saved." : error.message });
    } finally {
      if (running.current === control) running.current = null;
      setBusy(false);
    }
  };

  const waiting = id && id !== shownId;
  return (
    <div className="flex min-h-0 flex-1">
      <main className="flex min-w-0 flex-1 flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto">
          <div className={`mx-auto w-full max-w-3xl px-4 py-8 sm:px-8 ${turns.length || waiting || loadError ? "" : "flex min-h-full flex-col justify-center"}`}>
            {waiting && <Spinner label="Opening chat" />}
            {!waiting && loadError && <><Alert>{loadError}</Alert><Link to="/" className="btn mt-4">Ask a new question</Link></>}
            {!waiting && !loadError && !turns.length && <Welcome {...workspace} send={send} />}
            {!waiting && turns.map((turn) => (
              <article key={turn.key} className="mb-10">
                <h2 className="mb-4 ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-surface px-4 py-2.5 text-[1.0625rem] break-words whitespace-pre-wrap">{turn.question}</h2>
                {!turn.answer && !turn.failed && <Spinner label={turn.sources.length ? "Writing the answer" : "Searching your documents"} />}
                {turn.answer && <Answer turn={turn} showPassage={setPassage} />}
                {turn.failed && <div className="mt-3"><Alert>{turn.failed} <button type="button" className="font-semibold underline" disabled={busy} onClick={() => { setTurns((all) => all.filter((t) => t.key !== turn.key)); send(turn.question); }}>Ask again</button></Alert></div>}
              </article>
            ))}
            <div ref={end} />
          </div>
        </div>
        {!loadError && (
          <form className="mx-auto w-full max-w-3xl px-3 pb-3 sm:px-8 sm:pb-6" onSubmit={(e) => { e.preventDefault(); send(question); }}>
            <div className="rounded-2xl border border-[#8f9a96] bg-white p-2 focus-within:border-green focus-within:shadow-[0_0_0_1px_var(--color-green)]">
              <textarea ref={input} rows={1} value={question} maxLength={2000} aria-label="Your question" disabled={!ready.length}
                placeholder={ready.length ? "Ask about your documents" : "Add a document to start asking"} className="max-h-48 min-h-11 w-full resize-none px-2 py-2 text-[1.0625rem] outline-none placeholder:text-soft disabled:bg-white"
                onChange={(e) => { setQuestion(e.target.value); e.target.style.height = "auto"; e.target.style.height = `${e.target.scrollHeight}px`; }}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(question); } }} />
              <div className="flex items-center justify-between">
                {ready.length ? <Scope ready={ready} picked={picked} setPicked={setPicked} /> : <span />}
                {busy ? <button type="button" className="btn size-10 min-h-0 rounded-xl px-0" aria-label="Stop" onClick={() => running.current?.abort()}><Square size={16} fill="currentColor" /></button>
                  : <button className="btn size-10 min-h-0 rounded-xl px-0" aria-label="Ask" disabled={!question.trim() || !ready.length}><ArrowUp size={20} /></button>}
              </div>
            </div>
            <p className="mt-2 text-center text-sm text-soft">Answers can be wrong. Check the highlighted source.</p>
          </form>
        )}
      </main>
      {passage && <Passage source={passage} close={() => setPassage(null)} />}
    </div>
  );
}
