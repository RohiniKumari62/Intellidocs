import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router";

import { AuthPage, NewPassword } from "./components/AuthPage.jsx";
import Chat from "./components/Chat.jsx";
import Documents from "./components/Documents.jsx";
import Shell from "./components/Shell.jsx";
import { Spinner } from "./components/ui.jsx";
import { supabase } from "./lib/supabase.js";
import { WorkspaceProvider } from "./lib/workspace.jsx";

export default function App() {
  const [session, setSession] = useState(undefined);
  const [recovering, setRecovering] = useState(false);

  useEffect(() => {
    if (!supabase) return undefined;
    const { data } = supabase.auth.onAuthStateChange((event, next) => {
      setSession(next);
      if (event === "PASSWORD_RECOVERY") setRecovering(true);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  if (!supabase)
    return <main className="mx-auto max-w-lg p-8 pt-24"><h1 className="text-2xl font-bold">IntelliDocs isn't responding</h1><p className="mt-2 text-lg text-soft">The server may be starting up. Reload this page in a minute.</p></main>;
  if (session === undefined) return <Spinner label="Loading IntelliDocs" full />;
  if (recovering && session) return <NewPassword done={() => setRecovering(false)} />;
  if (!session) return <AuthPage />;
  return (
    <WorkspaceProvider key={session.user.id} user={session.user}>
      <Routes>
        <Route element={<Shell />}>
          <Route index element={<Chat />} />
          <Route path="chat/:id" element={<Chat />} />
          <Route path="documents" element={<Documents />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </WorkspaceProvider>
  );
}
