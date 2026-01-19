from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import aiosqlite
import asyncio
import hashlib
import time
from datetime import datetime, timedelta
from aiocryptopay import AioCryptoPay, Networks
import os
import httpx
import jwt
from config import TONAPI_KEY, CRYPTO_PAY_TOKEN, JWT_SECRET, STAR_PRICE_USD, DB_PATH
from api import check_username_on_fragment, buy_stars_logic, WalletManager

app = FastAPI()

# Rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

crypto = AioCryptoPay(token=CRYPTO_PAY_TOKEN, network=Networks.MAIN_NET)
security = HTTPBearer()

def create_jwt_token(user_id: int):
    payload = {
        "user_id": user_id,
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_jwt_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def start_bot():
    """Запуск бота в фоне"""
    from aiogram import Bot, Dispatcher
    from config import BOT_TOKEN
    from currency import rate_updater
    from webhook import create_app, set_bot
    from aiohttp import web
    
    bot = Bot(token=BOT_TOKEN)
    set_bot(bot)
    
    dp = Dispatcher()
    from bot import router
    dp.include_router(router)
    
    # Запуск фоновых задач
    asyncio.create_task(rate_updater())
    
    # Запуск webhook сервера на порту 8001
    webhook_app = create_app()
    runner = web.AppRunner(webhook_app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8001)
    await site.start()
    print("🌐 Webhook server started on :8001")
    
    print("🤖 Bot polling started...")
    await dp.start_polling(bot, handle_signals=False)

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                avatar_url TEXT,
                created_at TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                user_id INTEGER,
                stars_amount INTEGER,
                price REAL,
                promo_code TEXT,
                discount REAL,
                total REAL,
                payment_method TEXT,
                status TEXT,
                created_at TIMESTAMP,
                recipient TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS promo_codes (
                code TEXT PRIMARY KEY,
                discount INTEGER,
                uses INTEGER DEFAULT 0
            )
        """)
        await db.execute("INSERT OR IGNORE INTO promo_codes (code, discount) VALUES ('STARS100', 100)")
        await db.commit()

@app.on_event("startup")
async def startup():
    await init_db()
    
    # Выводим информацию о кошельке
    try:
        import config
        wm = WalletManager(TONAPI_KEY, config.MNEMONIC)
        await wm.init_wallet()
        print("\n" + "="*50)
        print("💎 Информация о кошельке:")
        print(f"   Адрес: {wm.wallet.address}")
        print("="*50 + "\n")
        await wm.close()
    except Exception as e:
        print(f"⚠️ Ошибка получения информации о кошельке: {e}")
    
    # Запускаем бота в фоновой задаче
    asyncio.create_task(start_bot())

@app.post("/auth")
async def authenticate(data: dict):
    user_id = data.get('user_id')
    if not user_id:
        raise HTTPException(status_code=400, detail="User ID required")
    
    token = create_jwt_token(user_id)
    return {"token": token}

@app.get("/check-recipient")
async def check_recipient(username: str, token: dict = Depends(verify_jwt_token)):
    result = await check_username_on_fragment(username, "stars")
    
    if result.get('found'):
        user_info = result['found']
        return {
            "valid": True,
            "username": username,
            "name": user_info.get('name', ''),
            "photo": user_info.get('photo', ''),
            "recipient": username
        }
    return {"valid": False}

@app.get("/check-ton-balance")
async def check_ton_balance(wallet: str, token: dict = Depends(verify_jwt_token)):
    async with httpx.AsyncClient() as client:
        # Получаем баланс TON
        headers = {"Authorization": f"Bearer {TONAPI_KEY}"}
        response = await client.get(
            f"https://tonapi.io/v2/accounts/{wallet}",
            headers=headers
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Invalid wallet address")
        
        data = response.json()
        ton_balance = int(data.get('balance', 0)) / 1e9  # Конвертируем из nanoton
        
        # Получаем курс TON/USD
        rates_response = await client.get(
            "https://tonapi.io/v2/rates?tokens=ton&currencies=usd",
            headers=headers
        )
        rates_data = rates_response.json()
        ton_usd_rate = rates_data['rates']['TON']['prices']['USD']
        
        # Рассчитываем доступные звезды
        balance_usd = ton_balance * ton_usd_rate
        available_stars = int(balance_usd / STAR_PRICE_USD)
        
        return {
            "ton_balance": ton_balance,
            "usd_balance": balance_usd,
            "available_stars": available_stars,
            "ton_usd_rate": ton_usd_rate
        }

@app.get("/", response_class=HTMLResponse)
async def get_index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/payment/{order_hash}", response_class=HTMLResponse)
async def get_payment_page(request: Request, order_hash: str):
    return templates.TemplateResponse("payment.html", {"request": request, "order_hash": order_hash})

@app.get("/api/order-status/{order_hash}")
async def get_order_status(order_hash: str):
    """API для проверки статуса заказа без авторизации"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            SELECT order_id, stars_amount, total, status, created_at, recipient, payment_method
            FROM orders 
            WHERE order_id = ?
        """, (order_hash,))
        row = await cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Order not found")
        
        return {
            "order_id": row[0],
            "stars": row[1],
            "total": row[2],
            "status": row[3],
            "created_at": row[4],
            "recipient": row[5],
            "payment_method": row[6]
        }

@app.get("/check-promo")
async def check_promo(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT discount FROM promo_codes WHERE code = ?", (code,))
        row = await cursor.fetchone()
        if row:
            return {"valid": True, "discount": row[0]}
        return {"valid": False}

@app.get("/get-price")
async def get_price(stars: int):
    # Фиксированная цена: 1.5₽ за звезду
    price_rub = round(stars * 1.5, 2)
    return {"price_rub": price_rub}

@app.get("/transactions")
async def get_transactions(token: dict = Depends(verify_jwt_token)):
    user_id = token['user_id']
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            SELECT order_id, stars_amount, total, status, created_at, recipient 
            FROM orders 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 50
        """, (user_id,))
        rows = await cursor.fetchall()
        
        transactions = []
        for row in rows:
            transactions.append({
                "order_id": row[0],
                "stars": row[1],
                "total": row[2],
                "status": row[3],
                "created_at": row[4],
                "recipient": row[5]
            })
        
        return {"transactions": transactions}

@app.get("/order/{order_id:path}")
async def get_order_detail(order_id: str, token: dict = Depends(verify_jwt_token)):
    user_id = token['user_id']
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            SELECT order_id, stars_amount, total, status, created_at, recipient, payment_method
            FROM orders 
            WHERE order_id = ? AND user_id = ?
        """, (order_id, user_id))
        row = await cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Order not found")
        
        return {
            "order_id": row[0],
            "stars": row[1],
            "total": row[2],
            "status": row[3],
            "created_at": row[4],
            "recipient": row[5],
            "payment_method": row[6]
        }

@app.post("/create-order")
@limiter.limit("5/minute")
async def create_order(request: Request, data: dict, token: dict = Depends(verify_jwt_token)):
    from currency import get_usd_rate
    from config import STAR_PRICE_USD
    
    # Проверка: user_id из токена должен совпадать с user_id в запросе
    if data.get('user_id') != token['user_id']:
        raise HTTPException(status_code=403, detail="User ID mismatch")
    
    stars = data['stars']
    payment_method = data['payment_method']
    
    # Валидация количества звезд
    if not isinstance(stars, int) or stars < 50 or stars > 4999:
        raise HTTPException(status_code=400, detail="Invalid stars amount")
    
    # Валидация метода оплаты
    if payment_method not in ['stars', 'crypto']:
        raise HTTPException(status_code=400, detail="Invalid payment method")
    
    # Фиксированная цена: 1.5₽ за звезду
    base_price = round(stars * 1.5, 2)
    
    discount = 0
    if data.get('promo_code'):
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("SELECT discount FROM promo_codes WHERE code = ?", (data['promo_code'],))
            row = await cursor.fetchone()
            if row:
                discount = row[0]
    
    total = base_price - discount
    order_hash = hashlib.sha256(f"{data['user_id']}{stars}{time.time()}".encode()).hexdigest()
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_hash, data['user_id'], stars, base_price, data.get('promo_code'), 
              discount, total, payment_method, 'pending', datetime.now(), data['recipient']))
        
        await db.commit()
    
    print(f"✅ Создан заказ {order_hash}")
    print(f"   Пользователь: {data['user_id']}")
    print(f"   Звезды: {stars}")
    print(f"   Сумма: {total}₽")
    print(f"   Метод: {payment_method}")
    
    payment_url = ""
    if data['payment_method'] == 'crypto':
        invoice = await crypto.create_invoice(
            asset='RUB',
            fiat='RUB',
            currency_type='fiat',
            amount=total,
            description=f"Покупка {stars} звезд",
            payload=order_hash
        )
        payment_url = invoice.bot_invoice_url
        print(f"   Crypto URL: {payment_url}")
    else:
        payment_url = f"https://stars.lunovpn.top/payment/{order_hash}"
        print(f"   Stars URL: {payment_url}")
    
    return {
        "order_hash": order_hash,
        "payment_url": payment_url,
        "total": total
    }

@app.post("/webhooks/cryptobot")
async def cryptobot_webhook(request: Request):
    body = await request.json()
    
    # Проверка подписи вебхука (если CryptoBot поддерживает)
    # crypto_check_signature = request.headers.get('Crypto-Pay-Api-Signature')
    # if not verify_cryptobot_signature(body, crypto_check_signature):
    #     raise HTTPException(status_code=403, detail="Invalid signature")
    
    print(f"🔔 Webhook получен от CryptoBot:")
    print(f"   Body: {body}")
    
    if body.get('update_type') == 'invoice_paid':
        payload = body.get('payload', {})
        order_hash = payload.get('payload')
        
        if not order_hash:
            print(f"❌ Нет order_hash в payload")
            return {"ok": False}
        
        print(f"✅ Оплата получена для заказа: {order_hash}")
        
        async with aiosqlite.connect(DB_PATH) as db:
            # Проверяем статус заказа
            cursor = await db.execute(
                "SELECT status, user_id, stars_amount, recipient FROM orders WHERE order_id = ?",
                (order_hash,)
            )
            row = await cursor.fetchone()
            
            if not row:
                print(f"❌ Заказ {order_hash} не найден в БД")
                return {"ok": True}
            
            status, user_id, stars, recipient = row
            
            if status == 'completed':
                print(f"⚠️ Заказ {order_hash} уже завершен, пропускаем")
                return {"ok": True}
            
            print(f"📤 Отправка {stars} звезд получателю {recipient}")
            
            # Обновляем статус на completed
            await db.execute(
                "UPDATE orders SET status = ? WHERE order_id = ?",
                ('completed', order_hash)
            )
            await db.commit()
            
            # Отправляем звезды через Fragment
            result = await buy_stars_logic(recipient, stars, hide_sender=0)
            
            print(f"   Результат: {result}")
            
            # Проверяем что все транзакции подтверждены
            transfers = result.get('transfers', [])
            all_confirmed = transfers and all(t.get('confirmed', False) for t in transfers)
            
            if all_confirmed:
                print(f"✅ Заказ {order_hash} завершен, звезды отправлены")
                # Отправляем подтверждение пользователю если есть бот
                try:
                    if 'bot_instance' in globals():
                        await bot_instance.send_message(
                            user_id,
                            f"✅ Заказ выполнен!\n\n"
                            f"⭐ {stars} звезд успешно отправлены @{recipient}\n"
                            f"📦 Заказ: {order_hash[:16]}...\n\n"
                            f"Спасибо за покупку!"
                        )
                except:
                    pass
            else:
                print(f"❌ Ошибка отправки звезд")
                # Детальная информация об ошибке
                for i, transfer in enumerate(transfers):
                    status = "✅ Подтверждено" if transfer.get('confirmed') else "❌ Не подтверждено"
                    error = transfer.get('error', 'Нет ошибки')
                    print(f"   Транзакция {i+1}: {status} - {error}")
                
                # Не откатываем статус сразу - даем время на подтверждение
                # Статус останется 'completed', но можно добавить поле для отслеживания
                print(f"⚠️ Заказ {order_hash} помечен как завершенный, но транзакции не подтверждены")
                print(f"   Это может быть временной проблемой с API. Проверьте позже.")
    
    return {"ok": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
