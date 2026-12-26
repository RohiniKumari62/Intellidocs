import { FileText, RotateCw, Trash2, Upload, X } from "lucide-react";
import { useRef, useState } from "react";

import { api } from "../lib/api.js";
import { useWorkspace } from "../lib/workspace.jsx";
import { Alert, Confirm, Spinner } from "./ui.jsx";

const size = (bytes) => (bytes < 1048576 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1048576).toFixed(1)} MB`);
const date = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

export default function Documents() {
  const { library, documents, error, uploads, upload, uploadSample, dismissUpload, loadDocuments } = useWorkspace();
  const picker = useRef(null);
  const [over, setOver] = useState(false);
  const [removing, setRemoving] = useState(null);
  const [problem, setProblem] = useState("");
  const act = async (path, method) => {
    setProblem("");
    try {
      await api(path, { method });
    } catch (e) {
      setProblem(e.message);
    }
    loadDocuments();
  };

  return (
    <main className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-8">
        <h1 className="font-serif text-4xl font-semibold">Documents</h1>
        <p className="mt-2 text-lg text-soft">Only you can see these files. Answers come from here and nowhere else.</p>
        <div className={`mt-6 flex flex-wrap items-center gap-x-5 gap-y-3 rounded-xl border-2 border-dashed p-5 sm:p-7 ${over ? "border-green bg-surface" : "border-[#b9c2bf]"}`}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); upload([...e.dataTransfer.files]); }}>
          <button type="button" className="btn" onClick={() => picker.current.click()}><Upload size={18} />Add files</button>
          <p className="text-soft">or drop them here. PDF, DOCX or TXT, up to {library?.max_file_mb ?? 10} MB each.</p>
          <input ref={picker} type="file" multiple accept=".pdf,.docx,.txt" className="hidden" aria-label="Choose files" onChange={(e) => { upload([...e.target.files]); e.target.value = ""; }} />
        </div>
        <div className="mt-6 grid gap-3">{error && <Alert>{error}</Alert>}{problem && <Alert>{problem}</Alert>}</div>
        {!library && !error && <Spinner label="Loading your documents" />}
        <ul className="mt-2">
          {uploads.map((u) => (
            <li key={u.key} className="flex items-center gap-4 border-b border-line py-4">
              <FileText size={22} className="shrink-0 text-soft" />
              <div className="min-w-0 flex-1"><p className="truncate font-semibold">{u.name}</p>{u.error ? <p role="alert" className="text-danger">{u.error}</p> : <Spinner label="Uploading" />}</div>
              {u.error && <button type="button" className="icon-btn" aria-label={`Dismiss ${u.name}`} onClick={() => dismissUpload(u.key)}><X size={18} /></button>}
            </li>
          ))}
          {documents.map((d) => (
            <li key={d.id} className="flex items-center gap-4 border-b border-line py-4">
              <FileText size={22} className="shrink-0 text-green" />
              <div className="min-w-0 flex-1">
                <p className="truncate font-semibold">{d.name}</p>
                {d.status === "ready" && <p className="text-soft">{d.type.toUpperCase()}, {size(d.size)}{d.pages > 0 && `, ${d.pages} ${d.pages === 1 ? "page" : "pages"}`}. Added {date(d.uploaded_at)}</p>}
                {d.status === "processing" && <Spinner label="Reading" />}
                {d.status === "failed" && <p className="text-danger">{d.error}</p>}
              </div>
              {d.status === "failed" && <button type="button" className="icon-btn" aria-label={`Try ${d.name} again`} title="Try again" onClick={() => act(`/documents/${d.id}/retry`, "POST")}><RotateCw size={18} /></button>}
              <button type="button" className="icon-btn" aria-label={`Delete ${d.name}`} title="Delete" onClick={() => setRemoving(d)}><Trash2 size={18} /></button>
            </li>
          ))}
        </ul>
        {library && !documents.length && !uploads.length && <p className="text-lg text-soft">Nothing here yet. Add a file, or <button type="button" className="link" onClick={uploadSample}>try a sample handbook</button>.</p>}
        {library && documents.length > 0 && <p className="mt-4 text-sm text-soft">{documents.length} of {library.limit} documents</p>}
      </div>
      {removing && <Confirm title="Delete this document?" action="Delete document" onConfirm={() => act(`/documents/${removing.id}`, "DELETE")} onClose={() => setRemoving(null)}>“{removing.name}” will be removed for good and won't be used in new answers. Past answers keep the passages they quoted.</Confirm>}
    </main>
  );
}
