import { createClient } from "@supabase/supabase-js";

// The backend serves these at /config.js, so keys are set once, on the server.
export const config = window.INTELLIDOCS ?? null;
export const supabase = config && createClient(config.supabaseUrl, config.supabaseKey);
