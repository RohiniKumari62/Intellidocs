import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { api, uploadFile } from "./api.js";

const WorkspaceContext = createContext(null);
export const useWorkspace = () => useContext(WorkspaceContext);

/** Documents and chats shared by every screen. */
export function WorkspaceProvider({ user, children }) {
  const [library, setLibrary] = useState(null);
  const [chats, setChats] = useState([]);
  const [error, setError] = useState(null);
  const [uploads, setUploads] = useState([]); // files still being sent, and any that were refused

  const loadDocuments = useCallback(
    () => api("/documents").then((data) => { setLibrary(data); setError(null); }, (e) => setError(e.message)),
    [],
  );
  const loadChats = useCallback(() => api("/conversations").then(setChats, () => {}), []);

  useEffect(() => {
    loadDocuments();
    loadChats();
  }, [loadDocuments, loadChats]);

  const reading = library?.documents.some((d) => d.status === "processing");
  useEffect(() => {
    if (!reading) return undefined;
    const timer = setInterval(loadDocuments, 2000);
    return () => clearInterval(timer);
  }, [reading, loadDocuments]);

  const upload = useCallback(async (files) => {
    for (const file of files) {
      const key = crypto.randomUUID();
      setUploads((u) => [...u, { key, name: file.name }]);
      try {
        await uploadFile(file);
        setUploads((u) => u.filter((x) => x.key !== key));
        await loadDocuments();
      } catch (e) {
        setUploads((u) => u.map((x) => (x.key === key ? { ...x, error: e.message } : x)));
      }
    }
  }, [loadDocuments]);

  const uploadSample = useCallback(async () => {
    const response = await fetch("/sample-handbook.pdf");
    await upload([new File([await response.blob()], "Sample employee handbook.pdf", { type: "application/pdf" })]);
  }, [upload]);

  const value = useMemo(() => ({
    user, library, documents: library?.documents ?? [], chats, error, uploads, upload, uploadSample, loadDocuments, loadChats,
    dismissUpload: (key) => setUploads((u) => u.filter((x) => x.key !== key)),
  }), [user, library, chats, error, uploads, upload, uploadSample, loadDocuments, loadChats]);
  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}
