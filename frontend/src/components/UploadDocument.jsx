import { useRef, useState } from "react";
import { FileUp } from "lucide-react";
import { supabase } from "../lib/supabaseClient";

const API_URL = import.meta.env.VITE_API_URL;

function UploadDocument({ onUploadSuccess }) {
  const inputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleFileChange = (event) => {
    const selectedFile = event.target.files?.[0];

    setMessage("");
    setError("");

    if (!selectedFile) {
      setFile(null);
      return;
    }

    const allowedTypes = [".pdf", ".docx", ".txt"];
    const extension = `.${selectedFile.name.split(".").pop().toLowerCase()}`;

    if (!allowedTypes.includes(extension)) {
      setError("Only PDF, DOCX, and TXT files are supported.");
      setFile(null);
      return;
    }

    if (selectedFile.size > 10 * 1024 * 1024) {
      setError("File size must be 10 MB or less.");
      setFile(null);
      return;
    }

    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a document first.");
      return;
    }

    setUploading(true);
    setError("");
    setMessage("");

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.access_token) {
        throw new Error("Your session has expired. Please sign in again.");
      }

      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(`${API_URL}/upload/`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${session.access_token}`,
        },
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Upload failed.");
      }

      setMessage("Document uploaded successfully.");
      setFile(null);

      if (inputRef.current) {
        inputRef.current.value = "";
      }

      if (onUploadSuccess) {
        onUploadSuccess(data);
      }
    } catch (error) {
      setError(error.message || "Failed to upload document.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-6">
      <div className="flex items-center gap-3 mb-5">
        <div className="h-10 w-10 rounded-xl bg-slate-100 flex items-center justify-center">
          <FileUp size={20} className="text-slate-700" />
        </div>

        <div>
          <h3 className="font-semibold text-slate-900">
            Upload document
          </h3>

          <p className="text-sm text-slate-500">
            PDF, DOCX, or TXT up to 10 MB
          </p>
        </div>
      </div>

      <div
        onClick={() => inputRef.current?.click()}
        className="border-2 border-dashed border-slate-200 rounded-xl p-8 text-center cursor-pointer hover:border-slate-400 hover:bg-slate-50 transition"
      >
        <FileUp className="mx-auto text-slate-400 mb-3" size={28} />

        {file ? (
          <>
            <p className="font-medium text-slate-800">
              {file.name}
            </p>

            <p className="text-sm text-slate-500 mt-1">
              {(file.size / 1024 / 1024).toFixed(2)} MB
            </p>
          </>
        ) : (
          <>
            <p className="font-medium text-slate-700">
              Choose a document
            </p>

            <p className="text-sm text-slate-500 mt-1">
              Click here to browse your files
            </p>
          </>
        )}

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={handleFileChange}
          className="hidden"
        />
      </div>

      {error && (
        <div className="mt-4 rounded-xl bg-red-50 border border-red-100 px-4 py-3 text-sm text-red-600">
          {error}
        </div>
      )}

      {message && (
        <div className="mt-4 rounded-xl bg-green-50 border border-green-100 px-4 py-3 text-sm text-green-700">
          {message}
        </div>
      )}

      <button
        onClick={handleUpload}
        disabled={!file || uploading}
        className="w-full mt-4 bg-slate-900 text-white py-3 rounded-xl font-medium hover:bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed transition"
      >
        {uploading ? "Uploading..." : "Upload document"}
      </button>
    </div>
  );
}

export default UploadDocument;