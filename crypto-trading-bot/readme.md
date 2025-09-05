# 🚀 Advanced Cryptocurrency Trading Bot

A production-ready, Telegram-controlled cryptocurrency scalping bot with advanced technical analysis, risk management, and backtesting capabilities.

## ⚡ Key Features

### 🤖 **100% Telegram Controlled**
- Complete bot control via Telegram interface
- No command line interaction required
- Interactive inline keyboards for easy navigation
- Real-time notifications and alerts

### 📊 **Advanced Trading Strategy**
- Multi-timeframe scalping strategy (1m, 5m, 15m)
- 7+ technical indicators (EMA, RSI, MACD, Bollinger Bands, ATR, VWAP, Volume Delta)
- High-probability signal generation with confidence scoring
- Support for 10+ cryptocurrency pairs simultaneously

### ⚖️ **Comprehensive Risk Management**
- Position sizing based on account risk
- Dynamic stop-loss and take-profit levels
- Daily loss limits and trade count restrictions
- Portfolio risk assessment and monitoring

### 🔬 **Powerful Backtesting Engine**
- Test strategies against historical data
- Comprehensive performance metrics
- Visual equity curves and trade analysis
- Export results to CSV/Excel

### 🛡️ **Production-Ready Safety**
- Testnet mode by default
- User authorization system
- Emergency kill switch
- Comprehensive logging and monitoring

## 📋 Quick Start

### 1. **Installation**

```bash
# Clone the repository
git clone https://github.com/your-username/crypto-trading-bot.git
cd crypto-trading-bot

# Run the automated installer
python install.py
```

The installer will:
- ✅ Check system requirements
- ✅ Create virtual environment
- ✅ Install all dependencies
- ✅ Setup directories and configuration
- ✅ Test the installation

### 2. **Configuration**

Edit the `.env` file with your credentials:

```bash
# Telegram Bot (get from @BotFather)
TELEGRAM_TOKEN=your_telegram_bot_token_here

# User Authorization (get your ID from @userinfobot)
AUTHORIZED_USERS=123456789,987654321

# Binance API Keys (create at binance.com)
BINANCE_API_KEY=your_binance_api_key_here
BINANCE_SECRET_KEY=your_binance_secret_key_here

# Trading Environment (ALWAYS start with testnet!)
USE_TESTNET=true
```

### 3. **Launch**

```bash
# Activate virtual environment
source venv/bin/activate  # Linux/Mac
# OR
venv\Scripts\activate     # Windows

# Start the bot
python main.py
```

### 4. **Telegram Control**

Message your bot on Telegram:
- `/start` - Initialize the bot
- Use the interactive menu to control trading
- Monitor performance in real-time

## 🏗️ Project Structure

```
crypto-trading-bot/
│
├── bot/                    # Telegram bot implementation
│   ├── telegram_bot.py     # Main bot class
│   ├── handlers.py         # Command & callback handlers  
│   └── keyboards.py        # Interactive keyboards
│
├── trading/                # Core trading functionality
│   ├── scalping_strategy.py # Multi-timeframe scalping
│   ├── signal_analyzer.py   # Technical analysis engine
│   ├── risk_management.py   # Position sizing & risk controls
│   ├── backtesting.py      # Backtesting engine
│   └── binance_client.py   # Binance API integration
│
├── database/              # Data management
│   ├── models.py          # SQLAlchemy models
│   └── db_manager.py      # Database operations
│
├── utils/                 # Utilities
│   ├── config.py          # Configuration management
│   ├── logger.py          # Advanced logging
│   └── helpers.py         # Utility functions
│
├── tests/                 # Unit tests
├── main.py               # Application entry point
├── install.py            # Automated installer
├── requirements.txt      # Python dependencies
└── .env.example         # Configuration template
```

## 📊 Trading Strategy Details

### **Multi-Timeframe Analysis**
The bot analyzes multiple timeframes to confirm signals:

- **1m**: Entry timing and quick scalp opportunities
- **5m**: Trend confirmation and momentum
- **15m**: Broader trend alignment

### **Technical Indicators**

| Indicator | Purpose | Settings |
|-----------|---------|----------|
| EMA (9/21) | Trend direction | Fast: 9, Slow: 21 |
| RSI | Overbought/oversold | Period: 14, Levels: 30/70 |
| MACD | Momentum & crossovers | Fast: 12, Slow: 26, Signal: 9 |
| Bollinger Bands | Volatility & mean reversion | Period: 20, Std Dev: 2.0 |
| ATR | Volatility & stop placement | Period: 14 |
| VWAP | Volume-weighted average price | 20-period rolling |
| Volume Delta | Volume confirmation | 1.5x threshold |

### **Signal Generation**
- **Confidence Scoring**: Each signal gets a confidence score (0-1)
- **Multi-Factor Confirmation**: Signals must pass multiple criteria
- **Risk-Reward Analysis**: Automatic stop-loss and take-profit calculation

## ⚖️ Risk Management

### **Position Sizing**
- Based on account balance and risk percentage
- Automatic calculation using stop-loss distance
- Minimum trade amount enforcement

### **Stop Loss Methods**
1. **ATR-based**: Dynamic based on volatility (2x ATR)
2. **Percentage-based**: Fixed percentage (default 1%)
3. **Support/Resistance**: Based on key levels

### **Portfolio Protection**
- Maximum daily loss limits (5% default)
- Maximum concurrent positions (5 default)
- Real-time risk exposure monitoring

## 🔬 Backtesting Features

### **Comprehensive Testing**
- Historical data simulation
- Commission and slippage modeling
- Multiple symbol testing
- Custom date ranges

### **Performance Metrics**
- Total return and Sharpe ratio
- Win rate and profit factor
- Maximum drawdown
- Trade duration analysis

### **Export Options**
- Excel reports with detailed breakdowns
- Visual charts and equity curves
- Trade-by-trade analysis

## 🛡️ Safety & Security

### **API Security**
- IP restriction recommendations
- Read-only permissions where possible
- API key rotation guidelines

### **Trading Safety**
- Testnet mode by default
- Position size limits
- Emergency stop functionality
- Real-time monitoring

### **User Authorization**
- Telegram user ID whitelist
- Command authorization checks
- Activity logging

## 📱 Telegram Interface

### **Main Menu Options**
- 🚀 Start/Stop Trading
- 📊 Portfolio Status
- 💹 Open Positions
- 📈 Signal Analysis
- 📋 Backtesting
- ⚙️ Settings
- ❌ Emergency Stop

### **Real-Time Notifications**
- Trade execution alerts
- P&L updates
- Risk warnings
- System status

## 🔧 Configuration Options

### **Trading Parameters**
```bash
# Symbol selection
DEFAULT_SYMBOLS=BTCUSDT,ETHUSDT,BNBUSDT,SOLUSDT,XRPUSDT

# Risk management
RISK_PER_TRADE=0.02        # 2% risk per trade
MAX_DAILY_LOSS=0.05        # 5% max daily loss
STOP_LOSS_PCT=0.01         # 1% stop loss
TAKE_PROFIT_PCT=0.02       # 2% take profit

# Strategy settings
RSI_OVERBOUGHT=70          # RSI overbought level
RSI_OVERSOLD=30            # RSI oversold level
VOLUME_THRESHOLD=1.5       # Volume spike threshold
```

### **Advanced Settings**
- Custom indicator parameters
- Execution timing controls
- Notification preferences
- Logging levels

## 📈 Performance Monitoring

### **Real-Time Metrics**
- Current P&L and balance
- Open positions status
- Risk exposure levels
- Daily performance stats

### **Historical Analysis**
- Trade history and patterns
- Win/loss distribution
- Performance by symbol
- Monthly returns

## 🧪 Testing & Development

### **Test Suite**
```bash
# Run unit tests
python -m pytest tests/

# Test specific components
python -m pytest tests/test_strategy.py
python -m pytest tests/test_backtesting.py
```

### **Development Mode**
- Mock data for testing
- Debug logging levels
- Paper trading simulation

## ⚠️ Important Warnings

### **Trading Risks**
- **Cryptocurrency trading involves significant risk**
- **Past performance does not guarantee future results**
- **Never invest more than you can afford to lose**
- **This bot is provided as-is with no guarantees**

### **Usage Guidelines**
1. **ALWAYS start with testnet**
2. **Test thoroughly with small amounts**
3. **Monitor trades actively**
4. **Set appropriate risk limits**
5. **Keep API keys secure**

## 🐛 Troubleshooting

### **Common Issues**

**TA-Lib Installation Failed**
```bash
# Linux/Ubuntu
sudo apt-get install build-essential python3-dev
pip install TA-Lib

# macOS
brew install ta-lib
pip install TA-Lib

# Windows
pip install --find-links https://ta-lib.github.io/ta-lib-python/ TA-Lib
```

**Bot Not Responding**
- Check Telegram token validity
- Verify user ID authorization
- Check network connectivity
- Review logs for errors

**API Errors**
- Verify API key permissions
- Check IP restrictions
- Ensure sufficient balance
- Validate symbol formats

### **Log Files**
- Main log: `logs/trading_bot.log`
- Error details in rotating logs
- Debug mode for detailed output

## 📚 Additional Resources

### **Documentation**
- [Binance API Documentation](https://binance-docs.github.io/apidocs/)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [TA-Lib Documentation](https://ta-lib.github.io/ta-lib-python/)

### **Trading Education**
- Technical analysis fundamentals
- Risk management principles
- Cryptocurrency market basics

## 🤝 Contributing

We welcome contributions! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

### **Development Setup**
```bash
# Install development dependencies
pip install -r requirements.txt
pip install -e .

# Run tests
python -m pytest

# Code formatting
black crypto-trading-bot/
flake8 crypto-trading-bot/
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚖️ Disclaimer

**THIS SOFTWARE IS PROVIDED "AS IS" WITHOUT WARRANTY OF ANY KIND. THE AUTHORS AND CONTRIBUTORS ARE NOT RESPONSIBLE FOR ANY TRADING LOSSES, DAMAGES, OR OTHER CONSEQUENCES ARISING FROM THE USE OF THIS SOFTWARE.**

**CRYPTOCURRENCY TRADING INVOLVES SUBSTANTIAL RISK OF LOSS AND IS NOT SUITABLE FOR ALL INVESTORS. PAST PERFORMANCE IS NOT INDICATIVE OF FUTURE RESULTS.**

---

## 🎯 Quick Commands Reference

```bash
# Installation
python install.py

# Activation (Linux/Mac)
source venv/bin/activate

# Activation (Windows)  
venv\Scripts\activate

# Launch bot
python main.py

# Run tests
python -m pytest

# Check logs
tail -f logs/trading_bot.log
```

---

**Made with ❤️ for the crypto trading community**

**⚠️ Remember: Always test on testnet first and never risk more than you can afford to lose!**