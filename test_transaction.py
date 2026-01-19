#!/usr/bin/env python3
"""
Тестовый скрипт для проверки отправки транзакций
"""
import asyncio
from api import WalletManager

async def test_wallet():
    print("="*60)
    print("ТЕСТ КОШЕЛЬКА И ОТПРАВКИ ТРАНЗАКЦИЙ")
    print("="*60)
    
    wm = WalletManager()
    
    try:
        # Инициализируем кошелек
        await wm.init_wallet()
        
        print("\n" + "="*60)
        print("ТЕСТ БАЛАНСА")
        print("="*60)
        
        balance = await wm.get_balance()
        print(f"💰 Текущий баланс: {balance} TON")
        
        if balance < 0.1:
            print("\n⚠️  ВНИМАНИЕ!")
            print("   Баланс слишком низкий для тестирования.")
            print(f"   Пополните кошелек: {wm.wallet.address.to_str()}")
            return
        
        print("\n" + "="*60)
        print("ИНФОРМАЦИЯ О КОШЕЛЬКЕ")
        print("="*60)
        
        address = wm.wallet.address.to_str()
        print(f"📍 Адрес: {address}")
        print(f"🔗 Explorer: https://tonviewer.com/{address}")
        print(f"💳 Баланс: {balance} TON")
        
        # Опционально: тестовая отправка (раскомментируйте для теста)
        # print("\n" + "="*60)
        # print("ТЕСТ ОТПРАВКИ (0.001 TON на себя)")
        # print("="*60)
        # 
        # result = await wm.transfer(
        #     address=address,  # отправляем себе
        #     amount=0.001,
        #     comment="Test transaction"
        # )
        # 
        # print("\nРезультат:")
        # print(f"  Success: {result['success']}")
        # print(f"  TX Hash: {result.get('tx_hash')}")
        # print(f"  Confirmed: {result.get('confirmed', False)}")
        # if result.get('error'):
        #     print(f"  Error: {result['error']}")
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await wm.close()
        print("\n✅ Тест завершен")

if __name__ == "__main__":
    asyncio.run(test_wallet())
