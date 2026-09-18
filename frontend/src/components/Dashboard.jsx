import { useState } from "react";
import { FileText, MessageSquare, Upload } from "lucide-react";
import { supabase } from "../lib/supabaseClient";

import Sidebar from "./Sidebar";
import Header from "./Header";
import UploadDocument from "./UploadDocument";
import DocumentList from "./DocumentList";
import AskQuestion from "./AskQuestion";

function Dashboard({ session }) {
  const [activeSection, setActiveSection] = useState("dashboard");
  const [refreshKey, setRefreshKey] = useState(0);

  const handleLogout = async () => {
    await supabase.auth.signOut();
  };

  const handleUploadSuccess = () => {
    setRefreshKey((current) => current + 1);
  };

  const renderContent = () => {
    if (activeSection === "documents") {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              Documents
            </h1>

            <p className="text-slate-500 mt-1">
              Manage the documents in your IntelliDocs workspace.
            </p>
          </div>

          <DocumentList refreshKey={refreshKey} />
        </div>
      );
    }

    if (activeSection === "ask") {
      return (
        <div className="space-y-6">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              Ask IntelliDocs
            </h1>

            <p className="text-slate-500 mt-1">
              Ask questions and get answers grounded in your documents.
            </p>
          </div>

          <AskQuestion />
        </div>
      );
    }

    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Dashboard
          </h1>

          <p className="text-slate-500 mt-1">
            Welcome back. Upload documents or ask questions.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="bg-white border border-slate-200 rounded-2xl p-5">
            <div className="h-10 w-10 rounded-xl bg-slate-100 flex items-center justify-center mb-4">
              <FileText size={20} />
            </div>

            <p className="text-sm text-slate-500">
              Document workspace
            </p>

            <p className="text-lg font-semibold text-slate-900 mt-1">
              Your files
            </p>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-5">
            <div className="h-10 w-10 rounded-xl bg-slate-100 flex items-center justify-center mb-4">
              <Upload size={20} />
            </div>

            <p className="text-sm text-slate-500">
              Supported formats
            </p>

            <p className="text-lg font-semibold text-slate-900 mt-1">
              PDF · DOCX · TXT
            </p>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-5">
            <div className="h-10 w-10 rounded-xl bg-slate-100 flex items-center justify-center mb-4">
              <MessageSquare size={20} />
            </div>

            <p className="text-sm text-slate-500">
              AI document Q&A
            </p>

            <p className="text-lg font-semibold text-slate-900 mt-1">
              RAG-powered
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <UploadDocument onUploadSuccess={handleUploadSuccess} />

          <DocumentList refreshKey={refreshKey} />
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-slate-50 flex">
      <Sidebar
        activeSection={activeSection}
        setActiveSection={setActiveSection}
        onLogout={handleLogout}
      />

      <div className="flex-1 min-w-0">
        <Header
          session={session}
          onLogout={handleLogout}
        />

        <main className="p-4 md:p-8 max-w-7xl mx-auto">
          {renderContent()}
        </main>
      </div>
    </div>
  );
}

export default Dashboard;