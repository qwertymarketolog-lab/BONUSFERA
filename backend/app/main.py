from datetime import datetime, timedelta, timezone
from enum import Enum
import jwt
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from pydantic_settings import BaseSettings
from pwdlib import PasswordHash
from sqlalchemy import create_engine, String, Boolean, DateTime, Enum as SAEnum, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://bonusfera:bonusfera_demo_only@localhost:5432/bonusfera"
    jwt_secret: str = "local-demo-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    cors_origins: str = "http://localhost:3000"
    class Config:
        env_file = ".env"
settings = Settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, autoflush=False, autocommit=False)
class Base(DeclarativeBase): pass
class UserRole(str, Enum):
    buyer="buyer"; business="business"; partner="partner"; admin="admin"
class User(Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(primary_key=True)
    email: Mapped[str]=mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str]=mapped_column(String(160))
    password_hash: Mapped[str]=mapped_column(String(255))
    role: Mapped[UserRole]=mapped_column(SAEnum(UserRole, name="user_role"), default=UserRole.buyer)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
passwords=PasswordHash.recommended()
bearer=HTTPBearer()
def db_session():
    db=SessionLocal()
    try: yield db
    finally: db.close()
def token_for(user_id: int):
    exp=datetime.now(timezone.utc)+timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub":str(user_id),"exp":exp},settings.jwt_secret,algorithm=settings.jwt_algorithm)
def current_user(credentials: HTTPAuthorizationCredentials=Depends(bearer), db: Session=Depends(db_session)):
    try: uid=int(jwt.decode(credentials.credentials,settings.jwt_secret,algorithms=[settings.jwt_algorithm])["sub"])
    except (jwt.PyJWTError,ValueError,KeyError): raise HTTPException(401,"Недействительный токен")
    user=db.get(User,uid)
    if not user or not user.is_active: raise HTTPException(401,"Учётная запись недоступна")
    return user
class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str
    password: str
class LoginIn(BaseModel):
    email: EmailStr
    password: str
def public_user(user):
    return {"id":user.id,"email":user.email,"full_name":user.full_name,"role":user.role.value,"is_active":user.is_active}
app=FastAPI(title="БОНУСФЕРА API",version="0.1.0",description="Демонстрационный API. Не использовать для реальных платежей и персональных данных.")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.cors_origins.split(",")],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
@app.get("/health")
def health(): return {"status":"ok","режим":"демонстрационный"}
@app.post("/api/v1/auth/register",status_code=201)
def register(data:RegisterIn,db:Session=Depends(db_session)):
    if len(data.password)<10: raise HTTPException(400,"Пароль должен содержать не менее 10 символов")
    if len(data.full_name.strip())<2: raise HTTPException(400,"Укажите имя")
    email=data.email.lower()
    if db.scalar(select(User).where(User.email==email)): raise HTTPException(409,"Email уже зарегистрирован")
    user=User(email=email,full_name=data.full_name.strip(),password_hash=passwords.hash(data.password),role=UserRole.buyer)
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token":token_for(user.id),"token_type":"bearer","user":public_user(user)}
@app.post("/api/v1/auth/login")
def login(data:LoginIn,db:Session=Depends(db_session)):
    user=db.scalar(select(User).where(User.email==data.email.lower()))
    if not user or not user.is_active or not passwords.verify(data.password,user.password_hash):
        raise HTTPException(401,"Неверный email или пароль")
    return {"access_token":token_for(user.id),"token_type":"bearer","user":public_user(user)}
@app.get("/api/v1/auth/me")
def me(user:User=Depends(current_user)): return public_user(user)
@app.get("/")
def root(): return {"project":"БОНУСФЕРА","docs":"/docs"}
