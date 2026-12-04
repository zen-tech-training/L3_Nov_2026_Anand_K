from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
import httpx

from datetime import datetime, timedelta, timezone
import jwt
from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pydantic import BaseModel
from pwdlib import PasswordHash

from app.auth import authenticate_user
from app.config import settings
from app.schemas import AgentRequest, LoginRequest, ApprovalRequest


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Reuse HTTP connections
    app.state.http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(
            settings.REQUEST_TIMEOUT
        )
    )

    yield

    await app.state.http_client.aclose()

# JWT Configuration
SECRET_KEY = "hdbc_banking_app"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing
password_hash = PasswordHash.recommended()

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Dummy user database
fake_users_db = {
    "tom": {
        "username": "tom",
        "email": "tom@gmail.com",
        "hashed_password": password_hash.hash("tom123"),
        "customer_id": 111,
        "is_active": True
    },
    "jerry": {
        "username": "jerry",
        "email": "jerry@gmail.com",
        "hashed_password": password_hash.hash("jerry123"),
        "customer_id": 222,
        "is_active": True
    }
}

# Request model
class LoginRequest(BaseModel):
    username: str
    password: str


app = FastAPI(
    title="AI API Gateway",
    description="Authentication and routing gateway for AI agents",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # or ["*"] for all origins
    allow_credentials=True,
    allow_methods=["*"],            # or ["GET", "POST", ...]
    allow_headers=["*"],            # or specific headers
)

@app.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "service": "api-gateway"
    }

@app.post("/api/auth/login")
async def login(
        request: LoginRequest
):
    print(f'Login called: {request}')

    user = fake_users_db.get(request.username)

    if not user or not password_hash.verify(
        request.password,
        user["hashed_password"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    access_token = create_access_token(
        data={"sub": user["username"]}
    )
    print(f'access_token: {access_token}')
    return {
        "token": access_token,
        "token_type": "bearer",
        "success": True,
        "message": "Login successful"
    }


# Generate JWT token
def create_access_token(data: dict, expires_delta=None):
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt


# Validate JWT token
def verify_token(token: str):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")

        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        return username

    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or expired",
            headers={"WWW-Authenticate": "Bearer"}
        )

# Get current authenticated user
def get_current_user(token: str = Depends(oauth2_scheme)):

    username = verify_token(token)

    user = fake_users_db.get(username)
    print(f'user received: {user}')
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    return user

@app.post("/banking/approval")
async def forward_to_approval(
    payload: ApprovalRequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):

    print(f'current_user: {current_user}')
    print(f'payload: {payload}')

    coordinator_url = (
        f"{settings.AI_COORDINATOR_URL}/approval"
    )
    print(f'coordinator_url: {coordinator_url}')

    # Prepare request for AI Coordinator
    coordinator_payload = {
        "user_context": {
            "user_id": current_user["username"],
            "email": current_user["email"],
            "is_active": current_user["is_active"],
            "customer_id": current_user["customer_id"]
        },
        "approved": payload.approved
    }
    try:

        client = request.app.state.http_client
        print(f'coordinator_url: {coordinator_url}')
        response = await client.post(
            coordinator_url,
            json=coordinator_payload,
            headers={
                "X-Internal-Service": "api-gateway"
            }
        )

        response.raise_for_status()

        return response.json()

    except httpx.TimeoutException:

        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI Coordinator timed out"
        )

    except httpx.HTTPStatusError as exc:

        raise HTTPException(
            status_code=exc.response.status_code,
            detail="AI Coordinator returned an error"
        )

    except httpx.RequestError:

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to connect to AI Coordinator"
        )

@app.post("/banking/chatbot")
async def forward_to_ai_coordinator(
    payload: AgentRequest,
    request: Request,
    current_user: dict = Depends(get_current_user)
):

    print(f'current_user: {current_user}')
    print(f'payload: {payload}')

    coordinator_url = (
        f"{settings.AI_COORDINATOR_URL}/chatbot"
    )
    print(f'coordinator_url: {coordinator_url}')

    # Prepare request for AI Coordinator
    coordinator_payload = {
        "user_context": {
            "user_id": current_user["username"],
            "email": current_user["email"],
            "is_active": current_user["is_active"],
            "customer_id": current_user["customer_id"]
        },
        "message": payload.message
    }
    try:

        client = request.app.state.http_client
        print(f'coordinator_url: {coordinator_url}')
        response = await client.post(
            coordinator_url,
            json=coordinator_payload,
            headers={
                "X-Internal-Service": "api-gateway"
            }
        )

        response.raise_for_status()

        return response.json()

    except httpx.TimeoutException:

        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI Coordinator timed out"
        )

    except httpx.HTTPStatusError as exc:

        raise HTTPException(
            status_code=exc.response.status_code,
            detail="AI Coordinator returned an error"
        )

    except httpx.RequestError:

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to connect to AI Coordinator"
        )

# How to start API Gateway?
# py -m uvicorn app.main:app --reload --port 6001
