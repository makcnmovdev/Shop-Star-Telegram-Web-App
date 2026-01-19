#!/bin/bash

# Telegram Stars Purchase System Setup Script

echo "🌟 Setting up Telegram Stars Purchase System..."

# Check Python version
python_version=$(python3 --version 2>&1 | grep -Po '(?<=Python )\d+\.\d+')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then
    echo "✅ Python $python_version is compatible"
else
    echo "❌ Python $python_version is not compatible. Please install Python 3.8 or higher."
    exit 1
fi

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Copy environment file
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration"
else
    echo "✅ .env file already exists"
fi

# Create config.py template if it doesn't exist
if [ ! -f config.py ]; then
    echo "📝 Creating config.py template..."
    cat > config.py << 'EOF'
# Telegram Bot Configuration
BOT_TOKEN = "your_telegram_bot_token"

# CryptoPay Configuration  
CRYPTO_PAY_TOKEN = "your_cryptopay_token"

# TonAPI Configuration
TONAPI_KEY = "your_tonapi_key"

# Wallet Configuration (IMPORTANT: Keep this secure!)
MNEMONIC = ["word1", "word2", "word3", "..."]  # Your 24-word mnemonic

# Fragment API Configuration
FRAGMENT_HASH = "your_fragment_hash"
FRAGMENT_COOKIES = {
    "session": "your_session_cookie"
}

# Application Configuration
JWT_SECRET = "your_jwt_secret_key"
STAR_PRICE_USD = 0.015
DB_PATH = "stars.db"
EOF
    echo "⚠️  Please edit config.py with your actual configuration"
else
    echo "✅ config.py already exists"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and config.py with your configuration"
echo "2. Run: source venv/bin/activate"
echo "3. Run: python main.py"
echo ""
echo "📚 Documentation: https://github.com/your-repo/STARS"
echo "🐛 Issues: https://github.com/your-repo/STARS/issues"
