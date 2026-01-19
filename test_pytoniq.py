#!/usr/bin/env python3
"""
Тест pytoniq кошелька
"""
import asyncio
from pytoniq_wallet import PytoniqWalletManager

async def test():
    print("="*60)
    print("ТЕСТ PYTONIQ WALLET")
    print("="*60)
    
    wm = PytoniqWalletManager()
    
    try:
        # Инициализация
        await wm.init_wallet()
        
        # Тестовая отправка
        print("\n" + "="*60)
        print("ТЕСТОВАЯ ОТПРАВКА 0.05 TON")
        print("="*60 + "\n")
        
        result = await wm.send_transaction(
            destination="UQCnfXWc991EMB_kNZxEP18-Jm29rdMbWg1ZrUmu8n2cudlG",
            amount=0.05,
            comment="Test from pytoniq wallet"
        )
        
        print("\n" + "="*60)
        print("РЕЗУЛЬТАТ:")
        print("="*60)
        print(f"Success: {result['success']}")
        print(f"TX Hash: {result.get('tx_hash', 'N/A')}")
        
        if result.get('error'):
            print(f"Error: {result['error']}")
        
        if result['success'] and result.get('tx_hash'):
            print("\n⏳ Верификация...")
            verification = await wm.verify_transaction(
                result['tx_hash'],
                "UQCnfXWc991EMB_kNZxEP18-Jm29rdMbWg1ZrUmu8n2cudlG",
                0.05
            )
            print(f"Confirmed: {verification.get('confirmed', False)}")
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await wm.close()

if __name__ == "__main__":
    asyncio.run(test())
