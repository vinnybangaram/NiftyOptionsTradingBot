from flask import Flask, jsonify
from flask_cors import CORS

from data.data_fetcher import get_nifty_data
from indicators.indicators import add_indicators
from strategy.strategy import generate_signal
from options_engine.atm_selector import get_atm_strike
from options_engine.oi_analysis import analyze_oi

from execution.trade_tracker import (
    check_entry,
    check_exit,
    end_of_day_report,
    export_to_excel,
    active_trade
)

app = Flask(__name__)
CORS(app)


@app.route("/data")
def get_data():

    # =========================
    # 1️⃣ FETCH DATA
    # =========================
    df = get_nifty_data()

    if df is None or df.empty:
        return jsonify({
            "signal": "WAIT ⏳ (No Data)",
            "price": 0,
            "report": end_of_day_report()
        })

    df = add_indicators(df)

    signal = generate_signal(df)

    nifty_price = df["Close"].iloc[-1]
    atm = get_atm_strike(nifty_price)

    oi = analyze_oi(atm)
    support = oi["support"]
    resistance = oi["resistance"]

    # =========================
    # 2️⃣ TREND (EMA BASED)
    # =========================
    ema20 = df["EMA20"].iloc[-1]
    ema50 = df["EMA50"].iloc[-1]

    trend = "SIDEWAYS"
    if ema20 > ema50:
        trend = "UPTREND"
    elif ema20 < ema50:
        trend = "DOWNTREND"

    # =========================
    # 🔥 DEFAULT VALUES
    # =========================
    final_signal = "WAIT ⏳"
    entry = None
    sl = None
    target1 = None
    target2 = None
    trade_valid = True
    filter_reason = ""

    # =========================
    # 🔥 FILTERS FIRST
    # =========================

    # =========================
# 🔥 FILTERS (SMART VERSION)
# =========================

    warnings = []

    # Momentum
    momentum = None
    if len(df) >= 5:
        momentum = abs(df["Close"].iloc[-1] - df["Close"].iloc[-5])
        if momentum < 10:   # 🔥 reduced strictness
            warnings.append("Low Momentum")

    # Candle strength
    last = df.iloc[-1]
    candle_body = abs(last["Close"] - last["Open"])
    candle_range = last["High"] - last["Low"]

    if candle_range == 0 or candle_body < (0.4 * candle_range):  # 🔥 relaxed
        warnings.append("Weak Candle")

    # Distance filter (VERY IMPORTANT FIX)
    near_level = False
    if abs(resistance - nifty_price) < 10 or abs(nifty_price - support) < 10:
        near_level = True
        warnings.append("Near Level")

    # OI strength
    if abs(oi["ce_oi_change"]) < 60000 and abs(oi["pe_oi_change"]) < 60000:
        warnings.append("Weak OI")

    # =========================
    # ⚡ ENTRY LOGIC (SMART)
    # =========================

    allow_trade = True

    # 🚫 Only block in worst cases
    if "Low Momentum" in warnings and "Weak Candle" in warnings:
        allow_trade = False

    # =========================
    # ⚡ EARLY ENTRY
    # =========================

    if allow_trade:

        if (
            trend == "UPTREND"
            and oi["pe_oi_change"] > oi["ce_oi_change"]
            and nifty_price > support
        ):
            final_signal = "EARLY BUY CALL ⚡"
            entry = nifty_price
            sl = nifty_price - 40
            target1 = nifty_price + 80
            target2 = nifty_price + 150

        elif (
            trend == "DOWNTREND"
            and oi["ce_oi_change"] > oi["pe_oi_change"]
            and nifty_price < resistance
        ):
            final_signal = "EARLY BUY PUT ⚡"
            entry = nifty_price
            sl = nifty_price + 40
            target1 = nifty_price - 80
            target2 = nifty_price - 150

    # =========================
    # 🚀 CONFIRMED ENTRY
    # =========================

    if allow_trade and entry is None:

        if signal == "BUY CALL" and nifty_price > resistance:

            if abs(nifty_price - resistance) < 15:
                final_signal = "BUY CALL 🚀"
                entry = resistance
                sl = resistance - 50
                target1 = resistance + 100
                target2 = resistance + 200

        elif signal == "BUY PUT" and nifty_price < support:

            if abs(nifty_price - support) < 15:
                final_signal = "BUY PUT 🔻"
                entry = support
                sl = support + 50
                target1 = support - 100
                target2 = support - 200

    # =========================
    # 🚫 FINAL CLEANUP
    # =========================

    if entry is None:
        if warnings:
            final_signal = f"WAIT ⏳ ({', '.join(warnings)})"
        else:
            final_signal = "WAIT ⏳"

    # =========================
    # ✅ TRADE ENGINE
    # =========================

    if entry is not None and "BUY" in final_signal:
        check_entry(final_signal, entry)

    if sl is not None and target1 is not None:
        check_exit(nifty_price, sl, target1)


    if active_trade:
        if "CALL" in active_trade["type"]:
            active_trade["pnl"] = nifty_price - active_trade["entry"]
        else:
            active_trade["pnl"] = active_trade["entry"] - nifty_price    

    # =========================
    # 📊 REPORT
    # =========================

    report = end_of_day_report(nifty_price)

    # =========================
    # 🔥 RESPONSE
    # =========================

    return jsonify({
        "price": round(nifty_price, 2),
        "atm": atm,
        "signal": final_signal,
        "trend": trend,
        "entry": entry,
        "sl": sl,
        "target1": target1,
        "target2": target2,
        "support": support,
        "resistance": resistance,
        "pcr": oi["pcr"],
        "ce_change": oi["ce_oi_change"],
        "pe_change": oi["pe_oi_change"],
        "report": report,
        "debug": {
        "warnings": warnings,
        "trend": trend,
        "momentum": momentum,
        "near_level": near_level
    }
    })


@app.route("/export")
def export():

    file = export_to_excel()

    return jsonify({
        "message": "Export successful",
        "file": file
    })


if __name__ == "__main__":
    app.run(debug=True)