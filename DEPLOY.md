# Put IntelliDocs online with Railway

One Railway service runs the website and the server together. Allow about 20 minutes.
Keep every key out of chats, screenshots and GitHub.

## 1. GitHub
Create a repository and upload this folder's contents. `Dockerfile` must be at the top level.
Check that no `.env` file is included.

## 2. Supabase
Use your current IntelliDocs project or create one at supabase.com. Note three things:
- **Project URL** and **publishable key**: Project Settings > API Keys
- **Database address**: Connect > **Session pooler**. Replace `[YOUR-PASSWORD]` with your database password.
  If the password has symbols such as `@` or `#`, reset it to letters and numbers.

## 3. AI key
Create a key at console.groq.com/keys.

## 4. Railway
1. At railway.com choose **New Project > Deploy from GitHub repo** and pick the repository.
2. Open the service's **Variables** and add:

   | Name | Value |
   |---|---|
   | `SUPABASE_URL` | Project URL |
   | `SUPABASE_PUBLISHABLE_KEY` | Publishable key |
   | `DATABASE_URL` | Session pooler address |
   | `LLM_API_KEY` | Groq key |
   | `GUEST_LOGIN` | `true` to let recruiters try it without an account |

3. Add a **Volume** to the service with the mount path `/data`. Without it, uploads disappear at every update.
4. In **Settings > Networking** choose **Generate Domain**. This is your public link.

## 5. Tell Supabase about the link
In **Authentication > URL Configuration**, set **Site URL** to the Railway link and add it under **Redirect URLs**.
Confirmation and password emails won't work without this.
For guest access, also turn on **Anonymous sign-ins** in the Authentication sign-in settings.
Supabase's built-in email sending is meant for testing and is tightly limited. Connect your own email service
(SMTP) before inviting many people.

## 6. Check it
Open the link, choose **Try it without an account**, then **Use a sample handbook**, and ask a question.

## If something goes wrong

| What you see | Likely cause |
|---|---|
| Deploy fails its health check | A variable is missing, or `DATABASE_URL` is the direct address instead of the session pooler |
| "The AI service couldn't answer" | Wrong `LLM_API_KEY`, or the model was retired. Set `LLM_MODEL` to a current one |
| "The AI service is busy" | Free AI limit reached. Wait or upgrade |
| Service restarts while reading files | Not enough memory. The app needs around 400 MB, more with large files |
| Documents say "Upload it again" after an update | The volume isn't mounted at `/data` |
