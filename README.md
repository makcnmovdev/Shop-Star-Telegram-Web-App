# 🌟 Shop Star Telegram Web App

Веб-сервис для покупки и отправки Telegram Stars с использованием TON блокчейна.

## 🚀 Возможности

- **Веб-интерфейс**: Современный веб-интерфейс для покупки Telegram Stars
- **Несколько способов оплаты**: 
  - Криптовалютные платежи через CryptoPay
  - Прямые переводы TON
- **Интеграция с Telegram Bot**: Автоматические уведомления
- **Fragment API**: Прямая интеграция с сервисом Fragment от Telegram
- **Верификация транзакций**: Подтверждение через блокчейн
- **Защита от спама**: Встроенное ограничение запросов
- **JWT авторизация**: Безопасные пользовательские сессии

## 🛠 Технологии

- **Backend**: FastAPI (Python)
- **База данных**: SQLite с aiosqlite
- **Блокчейн**: TON (The Open Network)
- **Платежи**: CryptoPay API
- **Frontend**: HTML/CSS/JavaScript
- **Авторизация**: JWT токены

## 📋 Требования

- Python 3.8+
- TON кошелек с достаточным балансом
- CryptoPay API токен
- Доступ к Fragment API
- TonAPI ключ

## ⚙️ Установка

1. **Клонируйте репозиторий**
```bash
git clone https://github.com/makcnmovdev/Shop-Star-Telegram-Web-App.git
cd Shop-Star-Telegram-Web-App
```

2. **Запустите скрипт установки**
```bash
chmod +x setup.sh
./setup.sh
```

3. **Настройте конфигурацию**
Отредактируйте файлы `.env` и `config.py`:
```python
BOT_TOKEN = "ваш_токен_telegram_бота"
CRYPTO_PAY_TOKEN = "ваш_токен_cryptopay"
TONAPI_KEY = "ваш_ключ_tonapi"
MNEMONIC = ["ваша", "мнемоническая", "фраза", "из", "24", "слов"]
FRAGMENT_HASH = "ваш_fragment_hash"
FRAGMENT_COOKIES = {"session": "ваша_сессия"}
```

## 🚀 Запуск

1. **Активируйте виртуальное окружение**
```bash
source venv/bin/activate
```

2. **Запустите сервер**
```bash
python main.py
```

3. **Откройте в браузере**
```
http://localhost:8000
```

## 📡 API Endpoints

- `POST /auth` - Авторизация пользователя
- `POST /create-order` - Создание заказа на покупку
- `GET /check-recipient` - Проверка получателя Telegram
- `POST /webhooks/cryptobot` - Webhook для CryptoPay

## 🔧 Конфигурация

### Переменные окружения (.env)
```
BOT_TOKEN=ваш_токен_telegram_бота
CRYPTO_PAY_TOKEN=ваш_токен_cryptopay
DB_PATH=stars.db
JWT_SECRET=ваш_секретный_ключ
STAR_PRICE_USD=0.015
```

### Основная конфигурация (config.py)
- `TONAPI_KEY`: Ваш ключ доступа TonAPI
- `MNEMONIC`: Мнемоническая фраза кошелька (список слов)
- `FRAGMENT_HASH`: Hash для Fragment API
- `FRAGMENT_COOKIES`: Cookies сессии Fragment
- `STAR_PRICE_USD`: Цена за звезду в USD
- `JWT_SECRET`: Секретный ключ для JWT токенов

## 🏗 Архитектура

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Веб-интерфейс  │────│   FastAPI App   │────│   TON Кошелек   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                         │
                              │                         │
                       ┌─────────────────┐    ┌─────────────────┐
                       │  Telegram Bot   │    │  Fragment API   │
                       └─────────────────┘    └─────────────────┘
                              │
                       ┌─────────────────┐
                       │   CryptoPay     │
                       └─────────────────┘
```

## 📊 Схема базы данных

### Таблица Users
- `user_id` (INTEGER PRIMARY KEY)
- `username` (TEXT)
- `avatar_url` (TEXT)
- `created_at` (TIMESTAMP)

### Таблица Orders
- `order_id` (TEXT PRIMARY KEY)
- `user_id` (INTEGER)
- `stars_amount` (INTEGER)
- `price` (REAL)
- `promo_code` (TEXT)
- `discount` (REAL)
- `total` (REAL)
- `payment_method` (TEXT)
- `status` (TEXT)
- `created_at` (TIMESTAMP)
- `recipient` (TEXT)

### Таблица Promo Codes
- `code` (TEXT PRIMARY KEY)
- `discount` (INTEGER)
- `uses` (INTEGER)

## 🔐 Безопасность

- JWT авторизация
- Ограничение запросов (5 запросов/минуту для создания заказов)
- Валидация и санитизация входных данных
- Безопасные операции с кошельком
- Верификация транзакций

## 🐛 Решение проблем

### Частые проблемы

1. **Транзакция не подтверждается**
   - Проверьте баланс кошелька
   - Убедитесь что TonAPI ключ действителен
   - Проверьте интернет соединение

2. **Ошибки Fragment API**
   - Обновите Fragment cookies
   - Проверьте валидность Fragment hash
   - Убедитесь в правах доступа аккаунта

3. **Проблемы с CryptoPay webhook**
   - Проверьте настройку URL webhook
   - Проверьте CryptoPay токен
   - Убедитесь в наличии SSL сертификата

## 🤝 Участие в разработке

1. Сделайте Fork репозитория
2. Создайте ветку для новой функции
3. Внесите изменения
4. Добавьте тесты (если применимо)
5. Отправьте Pull Request

## 📄 Лицензия

Этот проект распространяется под лицензией MIT. Пожалуйста, соблюдайте Условия использования Telegram и правила использования Fragment API.

## ⚠️ Отказ от ответственности

Это программное обеспечение предоставляется "как есть". Пользователи несут ответственность за:
- Безопасность своих мнемонических фраз кошелька
- Соблюдение местного законодательства
- Понимание рисков криптовалют
- Соблюдение Условий использования Telegram

## 🔗 Полезные ссылки

- [Документация TON](https://ton.org/docs/)
- [Fragment API](https://fragment.com/)
- [CryptoPay API](https://help.crypt.bot/crypto-pay-api)
- [Документация FastAPI](https://fastapi.tiangolo.com/)

## 📞 Поддержка

Если у вас есть вопросы или проблемы:
- Создайте [Issue](https://github.com/makcnmovdev/Shop-Star-Telegram-Web-App/issues)
- Обратитесь к [документации](https://github.com/makcnmovdev/Shop-Star-Telegram-Web-App/wiki)

---

**Сделано с ❤️ для экосистемы TON**
