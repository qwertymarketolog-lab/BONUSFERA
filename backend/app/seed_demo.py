from sqlalchemy import select
from app.main import Base, engine, SessionLocal, User, UserRole, passwords
DEMO=[("buyer@bonusfera.demo","Покупатель Демо","BuyerDemo2026!",UserRole.buyer),("business@bonusfera.demo","Магазин Демо","BusinessDemo2026!",UserRole.business),("partner@bonusfera.demo","Партнёр Демо","PartnerDemo2026!",UserRole.partner),("admin@bonusfera.demo","Администратор Демо","AdminDemo2026!",UserRole.admin)]
def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for email,name,pwd,role in DEMO:
            if not db.scalar(select(User).where(User.email==email)):
                db.add(User(email=email,full_name=name,password_hash=passwords.hash(pwd),role=role))
        db.commit()
    print("Демо-аккаунты созданы. Только локальная среда.")
if __name__=="__main__": main()
