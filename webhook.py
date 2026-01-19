from aiohttp import web
from db import get_order, update_order_status
from api import buy_stars_logic
from config import WEBHOOK_PATH

routes = web.RouteTableDef()

# Хранилище для отправки уведомлений в бота
bot_instance = None

def set_bot(bot):
    global bot_instance
    bot_instance = bot

@routes.post("/payment/callback")
async def payment_callback(request: web.Request):
    """Вебхук от платёжной системы"""
    try:
        data = await request.json()
        order_id = data.get("order_id")
        status = data.get("status")
        tx_hash = data.get("tx_hash", "")
        
        if not order_id or status != "success":
            return web.json_response({"ok": False})
        
        order = await get_order(order_id)
        if not order or order["status"] != "pending":
            return web.json_response({"ok": False, "error": "Order not found or already processed"})
        
        # Отправляем звёзды
        result = await buy_stars_logic(order["recipient"].lstrip("@"), order["stars_count"], 0)
        
        # Проверяем что все транзакции подтверждены
        transfers = result.get('transfers', [])
        all_confirmed = transfers and all(t.get('confirmed', False) for t in transfers)
        
        if all_confirmed:
            await update_order_status(order_id, "completed", tx_hash)
            
            # Уведомляем пользователя
            if bot_instance:
                try:
                    await bot_instance.send_message(
                        order["user_id"],
                        f"✅ Оплата подтверждена!\n\n"
                        f"📦 Заказ #{order_id}\n"
                        f"⭐ {order['stars_count']} звёзд → {order['recipient']}\n"
                        f"🔗 TX: {tx_hash}\n\n"
                        f"Звёзды уже отправлены и будут доставлены в ближайшее время!"
                    )
                except:
                    pass
            
            return web.json_response({"ok": True, "result": "completed"})
        else:
            await update_order_status(order_id, "failed")
            return web.json_response({"ok": False, "error": "Stars delivery failed"})
            
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)})

@routes.get("/health")
async def health(request: web.Request):
    return web.json_response({"status": "ok"})

@routes.get("/")
async def index(request: web.Request):
    return web.json_response({"service": "stars-bot", "status": "running"})

def create_app() -> web.Application:
    app = web.Application()
    app.add_routes(routes)
    return app
