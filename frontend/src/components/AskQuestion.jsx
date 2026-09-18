import { useState } from "react";
import { MessageSquare, Send, FileText } from "lucide-react";
import { supabase } from "../lib/supabaseClient";

const API_URL = import.meta.env.VITE_API_URL;

function AskQuestion() {
  const [query, setQuery] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const askQuestion = async (event) => {
    event.preventDefault();

    const trimmedQuery = query.trim();

    if (!trimmedQuery) {
      setError("Please enter a question.");
      return;
    }

    setLoading(true);
    setError("");
    setAnswer("");
    setSources([]);

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.access_token) {
        throw new Error("Your session has expired. Please sign in again.");
      }

      const params = new URLSearchParams({
        query: trimmedQuery,
        top_k: "3",
      });

      const response = await fetch(
        `${API_URL}/qa/ask?${params.toString()}`,
        {
          headers: {
            Authorization: `Bearer ${session.access_token}`,
          },
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to generate answer.");
      }

      setAnswer(data.answer || "");
      setSources(data.sources || []);
    } catch (error) {
      setError(error.message || "Failed to answer the question.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white border border-slate-200 rounded-2xl p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="h-10 w-10 rounded-xl bg-slate-100 flex items-center justify-center">
            <MessageSquare size={20} className="text-slate-700" />
          </div>

          <div>
            <h3 className="font-semibold text-slate-900">
              Ask IntelliDocs
            </h3>

            <p className="text-sm text-slate-500 mt-1">
              Ask questions about your indexed documents.
            </p>
          </div>
        </div>

        <form onSubmit={askQuestion}>
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="e.g. What is the annual leave policy?"
              className="flex-1 px-4 py-3 border border-slate-200 rounded-xl outline-none focus:ring-2 focus:ring-slate-300 focus:border-slate-400"
            />

            <button
              type="submit"
              disabled={loading}
              className="px-5 py-3 bg-slate-900 text-white rounded-xl font-medium flex items-center justify-center gap-2 hover:bg-slate-800 disabled:opacity-50 disabled:cursor-not-allowed transition"
            >
              <Send size={17} />

              {loading ? "Thinking..." : "Ask"}
            </button>
          </div>
        </form>

        {error && (
          <div className="mt-4 rounded-xl bg-red-50 border border-red-100 px-4 py-3 text-sm text-red-600">
            {error}
          </div>
        )}
      </div>

      {loading && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6">
          <div className="flex items-center gap-3">
            <div className="h-5 w-5 border-2 border-slate-300 border-t-slate-900 rounded-full animate-spin" />

            <p className="text-sm text-slate-500">
              Searching your documents and generating an answer...
            </p>
          </div>
        </div>
      )}

      {answer && !loading && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="h-9 w-9 rounded-lg bg-slate-100 flex items-center justify-center">
              <MessageSquare size={18} className="text-slate-700" />
            </div>

            <h3 className="font-semibold text-slate-900">
              Answer
            </h3>
          </div>

          <div className="bg-slate-50 rounded-xl p-5">
            <p className="text-slate-700 leading-7 whitespace-pre-wrap">
              {answer}
            </p>
          </div>

          {sources.length > 0 && (
            <div className="mt-6">
              <h4 className="text-sm font-semibold text-slate-900 mb-3">
                Sources
              </h4>

              <div className="space-y-2">
                {sources.map((source, index) => (
                  <div
                    key={`${source.source}-${source.page_number}-${index}`}
                    className="flex items-start gap-3 p-3 rounded-xl border border-slate-100"
                  >
                    <FileText
                      size={17}
                      className="text-slate-500 mt-0.5 shrink-0"
                    />

                    <div className="text-sm">
                      <p className="font-medium text-slate-700">
                        {source.citation} {source.source}
                      </p>

                      {source.page_number && (
                        <p className="text-xs text-slate-500 mt-1">
                          Page {source.page_number}
                        </p>
                      )}

                      {!source.page_number && (
                        <p className="text-xs text-slate-500 mt-1">
                          Document source
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default AskQuestion;