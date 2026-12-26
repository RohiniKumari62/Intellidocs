import { FileText, LogOut, Menu, Plus, Trash2, X } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";

import { api } from "../lib/api.js";
import { supabase } from "../lib/supabase.js";
import { useWorkspace } from "../lib/workspace.jsx";
import { Confirm, Logo } from "./ui.jsx";

const row = ({ isActive }) => `flex min-h-11 min-w-0 flex-1 items-center gap-3 rounded-lg px-3 ${isActive ? "bg-white font-semibold shadow-[0_0_0_1px_var(--color-line)]" : "hover:bg-white/70"}`;

export default function Shell() {
  const { user, documents, chats, loadChats } = useWorkspace();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const [openAt, setOpenAt] = useState(null); // the page the phone menu was opened on, so moving page closes it
  const [removing, setRemoving] = useState(null);
  const [error, setError] = useState("");
  const open = openAt === pathname;

  const remove = async (chat) => {
    try {
      await api(`/conversations/${chat.id}`, { method: "DELETE" });
      setError("");
      if (pathname === `/chat/${chat.id}`) navigate("/");
      loadChats();
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <div className="flex h-dvh">
      {open && <button type="button" aria-label="Close menu" className="fixed inset-0 z-30 bg-ink/50 lg:hidden" onClick={() => setOpenAt(null)} />}
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-line bg-surface p-3 transition-transform lg:visible lg:static lg:translate-x-0 ${open ? "" : "invisible -translate-x-full"}`}>
        <div className="flex items-center justify-between px-2 py-2">
          <Link to="/"><Logo /></Link>
          <button type="button" className="icon-btn lg:hidden" aria-label="Close menu" onClick={() => setOpenAt(null)}><X size={20} /></button>
        </div>
        <Link to="/" className="btn mt-3"><Plus size={18} />New question</Link>
        <nav aria-label="Main" className="mt-3 flex min-h-0 flex-1 flex-col">
          <div className="flex"><NavLink to="/documents" className={row}><FileText size={18} />Documents<span className="ml-auto text-soft">{documents.length || ""}</span></NavLink></div>
          <h2 className="mt-5 px-3 pb-1 text-sm font-semibold text-soft">Your questions</h2>
          <ul className="-mx-1 min-h-0 flex-1 overflow-y-auto px-1 py-0.5">
            {chats.map((c) => (
              <li key={c.id} className="group flex items-center">
                <NavLink to={`/chat/${c.id}`} className={row}><span className="truncate">{c.title}</span></NavLink>
                <button type="button" className="icon-btn focus-visible:opacity-100 lg:opacity-0 lg:group-hover:opacity-100" aria-label={`Delete “${c.title}”`} onClick={() => setRemoving(c)}><Trash2 size={16} /></button>
              </li>
            ))}
            {!chats.length && <li className="px-3 py-1 text-soft">Questions you ask appear here.</li>}
          </ul>
        </nav>
        {error && <p role="alert" className="px-3 py-2 text-danger">{error}</p>}
        <div className="flex items-center gap-2 border-t border-line pt-3 pl-3">
          <span className="min-w-0 flex-1 truncate">{user.is_anonymous ? "Guest" : user.email}</span>
          <button type="button" className="icon-btn hover:bg-white" aria-label="Sign out" title="Sign out" onClick={() => supabase.auth.signOut({ scope: "local" })}><LogOut size={18} /></button>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-2 border-b border-line px-2 py-1.5 lg:hidden">
          <button type="button" className="icon-btn" aria-label="Open menu" onClick={() => setOpenAt(pathname)}><Menu size={22} /></button>
          <Link to="/"><Logo /></Link>
        </header>
        <Outlet />
      </div>
      {removing && <Confirm title="Delete this chat?" action="Delete chat" onConfirm={() => remove(removing)} onClose={() => setRemoving(null)}>“{removing.title}” and its answers will be removed. Your documents stay.</Confirm>}
    </div>
  );
}
