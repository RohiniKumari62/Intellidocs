import os

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client
from dotenv import load_dotenv


load_dotenv(override=True)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY")

if not SUPABASE_URL:
    raise ValueError("SUPABASE_URL is not set in the environment")

if not SUPABASE_PUBLISHABLE_KEY:
    raise ValueError(
        "SUPABASE_PUBLISHABLE_KEY is not set in the environment"
    )


supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    access_token = credentials.credentials

    try:
        response = supabase.auth.get_user(access_token)
        user = response.user

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )

        return user

    except HTTPException:
        raise

    except Exception as error:
        print(f"Authentication error: {error}")

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token"
        )