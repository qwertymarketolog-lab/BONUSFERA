"use client";
import { FormEvent, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
type User = { id:number; email:string; full_name:string; role:string; is_active:boolean };
type AuthResult = { access_token:string; token_type:string; user:User };
const cards=[["🎁","Предложения","Скидки и акции партнёров"],["💳","Мои карты","Дисконтные карты в одном месте"],["⭐","Вознаграждения","История бонусов и начислений"],["🎟️","Розыгрыши","Сертификаты и призы"]];
export default function Home(){
  const [email,setEmail]=useState("buyer@bonusfera.demo");
  const [password,setPassword]=useState("BuyerDemo2026!");
  const [user,setUser]=useState<User|null>(null);
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  async function signIn(event:FormEvent){
    event.preventDefault();setBusy(true);setError("");
    try{
      const response=await fetch(`${API}/auth/login`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})});
      const data=await response.json();
      if(!response.ok)throw new Error(data.detail||"Не удалось войти");
      const auth=data as AuthResult;
      const profile=await fetch(`${API}/auth/me`,{headers:{Authorization:`Bearer ${auth.access_token}`}});
      if(!profile.ok)throw new Error("Не удалось загрузить профиль");
      setUser(await profile.json());
    }catch(e){setError(e instanceof Error?e.message:"Ошибка соединения с API");}
    finally{setBusy(false);}
  }
  return <main className="page"><header><div className="brand"><b>Б</b> БОНУСФЕРА</div><span className="demo">ДЕМО-РЕЖИМ</span></header>
    <section className="hero"><small>ТВОЯ ВЫГОДА — В ОДНОМ МЕСТЕ</small><h1>Больше бонусов.<br/><em>Меньше лишних карт.</em></h1><p>Собирай предложения, храни карты лояльности и следи за вознаграждениями в одном кабинете.</p>
    {user?<div className="signed"><strong>Вы вошли в кабинет</strong><span>{user.full_name} · {user.role}</span><span>{user.email}</span><button onClick={()=>setUser(null)}>Выйти</button></div>:<form className="login" onSubmit={signIn}><h2>Вход в демо-кабинет</h2><label>Email<input type="email" value={email} onChange={e=>setEmail(e.target.value)} required/></label><label>Пароль<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></label><button disabled={busy}>{busy?"Входим…":"Войти"}</button>{error&&<p className="error">{error}</p>}<small>Тестовый покупатель: buyer@bonusfera.demo / BuyerDemo2026!</small></form>}
    <a className="api" href="http://localhost:8000/docs">Документация API ↗</a></section>
    <section id="features"><small>КАБИНЕТ ПОКУПАТЕЛЯ</small><h2>Всё для выгодных покупок</h2><div className="grid">{cards.map(([icon,title,desc])=><article key={title}><strong>{icon}</strong><h3>{title}</h3><p>{desc}</p><label>СЛЕДУЮЩИЙ ЭТАП</label></article>)}</div></section>
    <footer>Демонстрационный интерфейс. Реальные начисления и платежи не выполняются.</footer></main>
}
