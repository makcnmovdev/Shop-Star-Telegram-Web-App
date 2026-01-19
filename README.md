# 🌟 Telegram Stars Purchase System

A web service for purchasing and sending Telegram Stars using TON blockchain payments.

## 🚀 Features

- **Web Interface**: Modern web UI for purchasing Telegram Stars
- **Multiple Payment Methods**: 
  - Cryptocurrency payments via CryptoPay
  - Direct TON blockchain transfers
- **Telegram Bot Integration**: Automated notifications and management
- **Fragment API Integration**: Direct integration with Telegram's Fragment service
- **Transaction Verification**: Blockchain-based transaction confirmation
- **Rate Limiting**: Built-in protection against abuse
- **JWT Authentication**: Secure user sessions

## 🛠 Tech Stack

- **Backend**: FastAPI (Python)
- **Database**: SQLite with aiosqlite
- **Blockchain**: TON (The Open Network)
- **Payments**: CryptoPay API
- **Frontend**: HTML/CSS/JavaScript
- **Authentication**: JWT tokens

## 📋 Requirements

- Python 3.8+
- TON wallet with sufficient balance
- CryptoPay API token
- Fragment API access
- TonAPI key

## ⚙️ Installation

1. **Clone the repository**
```bash
git clone https://github.com/makcnmovdev/Shop-Star-Telegram-Web-App.git
cd Shop-Star-Telegram-Web-App
```

2. **Run setup script**
```bash
chmod +x setup.sh
./setup.sh
```

3. **Configure your settings**
Edit `.env` and `config.py` files:
```python
BOT_TOKEN = "your_telegram_bot_token"
CRYPTO_PAY_TOKEN = "your_cryptopay_token"
TONAPI_KEY = "your_tonapi_key"
MNEMONIC = ["your", "wallet", "mnemonic", "words"]
FRAGMENT_HASH = "your_fragment_hash"
FRAGMENT_COOKIES = {"session": "your_session"}
```

## 🚀 Usage

1. **Activate virtual environment**
```bash
source venv/bin/activate
```

2. **Start the server**
```bash
python main.py
```

3. **Open in browser**
```
http://localhost:8000
```

## 📡 API Endpoints

- `POST /auth` - User authentication
- `POST /create-order` - Create purchase order
- `GET /check-recipient` - Validate Telegram username
- `POST /webhooks/cryptobot` - CryptoPay webhook handler

## 🔧 Configuration

### Environment Variables (.env)
```
BOT_TOKEN=your_telegram_bot_token
CRYPTO_PAY_TOKEN=your_cryptopay_token
DB_PATH=stars.db
JWT_SECRET=your_secret_key
STAR_PRICE_USD=0.015
```

### Main Configuration (config.py)
- `TONAPI_KEY`: Your TonAPI access key
- `MNEMONIC`: Wallet mnemonic phrase (list of words)
- `FRAGMENT_HASH`: Fragment API hash
- `FRAGMENT_COOKIES`: Fragment session cookies
- `STAR_PRICE_USD`: Price per star in USD
- `JWT_SECRET`: Secret key for JWT tokens

## 🏗 Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Frontend  │────│   FastAPI App   │────│   TON Wallet    │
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

## 🔐 Security Features

- JWT-based authentication
- Rate limiting (5 requests/minute for order creation)
- Input validation and sanitization
- Secure wallet operations
- Transaction verification

## 🐛 Troubleshooting

### Common Issues

1. **Transaction not confirmed**
   - Check wallet balance
   - Verify TonAPI key is valid
   - Ensure network connectivity

2. **Fragment API errors**
   - Update Fragment cookies
   - Check Fragment hash validity
   - Verify account permissions

3. **CryptoPay webhook issues**
   - Verify webhook URL configuration
   - Check CryptoPay token
   - Ensure proper SSL certificate

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License. Please ensure compliance with Telegram's Terms of Service and Fragment API usage guidelines.

## ⚠️ Disclaimer

This software is provided as-is. Users are responsible for:
- Securing their wallet mnemonic phrases
- Complying with local regulations
- Understanding cryptocurrency risks
- Following Telegram's Terms of Service

## 🔗 Links

- [TON Documentation](https://ton.org/docs/)
- [Fragment API](https://fragment.com/)
- [CryptoPay API](https://help.crypt.bot/crypto-pay-api)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

---

**Made with ❤️ for the TON ecosystem**
