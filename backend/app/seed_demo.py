import json
from sqlalchemy import select
from app.main import Base, engine, SessionLocal, User, UserRole, passwords, Category, Business, StoreLocation, Offer, PuzzleCampaign

DEMO_USERS=[
    ("buyer@bonusfera.demo","Покупатель Демо","BuyerDemo2026!",UserRole.buyer),
    ("buyer2@bonusfera.demo","Покупатель Демо 2","BuyerTwoDemo2026!",UserRole.buyer),
    ("business@bonusfera.demo","Магазин Демо","BusinessDemo2026!",UserRole.business),
    ("partner@bonusfera.demo","Партнёр Демо","PartnerDemo2026!",UserRole.partner),
    ("admin@bonusfera.demo","Администратор Демо","AdminDemo2026!",UserRole.admin),
]
CATEGORIES=[
    ("grocery","Продукты","🛒"),
    ("pharmacy","Аптеки","💊"),
    ("services","Услуги","🧰"),
]
BUSINESSES=[
    ("demo-grocery","Пятёрочка — DEMO","Синтетическая карточка магазина для проверки сценария пазла.","grocery","Тестовая торговая точка"),
    ("demo-pharmacy","Живика — DEMO","Синтетическая карточка аптеки для проверки сценария пазла.","pharmacy","Тестовая аптека"),
    ("demo-services","Сервис рядом — DEMO","Вымышленный партнёрский сервис для демонстрации комбинированных предложений.","services","Тестовая точка услуг"),
]
OFFERS=[
    ("demo-grocery","Пробная покупка продуктов","Выполни демонстрационное задание в тестовой торговой точке. Реальная покупка не требуется.", "points",50),
    ("demo-pharmacy","Задание аптеки","Посмотри карточку предложения и отметь этап пазла в демо-режиме.", "points",40),
    ("demo-services","Финальный элемент пазла","Заверши третий тестовый этап и получи виртуальные баллы.", "points",60),
]
PUZZLE={
    "slug":"demo-city-puzzle",
    "title":"Собери свой пазл покупок",
    "description":"Собери три элемента в разных категориях: продукты, аптека и услуги. В демонстрации за полный набор начисляется виртуальное вознаграждение. Это не реальный кэшбэк и не предложение названных брендов.",
    "reward_type":"points",
    "reward_value":150,
    "required_businesses":["demo-grocery","demo-pharmacy","demo-services"],
}
def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for email,name,pwd,role in DEMO_USERS:
            if not db.scalar(select(User).where(User.email==email)):
                db.add(User(email=email,full_name=name,password_hash=passwords.hash(pwd),role=role))
        db.flush()
        business_user=db.scalar(select(User).where(User.email=="business@bonusfera.demo"))
        category_map={}
        for slug,name,icon in CATEGORIES:
            obj=db.scalar(select(Category).where(Category.slug==slug))
            if not obj:
                obj=Category(slug=slug,name=name,icon=icon);db.add(obj);db.flush()
            category_map[slug]=obj
        business_map={}
        for slug,name,description,category_slug,location_name in BUSINESSES:
            obj=db.scalar(select(Business).where(Business.slug==slug))
            if not obj:
                obj=Business(slug=slug,name=name,description=description,category=category_map[category_slug],owner_user_id=business_user.id);db.add(obj);db.flush()
            business_map[slug]=obj
            if not db.scalar(select(StoreLocation).where(StoreLocation.business_id==obj.id)):
                db.add(StoreLocation(business_id=obj.id,name=location_name,city="Демо-город",address="Тестовый адрес, DEMO"))
        for slug,title,description,reward_type,reward_value in OFFERS:
            business=business_map[slug]
            if not db.scalar(select(Offer).where(Offer.business_id==business.id,Offer.title==title)):
                db.add(Offer(business_id=business.id,title=title,description=description,reward_type=reward_type,reward_value=reward_value))
        if not db.scalar(select(PuzzleCampaign).where(PuzzleCampaign.slug==PUZZLE["slug"])):
            db.add(PuzzleCampaign(**{**PUZZLE,"required_businesses":json.dumps(PUZZLE["required_businesses"],ensure_ascii=False)}))
        db.commit()
    print("DEMO-пользователи, каталог и пазл созданы. Только локальная тестовая среда.")
if __name__=="__main__": main()
