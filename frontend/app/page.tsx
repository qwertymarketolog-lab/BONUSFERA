"use client";
import { FormEvent, useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
type User = { id:number; email:string; full_name:string; role:string; is_active:boolean };
type Business = { id:number; slug:string; name:string; description:string; category:{name:string;icon:string}; demo_notice:string; locations:{id:number;name:string;city:string;address:string}[] };
type Offer = { id:number; title:string; description:string; reward_type:string; reward_value:number; business:{slug:string;name:string} };
type Puzzle = { id:number; slug:string; title:string; description:string; reward_type:string; reward_value:number; required_businesses:string[] };
type BusinessStats = {account:User;businesses:{id:number;name:string;locations:number;offers:number}[]};
type PuzzleProgress = {campaign_slug:string;title:string;required_businesses:string[];completed_businesses:string[];completed_count:number;total_count:number;is_completed:boolean;reward:{type:string;value:number;demo_only:boolean}|null};
export default function Home(){
  const [email,setEmail]=useState("buyer@bonusfera.demo");
  const [password,setPassword]=useState("BuyerDemo2026!");
  const [user,setUser]=useState<User|null>(null);
  const [token,setToken]=useState("");
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [businesses,setBusinesses]=useState<Business[]>([]);
  const [offers,setOffers]=useState<Offer[]>([]);
  const [puzzles,setPuzzles]=useState<Puzzle[]>([]);
  const [puzzleProgress,setPuzzleProgress]=useState<PuzzleProgress[]>([]);
  const [puzzleBusy,setPuzzleBusy]=useState("");
  const [businessStats,setBusinessStats]=useState<BusinessStats|null>(null);
  const [catalogError,setCatalogError]=useState("");
  useEffect(()=>{ Promise.all([
    fetch(`${API}/catalog`).then(r=>{if(!r.ok)throw new Error("Каталог недоступен");return r.json()}),
    fetch(`${API}/offers`).then(r=>{if(!r.ok)throw new Error("Предложения недоступны");return r.json()}),
    fetch(`${API}/puzzles`).then(r=>{if(!r.ok)throw new Error("Пазлы недоступны");return r.json()})
  ]).then(([b,o,p])=>{setBusinesses(b);setOffers(o);setPuzzles(p)}).catch(e=>setCatalogError(e instanceof Error?e.message:"Нет связи с API")); },[]);
  async function signIn(event:FormEvent){
    event.preventDefault();setBusy(true);setError("");setBusinessStats(null);
    try{
      const response=await fetch(`${API}/auth/login`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})});
      const data=await response.json();if(!response.ok)throw new Error(data.detail||"Не удалось войти");
      const auth=data as {access_token:string;user:User};
      const profile=await fetch(`${API}/auth/me`,{headers:{Authorization:`Bearer ${auth.access_token}`}});
      if(!profile.ok)throw new Error("Не удалось загрузить профиль");
      const me=await profile.json() as User;setUser(me);setToken(auth.access_token);
      if(me.role==="buyer"){
        const progressResponse=await fetch(API+"/puzzles/progress",{headers:{Authorization:"Bearer "+auth.access_token}});
        if(progressResponse.ok)setPuzzleProgress(await progressResponse.json());
      }
      if(me.role==="business"){
        const response=await fetch(`${API}/business/me`,{headers:{Authorization:`Bearer ${auth.access_token}`}});
        if(response.ok)setBusinessStats(await response.json());
      }
    }catch(e){setError(e instanceof Error?e.message:"Ошибка соединения с API");}
    finally{setBusy(false);}
  }
  async function completePuzzleStep(campaignSlug:string,businessSlug:string){
    if(!token||user?.role!=="buyer")return;
    const key=campaignSlug+":"+businessSlug;setPuzzleBusy(key);setError("");
    try{
      const response=await fetch(API+"/puzzles/"+campaignSlug+"/steps/"+businessSlug+"/demo-complete",{method:"POST",headers:{Authorization:"Bearer "+token}});
      const data=await response.json();if(!response.ok)throw new Error(data.detail||"Не удалось отметить элемент");
      const refreshed=await fetch(API+"/puzzles/progress",{headers:{Authorization:"Bearer "+token}});
      if(!refreshed.ok)throw new Error("Не удалось обновить прогресс");
      setPuzzleProgress(await refreshed.json());
    }catch(e){setError(e instanceof Error?e.message:"Ошибка операции");}
    finally{setPuzzleBusy("");}
  }
  function signOut(){setUser(null);setToken("");setBusinessStats(null);setPuzzleProgress([]);}
  return <main className="page">
    <header><div className="brand"><b>Б</b> БОНУСФЕРА</div><span className="demo">DEMO / TEST</span></header>
    <section className="hero"><small>ЭКОСИСТЕМА ВЫГОДНЫХ ПОКУПОК</small><h1>Собирай выгоду.<br/><em>Элемент за элементом.</em></h1><p>Каталог магазинов и услуг, предложения и игровые механики лояльности — в одном демонстрационном кабинете.</p>
    {user?<div className="signed"><strong>Кабинет открыт</strong><span>{user.full_name} · {user.role}</span><span>{user.email}</span><button onClick={signOut}>Выйти</button></div>:<form className="login" onSubmit={signIn}><h2>Вход в тестовый кабинет</h2><label>Email<input type="email" value={email} onChange={e=>setEmail(e.target.value)} required/></label><label>Пароль<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></label><button disabled={busy}>{busy?"Входим…":"Войти"}</button>{error&&<p className="error">{error}</p>}<small>Покупатель: buyer@bonusfera.demo / BuyerDemo2026!</small><small>Бизнес: business@bonusfera.demo / BusinessDemo2026!</small></form>}
    <a className="api" href="http://localhost:8000/docs">Документация API ↗</a></section>
    {user?.role==="buyer"&&<section className="cabinet"><small>ЛИЧНЫЙ КАБИНЕТ</small><h2>Привет, {user.full_name}!</h2><p>Здесь будут твои собранные пазлы, история начислений, избранное и дисконтные карты. Сейчас доступен просмотр DEMO-каталога и кампании.</p></section>}
    {user?.role==="business"&&<section className="cabinet"><small>КАБИНЕТ БИЗНЕСА</small><h2>Управление магазином</h2>{businessStats?<div className="businessStats">{businessStats.businesses.map(b=><article key={b.id}><h3>{b.name}</h3><p>Торговых точек: {b.locations}</p><p>Предложений: {b.offers}</p></article>)}</div>:<p>Не удалось загрузить данные бизнеса.</p>}<p>В следующем этапе здесь появятся редактор предложений, управление точками, сотрудники и подтверждение тестовых операций.</p></section>}
    {user&&error&&<p className="error">{error}</p>}\n    <section id="puzzle"><small>ИГРОВАЯ МЕХАНИКА</small><h2>Собери свой пазл покупок</h2><p className="sectionLead">Не обязательно покупать всё в одном месте. Собери разные элементы в магазинах разных категорий — в будущем программа сможет вознаграждать за завершённый маршрут.</p>
      {puzzles.map(p=><article className="puzzle" key={p.id}><div className="puzzleHead"><span>🧩</span><div><h3>{p.title}</h3><p>{p.description}</p></div></div>{(()=>{const progress=puzzleProgress.find(x=>x.campaign_slug===p.slug);return <><div className="progressLine"><strong>Прогресс: {progress?.completed_count||0} / {p.required_businesses.length}</strong><span>{progress?.is_completed?"Кампания завершена":"Собери все элементы"}</span></div><div className="pieces">{p.required_businesses.map((slug,i)=>{const b=businesses.find(x=>x.slug===slug);const done=progress?.completed_businesses.includes(slug)||false;const key=p.slug+":"+slug;return <div className={"piece "+(done?"pieceDone":"")} key={slug}><b>{done?"✓":["🛒","💊","🧰"][i]||"⭐"}</b><strong>{b?.name||slug}</strong><small>Элемент {i+1} · {done?"собран":"не собран"}</small>{user?.role==="buyer"&&<button disabled={done||puzzleBusy===key} onClick={()=>completePuzzleStep(p.slug,slug)}>{done?"Готово":puzzleBusy===key?"Сохраняем…":"Собрать элемент (DEMO)"}</button>}</div>})}</div>{progress?.is_completed&&progress.reward&&<div className="reward">🎉 Пазл собран! Демо-награда: {progress.reward.value} виртуальных баллов. Она не является денежным балансом.</div>}</>})()}<div className="reward">🎁 Награда кампании: {p.reward_value} виртуальных баллов</div><small className="notice">Пока это демонстрация механики: баллы не имеют денежной стоимости, кэшбэк не выплачивается.</small></article>)}
    </section>
    <section id="catalog"><small>КАТАЛОГ DEMO</small><h2>Магазины и партнёры</h2>{catalogError&&<p className="error">{catalogError}. Запусти API и демо-seed, чтобы загрузить данные.</p>}<div className="grid">{businesses.map(b=><article key={b.id}><strong>{b.category.icon}</strong><h3>{b.name}</h3><p>{b.description}</p><small>{b.category.name} · {b.locations.length} точек</small><label>{b.demo_notice}</label></article>)}</div></section>
    <section id="offers"><small>ПРЕДЛОЖЕНИЯ И АКЦИИ</small><h2>Что можно собрать</h2><div className="offerGrid">{offers.map(o=><article key={o.id}><small>{o.business.name}</small><h3>{o.title}</h3><p>{o.description}</p><b>+{o.reward_value} виртуальных баллов</b></article>)}</div></section>
    <footer>Демонстрационный интерфейс. Названия брендов используются только в синтетических примерах; партнёрство, интеграции и реальные начисления не заявляются.</footer>
  </main>
}
