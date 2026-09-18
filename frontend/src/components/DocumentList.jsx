import { useEffect, useState } from "react";
import { FileText, RefreshCw } from "lucide-react";
import { supabase } from "../lib/supabaseClient";

const API_URL = import.meta.env.VITE_API_URL;

function DocumentList({ refreshKey }) {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDocuments = async () => {
    setLoading(true);
    setError("");

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.access_token) {
        throw new Error("Authentication session not found.");
      }

      const response = await fetch(`${API_URL}/documents/`, {
        headers: {
          Authorization: `Bearer ${session.access_token}`,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to load documents.");
      }

      setDocuments(data.documents || []);
    } catch (error) {
      setError(error.message || "Failed to load documents.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, [refreshKey]);

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-6">
      <div className="flex items-center justify-between mb-5">
        <div>
          <h3 className="font-semibold text-slate-900">
            My documents
          </h3>

          <p className="text-sm text-slate-500 mt-1">
            Documents available in your workspace
          </p>
        </div>

        <button
          onClick={fetchDocuments}
          className="p-2 rounded-lg hover:bg-slate-100 transition"
          title="Refresh"
        >
          <RefreshCw
            size={18}
            className={loading ? "animate-spin" : ""}
          />
        </button>
      </div>

      {loading && (
        <div className="py-10 text-center">
          <div className="h-6 w-6 border-2 border-slate-300 border-t-slate-900 rounded-full animate-spin mx-auto mb-3" />

          <p className="text-sm text-slate-500">
            Loading documents...
          </p>
        </div>
      )}

      {error && (
        <div className="rounded-xl bg-red-50 border border-red-100 px-4 py-3 text-sm text-red-600">
          {error}
        </div>
      )}

      {!loading && !error && documents.length === 0 && (
        <div className="py-10 text-center">
          <FileText
            size={36}
            className="mx-auto text-slate-300 mb-3"
          />

          <p className="font-medium text-slate-700">
            No documents yet
          </p>

          <p className="text-sm text-slate-500 mt-1">
            Upload your first document to get started.
          </p>
        </div>
      )}

      {!loading && !error && documents.length > 0 && (
        <div className="space-y-3">
          {documents.map((document) => (
            <div
              key={document.id}
              className="flex items-center gap-4 p-4 rounded-xl border border-slate-100 hover:bg-slate-50 transition"
            >
              <div className="h-10 w-10 rounded-lg bg-slate-100 flex items-center justify-center shrink-0">
                <FileText
                  size={19}
                  className="text-slate-600"
                />
              </div>

              <div className="min-w-0 flex-1">
                <p className="font-medium text-slate-800 truncate">
                  {document.original_filename}
                </p>

                <p className="text-xs text-slate-500 mt-1">
                  {document.file_type?.replace(".", "").toUpperCase()}{" "}
                  •{" "}
                  {(document.file_size / 1024).toFixed(1)} KB
                </p>
              </div>

              <div className="hidden sm:block text-xs text-slate-400 text-right">
  {document.uploaded_at ? (
    <>
      <p>
        {new Date(document.uploaded_at).toLocaleDateString("en-IN", {
          day: "2-digit",
          month: "short",
          year: "numeric",
        })}
      </p>
      <p className="mt-1">
        {new Date(document.uploaded_at).toLocaleTimeString("en-IN", {
          hour: "2-digit",
          minute: "2-digit",
          hour12: true,
        })}
      </p>
    </>
  ) : (
    ""
  )}
</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default DocumentList;