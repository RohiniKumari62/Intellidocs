import { useState } from "react";
import { supabase } from "../lib/supabaseClient";


export default function Auth() {
    const [isLogin, setIsLogin] = useState(true);

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");


    const handleSubmit = async (event) => {
        event.preventDefault();

        setError("");
        setMessage("");
        setLoading(true);

        try {
            if (isLogin) {
                const { error } =
                    await supabase.auth.signInWithPassword({
                        email,
                        password
                    });

                if (error) {
                    throw error;
                }

                setMessage("Login successful.");
            } else {
                const { data, error } =
                    await supabase.auth.signUp({
                        email,
                        password
                    });

                if (error) {
                    throw error;
                }

                if (!data.session) {
                    setMessage(
                        "Account created. Please confirm your email before logging in."
                    );
                } else {
                    setMessage("Account created successfully.");
                }
            }
        } catch (error) {
            setError(
                error.message ||
                "Authentication failed."
            );
        } finally {
            setLoading(false);
        }
    };


    return (
        <div className="min-h-screen bg-slate-50 flex items-center justify-center px-4">

            <div className="w-full max-w-md">

                <div className="bg-white border border-slate-200 rounded-2xl shadow-sm p-8">

                    <div className="mb-8">

                        <h1 className="text-3xl font-bold text-slate-900">
                            IntelliDocs
                        </h1>

                        <p className="text-slate-500 mt-2">
                            Document Q&A powered by RAG
                        </p>

                    </div>


                    <div className="flex border-b border-slate-200 mb-6">

                        <button
                            type="button"
                            onClick={() => {
                                setIsLogin(true);
                                setError("");
                                setMessage("");
                            }}
                            className={`flex-1 pb-3 text-sm font-medium ${
                                isLogin
                                    ? "text-slate-900 border-b-2 border-slate-900"
                                    : "text-slate-500"
                            }`}
                        >
                            Login
                        </button>


                        <button
                            type="button"
                            onClick={() => {
                                setIsLogin(false);
                                setError("");
                                setMessage("");
                            }}
                            className={`flex-1 pb-3 text-sm font-medium ${
                                !isLogin
                                    ? "text-slate-900 border-b-2 border-slate-900"
                                    : "text-slate-500"
                            }`}
                        >
                            Sign Up
                        </button>

                    </div>


                    <form
                        onSubmit={handleSubmit}
                        className="space-y-5"
                    >

                        <div>

                            <label className="block text-sm font-medium text-slate-700 mb-2">
                                Email
                            </label>

                            <input
                                type="email"
                                value={email}
                                onChange={(event) =>
                                    setEmail(event.target.value)
                                }
                                placeholder="you@example.com"
                                required
                                className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-slate-500"
                            />

                        </div>


                        <div>

                            <label className="block text-sm font-medium text-slate-700 mb-2">
                                Password
                            </label>

                            <input
                                type="password"
                                value={password}
                                onChange={(event) =>
                                    setPassword(event.target.value)
                                }
                                placeholder="Enter your password"
                                required
                                minLength={6}
                                className="w-full rounded-lg border border-slate-300 px-4 py-3 outline-none focus:border-slate-500"
                            />

                        </div>


                        {error && (
                            <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
                                {error}
                            </div>
                        )}


                        {message && (
                            <div className="rounded-lg bg-green-50 border border-green-200 px-4 py-3 text-sm text-green-700">
                                {message}
                            </div>
                        )}


                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full rounded-lg bg-slate-900 text-white py-3 font-medium hover:bg-slate-800 disabled:opacity-50"
                        >
                            {loading
                                ? "Please wait..."
                                : isLogin
                                    ? "Login"
                                    : "Create account"}
                        </button>

                    </form>

                </div>

            </div>

        </div>
    );
}