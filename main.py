import os
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from textblob import TextBlob

# Environment variables from GitHub Secrets
SENDER = os.environ.get("SENDER")
PASSWORD = os.environ.get("PASSWORD")
NEWS_API_KEY = os.environ.get("NEWS_API_KEY")
EMAIL = "tabullington3@gmail.com"

# Your portfolio
TICKERS = {
    "META": 8,
    "AMZN": 30,
    "GOOGL": 10,
    "NVDA": 20,
    "MSFT": 10,
    "DIS": 10,
    "AGI": 30,
    "NFLX": 4,
    "SPGI": 8,
    "WMT": 25,
    "CLS": 10,
    "RELY": 200,
    "GENI": 250,
    "FENC": 25,
    "OCUL": 7
}

def calculate_rsi(data, period=14):
    delta = data.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def calculate_macd(data):
    exp1 = data.ewm(span=12).mean()
    exp2 = data.ewm(span=26).mean()
    macd = exp1 - exp2
    signal = macd.ewm(span=9).mean()
    return macd, signal

def get_news_sentiment(ticker):
    try:
        url = f"https://newsapi.org/v2/everything?q={ticker}&apiKey={NEWS_API_KEY}"
        r = requests.get(url).json()
        articles = r.get("articles", [])[:5]
        score = 0
        for a in articles:
            blob = TextBlob(a["title"])
            score += blob.sentiment.polarity
        return score / len(articles) if articles else 0
    except:
        return 0

def unusual_options_activity(stock):
    try:
        if not stock.options:
            return 1
        options = stock.option_chain(stock.options[0])
        call_vol = options.calls['volume'].sum()
        put_vol = options.puts['volume'].sum()
        ratio = call_vol / put_vol if put_vol > 0 else 1
        return ratio
    except:
        return 1

def send_report():
    html = "<h2>🚀 Aggressive AI Trading Dashboard</h2>"
    total_value = 0

    for ticker, shares in TICKERS.items():
        stock = yf.Ticker(ticker)
        hist = stock.history(period="3mo")

        if hist.empty:
            continue

        price = hist["Close"].iloc[-1]

        rsi = calculate_rsi(hist["Close"]).iloc[-1]
        macd, signal = calculate_macd(hist["Close"])
        macd_cross = macd.iloc[-1] > signal.iloc[-1]

        ma20 = hist["Close"].rolling(20).mean().iloc[-1]
        ma50 = hist["Close"].rolling(50).mean().iloc[-1]

        vol_spike = hist["Volume"].iloc[-1] > hist["Volume"].rolling(30).mean().iloc[-1] * 1.5

        news_score = get_news_sentiment(ticker)
        options_ratio = unusual_options_activity(stock)

        # Aggressive AI scoring
        score = 0
        score += 20 if macd_cross else -10
        score += 15 if rsi < 30 else (-15 if rsi > 70 else 0)
        score += 15 if price > ma20 else -10
        score += 10 if vol_spike else 0
        score += 20 if options_ratio > 1.5 else 0
        score += 10 if news_score > 0 else -5

        probability = min(max(50 + score, 0), 100)

        signal_text = "BUY" if probability > 65 else ("SELL" if probability < 40 else "HOLD")

        position_value = price * shares
        total_value += position_value

        html += f"""
        <h3>{ticker}</h3>
        Price: ${price:.2f}<br>
        Shares: {shares}<br>
        Position Value: ${position_value:,.2f}<br>
        RSI: {rsi:.2f}<br>
        MACD Bullish: {macd_cross}<br>
        Options Call/Put Ratio: {options_ratio:.2f}<br>
        News Sentiment: {news_score:.2f}<br>
        <b>AI Bullish Probability: {probability}%</b><br>
        <b>Suggested Action: {signal_text}</b><hr>
        """

    html += f"<h2>Total Portfolio Value: ${total_value:,.2f}</h2>"

    msg = MIMEMultipart()
    msg['From'] = SENDER
    msg['To'] = EMAIL
    msg['Subject'] = "5:30 AM Aggressive AI Stock Intelligence"
    msg.attach(MIMEText(html, 'html'))

    server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
    server.login(SENDER, PASSWORD)
    server.send_message(msg)
    server.quit()

if __name__ == "__main__":
    send_report()



