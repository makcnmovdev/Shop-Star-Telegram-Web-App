
from typing import List, Optional, Dict, Any, Union
import asyncio
import json
import base64
import re
import aiohttp
from tonsdk.boc import Cell
import tonutils.client
import tonutils.wallet
from bs4 import BeautifulSoup
import config

FRAGMENT_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Content-Type": "application/x-www-form-urlencoded"
}


def strip_html_tags(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&nbsp;?", " ", text)
    return text.strip()


def clean_and_filter(obj: Union[Dict, List, str, int, float, None]) -> Union[Dict, List, str, int, float, None]:
    """Рекурсивно чистит объект: удаляет HTML из строк, а из <img> вытаскивает src."""
    if isinstance(obj, dict):
        new = {}
        for k, v in obj.items():
            if k.endswith("_html"):
                continue
            new[k] = clean_and_filter(v)
        return new
    if isinstance(obj, list):
        return [clean_and_filter(v) for v in obj]
    if isinstance(obj, str):
        if "<img" in obj:
            soup = BeautifulSoup(obj, "html.parser")
            img = soup.find("img")
            return img["src"] if img and img.has_attr("src") else ""
        return strip_html_tags(obj)
    return obj


def decode_payload_b64(payload: str) -> str:
    try:
        payload += "=" * (-len(payload) % 4)
        print(payload)
        
        cell = Cell.one_from_boc(base64.b64decode(payload))
        print(cell)
        sl = cell.begin_parse()
        print("декод", sl)
        return sl.read_string().strip()
    except Exception as e:
        return f"decode_error: {e}"


def decode_payload_b64_premium(payload: str) -> str:
    try:
        payload += "=" * (-len(payload) % 4)
        raw_bytes = base64.b64decode(payload)
        decoded = raw_bytes.decode('utf-8', errors='ignore')
        filtered = ''.join(ch for ch in decoded if 32 <= ord(ch) <= 126 or ch in '\r\n')
        filtered = re.sub(r'\r\n?', '\n', filtered)
        filtered = re.sub(r'[ ]*\n+', '\n\n', filtered).strip()
        idx = filtered.find("Telegram Premium")
        if idx != -1:
            filtered = filtered[idx:]
        return filtered
    except Exception as e:
        return f"decode_error: {e}"


import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
import tonutils

class WalletManager:
    """Manages TON wallet operations, including initialization and transfers."""
    def __init__(self, api_key: str, mnemonic: List[str]):
        self.api_key = api_key
        self.mnemonic = mnemonic
        self.ton_client: Optional[tonutils.client.TonapiClient] = None
        self.wallet = None

    async def init_wallet(self):
        self.ton_client = tonutils.client.TonapiClient(api_key=self.api_key)
        self.wallet, _, _, _ = tonutils.wallet.WalletV4R2.from_mnemonic(
            self.ton_client, mnemonic=self.mnemonic
        )
        # Проверяем баланс
        try:
            balance = await self.wallet.get_balance(self.ton_client, self.wallet.address)
            print(f"Wallet balance: {balance / 1e9:.4f} TON")
        except:
            print("Could not check balance")

    async def verify_transaction(self, tx_hash: str, address: str, expected_amount: float) -> Dict[str, Any]:
        """Проверяет транзакцию через TON API с ретраями и возвращает полный ответ API."""
        url = f"https://tonapi.io/v2/blockchain/transactions/{tx_hash}"
        headers = {"Authorization": f"Bearer {self.api_key}"}

        last_error = None
        # Увеличиваем количество попыток и время ожидания
        for attempt in range(8):  # до 8 попыток (около 2 минут)
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers) as resp:
                        if resp.status == 404:
                            # Транзакция еще не появилась в API
                            last_error = f"HTTP 404 (attempt {attempt + 1}/8)"
                            print(f"   ⏳ TX {tx_hash[:16]}... не найдена в API, попытка {attempt + 1}/8")
                        elif resp.status != 200:
                            last_error = f"HTTP {resp.status}"
                            print(f"   ❌ API error: {resp.status}")
                        else:
                            data = await resp.json()
                            # Проверяем совпадение адреса/суммы
                            transfers = data.get("out_msgs", [])
                            for t in transfers:
                                to_addr = t.get("destination", {}).get("address")
                                amount = int(t.get("value", 0)) / 1e9
                                if to_addr == address and abs(amount - expected_amount) < 1e-9:
                                    print(f"   ✅ TX {tx_hash[:16]}... подтверждена!")
                                    return {
                                        "confirmed": True,
                                        "tx_hash": tx_hash,
                                        "amount": amount,
                                        "to": to_addr,
                                        "raw_api_response": data
                                    }
                            print(f"   ⚠️ TX найдена, но параметры не совпадают")
                            
            except Exception as e:
                last_error = str(e)
                print(f"   ❌ Ошибка запроса: {e}")

            # Прогрессивная задержка: 5, 10, 15, 20, 25, 30, 35, 40 секунд
            delay = 5 + (attempt * 5)
            if attempt < 7:
                print(f"   ⏳ Ждем {delay} сек...")
                await asyncio.sleep(delay)

        return {
            "confirmed": False,
            "error": f"Transaction not confirmed after retries ({last_error})",
            "raw_api_response": None
        }

    async def transfer(self, address: str, amount: float, comment: str) -> Dict[str, Any]:
        """Перевод TON с подтверждением через блокчейн (возвращает полный ответ API)."""
        result = {
            "address": address,
            "amount": amount,
            "comment": comment,
            "success": False,
            "tx_hash": None,
            "error": None,
            "confirmed": False,
            "raw_api_response": None
        }
        try:
            # Добавляем больше времени для валидности транзакции
            import time
            valid_until = int(time.time()) + 300  # 5 минут
            
            tx_hash = await self.wallet.transfer(
                destination=address,
                amount=amount,
                body=comment,
                valid_until=valid_until
            )
            result["success"] = True
            result["tx_hash"] = tx_hash

            check = await self.verify_transaction(tx_hash, address, amount)
            result.update(check)

        except Exception as e:
            result["error"] = str(e)

        return result

    async def close(self):
        if self.ton_client and hasattr(self.ton_client, "_session") and self.ton_client._session:
            await self.ton_client._session.close()


async def buy_stars_logic(login: str, quantity: int, hide_sender: int) -> Dict[str, Any]:
    if quantity < 50:
        return {"error": "Quantity must be at least 50"}
    if hide_sender not in (0, 1):
        return {"error": "hide_sender must be 0 or 1"}

    wm = WalletManager(config.TONAPI_KEY, config.MNEMONIC)
    await wm.init_wallet()
    results: Dict[str, Any] = {}

    async with aiohttp.ClientSession(cookies=config.FRAGMENT_COOKIES, headers=FRAGMENT_HEADERS) as session:
        steps = [
            ("updateStarsBuyState", {"mode": "new", "lv": "false", "dh": "1", "method": "updateStarsBuyState"}),
            ("searchStarsRecipient", {"query": login, "quantity": str(quantity), "method": "searchStarsRecipient"}),
            ("updateStarsPrices", {"stars": "", "quantity": str(quantity), "method": "updateStarsPrices"}),
            ("initBuyStarsRequest", {"recipient": None, "quantity": str(quantity), "method": "initBuyStarsRequest"}),
        ]
        for name, data in steps:
            if name == "initBuyStarsRequest":
                recipient = results["searchStarsRecipient"].get("found", {}).get("recipient")
                if not recipient:
                    await wm.close()
                    return clean_and_filter(results)
                data["recipient"] = recipient
            async with session.post(f"https://fragment.com/api?hash={config.FRAGMENT_HASH}", data=data) as resp:
                raw = await resp.json()
            results[name] = clean_and_filter(raw)
            if name == "searchStarsRecipient" and "found" not in raw:
                await wm.close()
                return clean_and_filter(results)
            if name == "initBuyStarsRequest" and not raw.get("req_id"):
                await wm.close()
                return clean_and_filter(results)

        req_id = results["initBuyStarsRequest"]["req_id"]
        account = ""
        device = {
            "platform": "browser",
            "appName": "telegram-wallet",
            "appVersion": "1",
            "maxProtocolVersion": 2,
            "features": ["SendTransaction", {"name": "SendTransaction", "maxMessages": 4, "extraCurrencySupported": True}]
        }
        data5 = {
            "account": json.dumps(account),
            "device": json.dumps(device),
            "transaction": "1",
            "id": req_id,
            "show_sender": str(hide_sender),
            "method": "getBuyStarsLink"
        }
        async with session.post(f"https://fragment.com/api?hash={config.FRAGMENT_HASH}", data=data5) as resp5:
            raw5 = await resp5.json()
        results["getBuyStarsLink"] = clean_and_filter(raw5)

        if not raw5.get("ok") or "transaction" not in raw5:
            await wm.close()
            return clean_and_filter(results)

        transfers = []
        for msg in raw5["transaction"].get("messages", []):
            addr = msg["address"]
            amount_ton = float(msg["amount"]) / 1e9
            print("Fullll", msg)
            raw_payload = msg.get("payload", "")
            decoded = decode_payload_b64(raw_payload)
            transfers.append(await wm.transfer(addr, amount_ton, decoded))
        results["transfers"] = transfers

    await wm.close()
    return clean_and_filter(results)


async def buy_premium_logic(login: str, months: int, hide_sender: int) -> Dict[str, Any]:
    if months not in (3, 6, 12):
        return {"error": "months must be one of 3, 6, or 12"}
    if hide_sender not in (0, 1):
        return {"error": "hide_sender must be 0 or 1"}

    wm = WalletManager(config.TONAPI_KEY, config.MNEMONIC)
    await wm.init_wallet()
    results: Dict[str, Any] = {}

    async with aiohttp.ClientSession(cookies=config.FRAGMENT_COOKIES, headers=FRAGMENT_HEADERS) as session:
        steps = [
            ("updatePremiumState", {"mode": "new", "lv": "false", "dh": "1", "method": "updatePremiumState"}),
            ("searchPremiumGiftRecipient", {"query": login, "method": "searchPremiumGiftRecipient"}),
            ("initGiftPremiumRequest", {"recipient": None, "months": str(months), "method": "initGiftPremiumRequest"}),
        ]
        for name, data in steps:
            if name == "initGiftPremiumRequest":
                recipient = results["searchPremiumGiftRecipient"].get("found", {}).get("recipient")
                if not recipient:
                    await wm.close()
                    return clean_and_filter(results)
                data["recipient"] = recipient
            async with session.post(f"https://fragment.com/api?hash={config.FRAGMENT_HASH}", data=data) as resp:
                raw = await resp.json()
            results[name] = clean_and_filter(raw)
            if name == "searchPremiumGiftRecipient" and "found" not in raw:
                await wm.close()
                return clean_and_filter(results)
            if name == "initGiftPremiumRequest" and not raw.get("req_id"):
                await wm.close()
                return clean_and_filter(results)

        req_id = results["initGiftPremiumRequest"]["req_id"]
        account = ""
        device = {
            "platform": "browser",
            "appName": "telegram-wallet",
            "appVersion": "1",
            "maxProtocolVersion": 2,
            "features": ["SendTransaction", {"name": "SendTransaction", "maxMessages": 4, "extraCurrencySupported": True}]
        }
        data4 = {
            "account": json.dumps(account),
            "device": json.dumps(device),
            "transaction": "1",
            "id": req_id,
            "show_sender": str(hide_sender),
            "method": "getGiftPremiumLink"
        }
        async with session.post(f"https://fragment.com/api?hash={config.FRAGMENT_HASH}", data=data4) as resp4:
            raw4 = await resp4.json()
        results["getGiftPremiumLink"] = clean_and_filter(raw4)

        if not raw4.get("ok") or "transaction" not in raw4:
            await wm.close()
            return clean_and_filter(results)

        transfers = []
        for msg in raw4["transaction"].get("messages", []):
            addr = msg["address"]
            amount_ton = float(msg["amount"]) / 1e9
            print("fuullllll", msg)
            raw_payload = msg.get("payload", "")
            decoded = decode_payload_b64_premium(raw_payload)
            transfers.append(await wm.transfer(addr, amount_ton, decoded))
        results["transfers"] = transfers

    await wm.close()
    return clean_and_filter(results)


async def check_username_on_fragment(login: str, type_: str) -> Dict[str, Any]:
    assert type_ in ("stars", "premium"), "type_ must be 'stars' or 'premium'"

    async with aiohttp.ClientSession(cookies=config.FRAGMENT_COOKIES, headers=FRAGMENT_HEADERS) as session:
        if type_ == "stars":
            data = {"query": login, "quantity": "50", "method": "searchStarsRecipient"}
        else:
            data = {"query": login, "method": "searchPremiumGiftRecipient"}

        async with session.post(f"https://fragment.com/api?hash={config.FRAGMENT_HASH}", data=data) as resp:
            raw = await resp.json()
            print(raw)

    return clean_and_filter(raw) 

# Пример использования
async def main():
    # Проверка username
    result = await check_username_on_fragment("MAKCNMOB", "stars")
    print(f"Check result: {result}")
    
    # Покупка звезд (раскомментируйте для теста)
    purchase_result = await buy_stars_logic("MAKCNMOB", 50, 0)
    print(f"Purchase result: {purchase_result}")

if __name__ == "__main__":
    asyncio.run(main())
