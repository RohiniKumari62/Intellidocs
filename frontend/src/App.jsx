import { useEffect, useState } from "react";

import { supabase } from "./lib/supabaseClient";

import Auth from "./components/Auth";
import Dashboard from "./components/Dashboard";


function App() {

    const [session, setSession] = useState(null);

    const [loading, setLoading] = useState(true);


    useEffect(() => {

        supabase.auth.getSession()
            .then(({ data }) => {

                setSession(data.session);

                setLoading(false);

            });


        const {
            data: {
                subscription
            }
        } = supabase.auth.onAuthStateChange(
            (_event, newSession) => {

                setSession(newSession);

            }
        );


        return () => {

            subscription.unsubscribe();

        };

    }, []);


    if (loading) {

        return (
            <div className="min-h-screen flex items-center justify-center bg-slate-50">

                <p className="text-slate-500">
                    Loading IntelliDocs...
                </p>

            </div>
        );

    }


    if (!session) {

        return <Auth />;

    }


    return (
        <Dashboard
            session={session}
        />
    );
}


export default App;