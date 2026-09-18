import {
  FileText,
  LayoutDashboard,
  LogOut,
  MessageSquare,
} from "lucide-react";

function Sidebar({ activeSection, setActiveSection, onLogout }) {
  return (
    <aside className="hidden md:flex w-64 bg-slate-950 text-white flex-col min-h-screen">
      <div className="px-6 py-6 border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-white text-slate-950 flex items-center justify-center">
            <FileText size={20} />
          </div>

          <div>
            <h1 className="font-semibold">IntelliDocs</h1>
            <p className="text-xs text-slate-500">Document Intelligence</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-2">
        <button
          onClick={() => setActiveSection("dashboard")}
          className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm transition ${
            activeSection === "dashboard"
              ? "bg-white text-slate-950"
              : "text-slate-400 hover:bg-slate-900 hover:text-white"
          }`}
        >
          <LayoutDashboard size={18} />
          Dashboard
        </button>

        <button
          onClick={() => setActiveSection("documents")}
          className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm transition ${
            activeSection === "documents"
              ? "bg-white text-slate-950"
              : "text-slate-400 hover:bg-slate-900 hover:text-white"
          }`}
        >
          <FileText size={18} />
          Documents
        </button>

        <button
          onClick={() => setActiveSection("ask")}
          className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm transition ${
            activeSection === "ask"
              ? "bg-white text-slate-950"
              : "text-slate-400 hover:bg-slate-900 hover:text-white"
          }`}
        >
          <MessageSquare size={18} />
          Ask IntelliDocs
        </button>
      </nav>

      <div className="p-4 border-t border-slate-800">
        <button
          onClick={onLogout}
          className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm text-slate-400 hover:bg-slate-900 hover:text-white transition"
        >
          <LogOut size={18} />
          Sign out
        </button>
      </div>
    </aside>
  );
}

export default Sidebar;