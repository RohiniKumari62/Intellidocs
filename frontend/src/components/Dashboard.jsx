import { useEffect, useState } from "react";
import { supabase } from "../lib/supabaseClient";


const API_URL = import.meta.env.VITE_API_URL;


export default function Dashboard({ session }) {

    const [documents, setDocuments] = useState([]);

    const [loading, setLoading] = useState(true);

    const [uploading, setUploading] = useState(false);

    const [message, setMessage] = useState("");

    const [error, setError] = useState("");


    const loadDocuments = async () => {

        setLoading(true);
        setError("");

        try {

            const response =
                await fetch(`${API_URL}/documents/`, {
                    headers: {
                        Authorization:
                            `Bearer ${session.access_token}`
                    }
                });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail ||
                    "Failed to load documents"
                );
            }

            setDocuments(data.documents || []);

        } catch (error) {

            setError(
                error.message ||
                "Failed to load documents"
            );

        } finally {

            setLoading(false);

        }
    };


    useEffect(() => {

        loadDocuments();

    }, []);


    const handleUpload = async (event) => {

        const file =
            event.target.files?.[0];

        if (!file) {
            return;
        }

        setUploading(true);
        setMessage("");
        setError("");

        try {

            const formData =
                new FormData();

            formData.append(
                "file",
                file
            );


            const response =
                await fetch(`${API_URL}/upload/`, {
                    method: "POST",

                    headers: {
                        Authorization:
                            `Bearer ${session.access_token}`
                    },

                    body: formData
                });


            const data =
                await response.json();


            if (!response.ok) {

                throw new Error(
                    data.detail ||
                    "Upload failed"
                );

            }


            setMessage(
                "Document uploaded successfully."
            );

            await loadDocuments();

        } catch (error) {

            setError(
                error.message ||
                "Upload failed"
            );

        } finally {

            setUploading(false);

            event.target.value = "";

        }
    };


    const handleLogout = async () => {

        await supabase.auth.signOut();

    };


    return (
        <div className="min-h-screen bg-slate-50">

            <header className="border-b border-slate-200 bg-white">

                <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">

                    <div>

                        <h1 className="text-xl font-bold text-slate-900">
                            IntelliDocs
                        </h1>

                        <p className="text-xs text-slate-500">
                            Document Q&A Platform
                        </p>

                    </div>


                    <div className="flex items-center gap-4">

                        <span className="text-sm text-slate-600">
                            {session.user.email}
                        </span>

                        <button
                            onClick={handleLogout}
                            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                        >
                            Logout
                        </button>

                    </div>

                </div>

            </header>


            <main className="max-w-6xl mx-auto px-6 py-8">

                <div className="mb-8">

                    <h2 className="text-2xl font-bold text-slate-900">
                        Your Documents
                    </h2>

                    <p className="text-slate-500 mt-1">
                        Upload documents and use them with IntelliDocs.
                    </p>

                </div>


                <div className="bg-white border border-slate-200 rounded-2xl p-6 mb-8">

                    <h3 className="font-semibold text-slate-900 mb-2">
                        Upload document
                    </h3>

                    <p className="text-sm text-slate-500 mb-4">
                        Supported formats: PDF, DOCX, TXT. Maximum size: 10 MB.
                    </p>


                    <label className="inline-flex items-center cursor-pointer">

                        <span className="rounded-lg bg-slate-900 text-white px-5 py-3 text-sm font-medium hover:bg-slate-800">
                            {uploading
                                ? "Uploading..."
                                : "Choose document"}
                        </span>

                        <input
                            type="file"
                            accept=".pdf,.docx,.txt"
                            onChange={handleUpload}
                            disabled={uploading}
                            className="hidden"
                        />

                    </label>

                </div>


                {message && (
                    <div className="mb-6 rounded-lg bg-green-50 border border-green-200 px-4 py-3 text-sm text-green-700">
                        {message}
                    </div>
                )}


                {error && (
                    <div className="mb-6 rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
                        {error}
                    </div>
                )}


                <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden">

                    <div className="px-6 py-4 border-b border-slate-200">

                        <h3 className="font-semibold text-slate-900">
                            Uploaded Documents
                        </h3>

                    </div>


                    {loading ? (

                        <div className="p-8 text-center text-slate-500">
                            Loading documents...
                        </div>

                    ) : documents.length === 0 ? (

                        <div className="p-8 text-center">

                            <p className="text-slate-600">
                                No documents uploaded yet.
                            </p>

                            <p className="text-sm text-slate-400 mt-1">
                                Upload your first PDF, DOCX, or TXT file.
                            </p>

                        </div>

                    ) : (

                        <div className="divide-y divide-slate-100">

                            {documents.map((document) => (

                                <div
                                    key={document.id}
                                    className="px-6 py-4 flex items-center justify-between"
                                >

                                    <div>

                                        <p className="font-medium text-slate-900">
                                            {document.original_filename}
                                        </p>

                                        <p className="text-sm text-slate-500 mt-1">
                                            {document.file_type.toUpperCase()} •{" "}
                                            {(document.file_size / 1024).toFixed(1)} KB
                                        </p>

                                    </div>


                                    <span className="text-xs rounded-full bg-green-50 text-green-700 px-3 py-1">
                                        Uploaded
                                    </span>

                                </div>

                            ))}

                        </div>

                    )}

                </div>

            </main>

        </div>
    );
}