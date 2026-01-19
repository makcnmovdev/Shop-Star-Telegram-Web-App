from typing import Dict, Any
import asyncio
import aiohttp
from pytoniq_core import Address, StateInit, begin_cell, WalletMessage, WalletV4Data
from pytoniq_core.crypto.keys import mnemonic_to_private_key
from pytoniq_core.crypto.signature import sign_message
from config import TONAPI_KEY, MNEMONIC

class PytoniqWalletManager:
    """Менеджер кошелька на основе pytoniq-core"""
    
    def __init__(self):
        self.mnemonic = MNEMONIC
        self.keypair = None
        self.public_key = None
        self.private_key = None
        self.address = None
        self.seqno = 0
        
    async def init_wallet(self):
        """Инициализация кошелька"""
        print(f"🔑 Инициализация pytoniq кошелька...")
        
        try:
            # Генерируем keypair из мнемоники
            mnemonic_list = self.mnemonic if isinstance(self.mnemonic, list) else self.mnemonic.split()
            self.public_key, self.private_key = mnemonic_to_private_key(mnemonic_list)
            
            # Создаем адрес для WalletV4R2 (workchain=0, wallet_id=698983191)
            from pytoniq_core import Cell
            
            # State Init для WalletV4R2
            code = Cell.one_from_boc("b5ee9c7241021001000228000114ff00f4a413f4bcf2c80b01020120020d020148030402dcd020d749c120915b8f6320d70b1f2082106578746ebd21821073696e74bdb0925f03e082106578746eba8eb48020d72101d074d721fa4030fa44f828fa443058bd915be0ed44d0810140d721f404305c810108f40a6fa131b3925f05e004d33ffa00fa4021f001ed44d0810140d720c801cf16f400c9ed540172b08e23821064737472bdb0925f06e05f04840ff2f00082028e3526f0018210d53276db103744006d71708010c8cb055003cf1622fa0212cb6acb1fcb3fc98042fb00007801fa00f40430f8276f2230500aa121bef2e0508210706c7567bd22821064737472ba925f06e30d06070201200809007801fa00f40430f8276f2230500aa121bef2e0508210706c7567bd22821064737472ba925f06e30d02012009200a0201480b0c8e26c2fff2fff274006040423d029be84c600f00840206c1804f");
            data = begin_cell().store_uint(0, 32).store_uint(698983191, 32).store_bytes(self.public_key).store_uint(0, 1).end_cell()
            state_init = StateInit(code=code, data=data)
            
            # Генерируем адрес
            self.address = Address((0, state_init.serialize().hash))
            address_str = self.address.to_str(is_bounceable=False)
            
            print(f"✅ Кошелек инициализирован")
            print(f"   Адрес: {address_str}")
            print(f"   Public key: {self.public_key.hex()[:16]}...")
            
            # Получаем текущий seqno
            await self.update_seqno()
            
            # Проверяем баланс
            balance = await self.get_balance()
            print(f"   Баланс: {balance} TON")
            print(f"   Seqno: {self.seqno}")
            
            if balance < 0.001:
                print(f"⚠️ ВНИМАНИЕ: Низкий баланс!")
            
            return True
            
        except Exception as e:
            print(f"❌ Ошибка инициализации: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    async def update_seqno(self):
        """Получает текущий seqno из блокчейна"""
        try:
            address_str = self.address.to_str(is_bounceable=False)
            url = f"https://tonapi.io/v2/blockchain/accounts/{address_str}/methods/seqno"
            headers = {"Authorization": f"Bearer {TONAPI_KEY}"}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self.seqno = int(data.get('decoded', {}).get('state', 0))
                    else:
                        # Fallback - если метод не сработал, пробуем через transactions
                        self.seqno = 0
        except Exception as e:
            print(f"⚠️ Ошибка получения seqno: {e}, используем 0")
            self.seqno = 0
    
    async def get_balance(self) -> float:
        """Получает баланс кошелька"""
        try:
            address_str = self.address.to_str(is_bounceable=False)
            url = f"https://tonapi.io/v2/accounts/{address_str}"
            headers = {"Authorization": f"Bearer {TONAPI_KEY}"}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return int(data.get("balance", 0)) / 1e9
            return 0.0
        except Exception as e:
            print(f"⚠️ Ошибка получения баланса: {e}")
            return 0.0
    
    async def send_transaction(self, destination: str, amount: float, comment: str = "") -> Dict[str, Any]:
        """
        Отправка транзакции через pytoniq
        
        Args:
            destination: Адрес получателя
            amount: Сумма в TON
            comment: Комментарий
            
        Returns:
            Dict с результатом отправки
        """
        result = {"address": destination, "amount": amount, "success": False, "tx_hash": None, "error": None}
        
        try:
            print(f"💳 Баланс кошелька: {await self.get_balance()} TON")
            print(f"📤 Отправка: {amount} TON → {destination}")
            
            # Обновляем seqno перед отправкой
            await self.update_seqno()
            print(f"📊 Текущий seqno: {self.seqno}")
            
            # Конвертируем адрес получателя
            dest_address = Address(destination)
            
            # Создаем тело сообщения с комментарием
            body = begin_cell().store_uint(0, 32).store_string(comment).end_cell()
            
            # Создаем internal message используя WalletMessage
            wallet_msg = WalletMessage(
                dest=dest_address,
                value=int(amount * 1e9),  # Конвертируем в nanoton
                body=body,
                mode=3  # 1 + 2 = pay fees separately + ignore errors
            )
            
            # Создаем данные для подписи  (WalletV4)
            wallet_data = WalletV4Data(
                seqno=self.seqno,
                wallet_id=698983191,
                messages=[wallet_msg],
                op_code=0
            )
            
            # Сериализуем данные
            to_sign = wallet_data.serialize()
            
            # Подписываем
            signature = sign_message(to_sign.hash, self.private_key)
            
            # Создаем финальное внешнее сообщение
            final_body = begin_cell().store_bytes(signature).store_cell(to_sign).end_cell()
            
            # Создаем External message
            from pytoniq_core import ExternalMsgInfo, MessageAny
            
            external_msg = MessageAny(
                info=ExternalMsgInfo(
                    src=Address((0, b'\x00' * 32)),  # External адрес
                    dest=self.address
                ),
                init=None,
                body=final_body
            )
            
            # Сериализуем в BOC
            boc = external_msg.serialize().to_boc()
            
            print(f"📦 BOC создан, размер: {len(boc)} байт")
            
            # Отправляем через TonAPI
            tx_hash = await self.send_boc(boc)
            
            if tx_hash:
                result.update({"success": True, "tx_hash": tx_hash})
                print(f"✅ Транзакция отправлена!")
                print(f"📝 TX Hash: {tx_hash}")
                print(f"🔗 Explorer: https://tonviewer.com/transaction/{tx_hash}")
                
                # Увеличиваем seqno локально
                self.seqno += 1
            else:
                result["error"] = "Failed to send BOC"
                
        except Exception as e:
            error_msg = str(e)
            print(f"❌ Ошибка отправки: {error_msg}")
            import traceback
            traceback.print_exc()
            result["error"] = error_msg
            
        return result
    
    async def send_boc(self, boc: bytes) -> str:
        """Отправляет BOC в блокчейн через TonAPI"""
        try:
            import base64
            boc_b64 = base64.b64encode(boc).decode()
            
            url = "https://tonapi.io/v2/blockchain/message"
            headers = {
                "Authorization": f"Bearer {TONAPI_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {"boc": boc_b64}
            
            print(f"📡 Отправка BOC в сеть...")
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as resp:
                    print(f"   Статус: {resp.status}")
                    
                    if resp.status == 200:
                        data = await resp.json()
                        tx_hash = data.get('hash', '')
                        return tx_hash
                    else:
                        error_text = await resp.text()
                        print(f"   ❌ Ошибка API: {error_text[:200]}")
                        return None
                        
        except Exception as e:
            print(f"❌ Ошибка send_boc: {e}")
            return None
    
    async def verify_transaction(self, tx_hash: str, expected_address: str, expected_amount: float) -> Dict[str, Any]:
        """Верификация транзакции в блокчейне"""
        print(f"🔍 Верификация TX: {tx_hash}")
        
        url = f"https://tonapi.io/v2/blockchain/transactions/{tx_hash}"
        headers = {"Authorization": f"Bearer {TONAPI_KEY}"}
        
        for attempt in range(1, 7):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers) as resp:
                        print(f"   Попытка {attempt}/6: статус {resp.status}")
                        
                        if resp.status == 200:
                            data = await resp.json()
                            out_msgs = data.get("out_msgs", [])
                            
                            for msg in out_msgs:
                                dest = msg.get("destination", {}).get("address", "")
                                value = int(msg.get("value", 0)) / 1e9
                                
                                # Нормализуем адреса
                                dest_normalized = dest.replace('EQ', 'UQ').replace('UQ', '')
                                exp_normalized = expected_address.replace('EQ', 'UQ').replace('UQ', '')
                                
                                if dest_normalized == exp_normalized and abs(value - expected_amount) < 0.001:
                                    print(f"   ✅ Транзакция подтверждена!")
                                    return {"confirmed": True, "tx_hash": tx_hash}
                        
                        elif resp.status == 404:
                            print(f"   ⚠️ TX еще не в API...")
                
            except Exception as e:
                print(f"   ❌ Ошибка: {e}")
            
            if attempt < 6:
                wait = 5 + (attempt * 2)
                print(f"   ⏳ Ждем {wait} сек...")
                await asyncio.sleep(wait)
        
        print(f"   ❌ TX не подтвержден после 6 попыток")
        return {"confirmed": False, "error": "Not confirmed", "tx_hash": tx_hash}
    
    async def close(self):
        """Закрытие ресурсов"""
        pass

# Обратная совместимость
async def get_wallet_info() -> Dict[str, Any]:
    """Получает информацию о кошельке"""
    wm = PytoniqWalletManager()
    await wm.init_wallet()
    
    balance = await wm.get_balance()
    address = wm.address.to_str(is_bounceable=False)
    
    return {
        "address": address,
        "balance": balance,
        "balance_usd": balance * 6.0  # примерный курс
    }
