import { LogOut } from "lucide-react";

function Header({ session, onLogout }) {
  const email = session?.user?.email || "User";

  return (
    <header className="h-16 bg-white border-b border-slate-200 px-4 md:px-8 flex items-center justify-between">
      <div>
        <h2 className="font-semibold text-slate-900">
          IntelliDocs Workspace
        </h2>
        <p className="hidden sm:block text-xs text-slate-500">
          Search and understand your documents
        </p>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden sm:block text-right">
          <p className="text-sm font-medium text-slate-800">
            {email}
          </p>

          <p className="text-xs text-slate-500">
            Account
          </p>
        </div>

        <button
          onClick={onLogout}
          className="md:hidden p-2 rounded-lg hover:bg-slate-100"
          title="Sign out"
        >
          <LogOut size={18} />
        </button>

        <div className="h-9 w-9 rounded-full bg-slate-900 text-white flex items-center justify-center text-sm font-medium">
          {email.charAt(0).toUpperCase()}
        </div>
      </div>
    </header>
  );
}

export default Header;