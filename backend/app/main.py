from datetime import datetime, timedelta, timezone
from enum import Enum
import jwt
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, field_validator
from pydantic_settings import BaseSettings
from pwdlib import PasswordHash
from sqlalchemy import create_engine, String, Boolean, DateTime, Enum as SAEnum, ForeignKey, Integer, Text, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session, relationship

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://bonusfera:bonusfera_demo_only@localhost:5432/bonusfera"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    cors_origins: str = "http://localhost:3000"
    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if len(value) < 32 or value in {"replace-this-local-demo-secret-before-running", "local-demo-secret-change-me"}:
            raise ValueError("JWT_SECRET должен быть заменён на локальный секрет длиной не менее 32 символов")
        return value
    class Config: env_file = ".env"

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
class Category(Base):
    __tablename__="categories"
    id: Mapped[int]=mapped_column(primary_key=True)
    slug: Mapped[str]=mapped_column(String(80),unique=True,index=True)
    name: Mapped[str]=mapped_column(String(120))
    icon: Mapped[str]=mapped_column(String(16),default="🏷️")
class Business(Base):
    __tablename__="businesses"
    id: Mapped[int]=mapped_column(primary_key=True)
    slug: Mapped[str]=mapped_column(String(100),unique=True,index=True)
    name: Mapped[str]=mapped_column(String(180))
    description: Mapped[str]=mapped_column(Text,default="")
    category_id: Mapped[int]=mapped_column(ForeignKey("categories.id"))
    owner_user_id: Mapped[int]=mapped_column(ForeignKey("users.id"))
    demo_notice: Mapped[str]=mapped_column(String(240),default="Демонстрационный пример; партнёрство и интеграция не заявляются.")
    is_published: Mapped[bool]=mapped_column(Boolean,default=True)
    category: Mapped[Category]=relationship()
    locations: Mapped[list["StoreLocation"]]=relationship(back_populates="business")
class StoreLocation(Base):
    __tablename__="store_locations"
    id: Mapped[int]=mapped_column(primary_key=True)
    business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"))
    name: Mapped[str]=mapped_column(String(180))
    city: Mapped[str]=mapped_column(String(100),default="Демо-город")
    address: Mapped[str]=mapped_column(String(240),default="Тестовый адрес")
    is_demo: Mapped[bool]=mapped_column(Boolean,default=True)
    business: Mapped[Business]=relationship(back_populates="locations")
class Offer(Base):
    __tablename__="offers"
    id: Mapped[int]=mapped_column(primary_key=True)
    business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"))
    title: Mapped[str]=mapped_column(String(180))
    description: Mapped[str]=mapped_column(Text)
    reward_type: Mapped[str]=mapped_column(String(20),default="points")
    reward_value: Mapped[int]=mapped_column(Integer,default=0)
    is_published: Mapped[bool]=mapped_column(Boolean,default=True)
    demo_only: Mapped[bool]=mapped_column(Boolean,default=True)
    business: Mapped[Business]=relationship()
class PuzzleProgress(Base):
    __tablename__="puzzle_progress"
    __table_args__=(UniqueConstraint("user_id","campaign_id","business_slug",name="uq_puzzle_progress_user_campaign_stage"),)
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    campaign_id: Mapped[int]=mapped_column(ForeignKey("puzzle_campaigns.id"),index=True)
    business_slug: Mapped[str]=mapped_column(String(100))
    completed_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda: datetime.now(timezone.utc))
class PuzzleRewardGrant(Base):
    __tablename__="puzzle_reward_grants"
    __table_args__=(UniqueConstraint("user_id","campaign_id",name="uq_puzzle_reward_user_campaign"),)
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    campaign_id: Mapped[int]=mapped_column(ForeignKey("puzzle_campaigns.id"),index=True)
    reward_type: Mapped[str]=mapped_column(String(20),default="points")
    reward_value: Mapped[int]=mapped_column(Integer,default=0)
    granted_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda: datetime.now(timezone.utc))
    demo_only: Mapped[bool]=mapped_column(Boolean,default=True)
class PuzzleCampaign(Base):
    __tablename__="puzzle_campaigns"
    id: Mapped[int]=mapped_column(primary_key=True)
    slug: Mapped[str]=mapped_column(String(100),unique=True)
    title: Mapped[str]=mapped_column(String(180))
    description: Mapped[str]=mapped_column(Text)
    reward_type: Mapped[str]=mapped_column(String(20),default="points")
    reward_value: Mapped[int]=mapped_column(Integer,default=100)
    required_businesses: Mapped[str]=mapped_column(Text,default="[]")
    is_active: Mapped[bool]=mapped_column(Boolean,default=True)
    demo_only: Mapped[bool]=mapped_column(Boolean,default=True)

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
class LoginIn(BaseModel):
    email: EmailStr
    password: str
def public_user(user):
    return {"id":user.id,"email":user.email,"full_name":user.full_name,"role":user.role.value,"is_active":user.is_active}
app=FastAPI(title="БОНУСФЕРА API",version="0.2.0",description="Демонстрационный API. Не использовать для реальных платежей и персональных данных.")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.cors_origins.split(",")],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
@app.get("/health")
def health(): return {"status":"ok","режим":"демонстрационный"}
@app.post("/api/v1/auth/login")
def login(data:LoginIn,db:Session=Depends(db_session)):
    user=db.scalar(select(User).where(User.email==data.email.lower()))
    if not user or not user.is_active or not passwords.verify(data.password,user.password_hash):
        raise HTTPException(401,"Неверный email или пароль")
    return {"access_token":token_for(user.id),"token_type":"bearer","user":public_user(user)}
@app.get("/api/v1/auth/me")
def me(user:User=Depends(current_user)): return public_user(user)
@app.get("/api/v1/catalog")
def catalog(db:Session=Depends(db_session)):
    businesses=db.scalars(select(Business).where(Business.is_published.is_(True)).order_by(Business.name)).all()
    return [{"id":b.id,"slug":b.slug,"name":b.name,"description":b.description,"category":{"name":b.category.name,"icon":b.category.icon},"demo_notice":b.demo_notice,"locations":[{"id":x.id,"name":x.name,"city":x.city,"address":x.address} for x in b.locations]} for b in businesses]
@app.get("/api/v1/categories")
def categories(db:Session=Depends(db_session)):
    return [{"id":x.id,"slug":x.slug,"name":x.name,"icon":x.icon} for x in db.scalars(select(Category).order_by(Category.name)).all()]
@app.get("/api/v1/offers")
def offers(db:Session=Depends(db_session)):
    rows=db.scalars(select(Offer).where(Offer.is_published.is_(True)).order_by(Offer.id)).all()
    return [{"id":x.id,"title":x.title,"description":x.description,"reward_type":x.reward_type,"reward_value":x.reward_value,"demo_only":x.demo_only,"business":{"slug":x.business.slug,"name":x.business.name}} for x in rows]
@app.get("/api/v1/puzzles")
def puzzles(db:Session=Depends(db_session)):
    rows=db.scalars(select(PuzzleCampaign).where(PuzzleCampaign.is_active.is_(True))).all()
    return [{"id":x.id,"slug":x.slug,"title":x.title,"description":x.description,"reward_type":x.reward_type,"reward_value":x.reward_value,"required_businesses":__import__("json").loads(x.required_businesses),"demo_only":x.demo_only} for x in rows]
@app.get("/api/v1/puzzles/progress")
def puzzle_progress(user:User=Depends(current_user),db:Session=Depends(db_session)):
    if user.role != UserRole.buyer: raise HTTPException(403,"Прогресс доступен только тестовому покупателю")
    campaigns=db.scalars(select(PuzzleCampaign).where(PuzzleCampaign.is_active.is_(True)).order_by(PuzzleCampaign.id)).all()
    result=[]
    for campaign in campaigns:
        required=__import__("json").loads(campaign.required_businesses)
        rows=db.scalars(select(PuzzleProgress).where(PuzzleProgress.user_id==user.id,PuzzleProgress.campaign_id==campaign.id)).all()
        completed=sorted({row.business_slug for row in rows})
        grant=db.scalar(select(PuzzleRewardGrant).where(PuzzleRewardGrant.user_id==user.id,PuzzleRewardGrant.campaign_id==campaign.id))
        result.append({"campaign_slug":campaign.slug,"title":campaign.title,"required_businesses":required,"completed_businesses":completed,"completed_count":len(completed),"total_count":len(required),"is_completed":bool(required) and len(set(required).intersection(completed))==len(set(required)),"reward":({"type":grant.reward_type,"value":grant.reward_value,"demo_only":grant.demo_only} if grant else None)})
    return result
@app.post("/api/v1/puzzles/{campaign_slug}/steps/{business_slug}/demo-complete")
def complete_puzzle_step(campaign_slug:str,business_slug:str,user:User=Depends(current_user),db:Session=Depends(db_session)):
    if user.role != UserRole.buyer: raise HTTPException(403,"Этапы пазла доступны только тестовому покупателю")
    campaign=db.scalar(select(PuzzleCampaign).where(PuzzleCampaign.slug==campaign_slug,PuzzleCampaign.is_active.is_(True)))
    if not campaign: raise HTTPException(404,"Активная кампания не найдена")
    required=__import__("json").loads(campaign.required_businesses)
    if campaign.reward_type != "points" or campaign.reward_value < 0:
        raise HTTPException(409,"Для DEMO-пазла разрешены только неотрицательные виртуальные баллы")
    if business_slug not in required: raise HTTPException(400,"Этот элемент не входит в кампанию")
    existing=db.scalar(select(PuzzleProgress).where(PuzzleProgress.user_id==user.id,PuzzleProgress.campaign_id==campaign.id,PuzzleProgress.business_slug==business_slug))
    if not existing:
        db.add(PuzzleProgress(user_id=user.id,campaign_id=campaign.id,business_slug=business_slug))
        try: db.commit()
        except IntegrityError: db.rollback()
    completed_rows=db.scalars(select(PuzzleProgress).where(PuzzleProgress.user_id==user.id,PuzzleProgress.campaign_id==campaign.id)).all()
    completed={row.business_slug for row in completed_rows}
    is_completed=bool(required) and set(required).issubset(completed)
    grant=db.scalar(select(PuzzleRewardGrant).where(PuzzleRewardGrant.user_id==user.id,PuzzleRewardGrant.campaign_id==campaign.id))
    if is_completed and not grant:
        db.add(PuzzleRewardGrant(user_id=user.id,campaign_id=campaign.id,reward_type=campaign.reward_type,reward_value=campaign.reward_value,demo_only=True))
        try: db.commit()
        except IntegrityError: db.rollback()
        grant=db.scalar(select(PuzzleRewardGrant).where(PuzzleRewardGrant.user_id==user.id,PuzzleRewardGrant.campaign_id==campaign.id))
    else:
        db.commit()
    return {"campaign_slug":campaign.slug,"completed_businesses":sorted(completed),"completed_count":len(completed),"total_count":len(required),"is_completed":is_completed,"reward":({"type":grant.reward_type,"value":grant.reward_value,"demo_only":grant.demo_only} if grant else None),"demo_only":True,"message":"Тестовый этап отмечен. Это не подтверждение покупки."}
@app.get("/api/v1/business/me")
def business_me(user:User=Depends(current_user),db:Session=Depends(db_session)):
    if user.role != UserRole.business: raise HTTPException(403,"Доступно только тестовому аккаунту бизнеса")
    rows=db.scalars(select(Business).where(Business.owner_user_id==user.id).order_by(Business.id)).all()
    return {"account":public_user(user),"businesses":[{"id":b.id,"name":b.name,"locations":len(b.locations),"offers":len(db.scalars(select(Offer).where(Offer.business_id==b.id)).all())} for b in rows]}
@app.get("/")
def root(): return {"project":"БОНУСФЕРА","docs":"/docs","режим":"DEMO/TEST"}
