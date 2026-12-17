"""Offline tests: python3 tests/test_cornix_signal.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cornix_signal as C  # noqa: E402


def build(**p):
    s = C.normalize(p)
    return s, C.validate(s), C.build_text(s)


def test_valid_dca_with_tps_and_trailing():
    s, (err, warn), text = build(symbol="SOLUSDT", entries=[151.2, 150.1, 148.9], stop=146.5, tps=[153, 155, 158],
                                 leverage=5, trail_tp=0.5, stop_trailing="moving_2_target", trigger="target:2")
    assert not err, err
    assert s["side"] == "long"
    assert "#SOL/USDT" in text and "Signal Type: Regular (Long)" in text and "Leverage: Isolated (5X)" in text
    assert "Trailing Configuration:" in text
    assert "Take-Profit: Percentage (0.5%)" in text
    assert "Stop: Moving 2 Target - Trigger: Target (2)" in text


def test_all_stop_trailing_formats():
    base = dict(symbol="BTCUSDT", entries=[100, 99], stop=97, tps=[102, 104], leverage=5)
    cases = {
        ("breakeven", "target:1", None): "Stop: Breakeven - Trigger: Target (1)",
        ("breakeven", "percent:0.05", None): "Stop: Breakeven - Trigger: Percent (0.05%)",
        ("moving_target", "target:1", None): "Stop: Moving Target - Trigger: Target (1)",
        ("percent_below_highest", "percent:0.6", 0.3): "Stop: Percent Below Highest (0.3%) - Trigger: Percent (0.6%)",
        ("percent_below_highest", "target:1", 0.2): "Stop: Percent Below Highest (0.2%) - Trigger: Target (1)",
        ("percent_below_triggers", "percent:0", 0.4): "Stop: Percent Below Triggers (0.4%) - Trigger: Percent (0.0%)",
    }
    for (st, trig, pct), line in cases.items():
        s, (err, _), text = build(**base, stop_trailing=st, trigger=trig, stop_trailing_pct=pct)
        assert not err, (st, err)
        assert line in text, (line, text)


def test_errors():
    _, (err, _), _ = build(symbol="X", side="long", entries=[100, 99], stop=101, leverage=5)  # stop on the wrong side
    assert any("below every entry" in e for e in err)
    _, (err, _), _ = build(symbol="X", entries=[float(100 - i) for i in range(11)], stop=80)
    assert any("at most 10" in e for e in err)
    _, (err, _), _ = build(symbol="X", entries=[100, 99], stop=97, tps=[102], stop_trailing="moving_target",
                           trigger="percent:1")
    assert any("Target trigger" in e for e in err)
    _, (err, _), _ = build(symbol="X", entries=[100, 99], stop=97, tps=[102], stop_trailing="moving_2_target",
                           trigger="target:1")
    assert any("Target (2)" in e for e in err)
    _, (err, _), _ = build(symbol="X", entries=[100, 99], stop=97, tps=[102], stop_trailing="breakeven",
                           trigger="target:3")
    assert any("only 1 take-profit" in e for e in err)
    _, (err, _), _ = build(symbol="X", entries=[100, 99], stop=97, trail_entry=0.2)
    assert any("minimum 0.4" in e for e in err)
    _, (err, _), _ = build(symbol="X", entries=[100, 99, 98], stop=97, signal_type="breakout")
    assert any("Breakout" in e for e in err)


def test_zone_and_market():
    _, (err, _), text = build(symbol="BTCUSDT", entries=[100, 105], stop=95, tps=[110], entry_zone=True, side="long")
    assert not err and "Entry Zone: 100-105" in text, text
    _, (err, _), text = build(symbol="BTCUSDT", side="short", market_entry=True, stop=110, tps=[90])
    assert "Buy at current price" in text and "Sell at" not in text


def test_parse_roundtrip_and_dash():
    s, _, text = build(symbol="SOLUSDT", entries=[151.2, 150.1], stop=146.5, tps=[153, 155], leverage=5,
                       stop_trailing="percent_below_highest", stop_trailing_pct=0.4, trigger="percent:0.8")
    p = C.parse_text(text)
    assert p["entries"] == [151.2, 150.1] and p["tps"] == [153, 155] and p["stop"] == 146.5
    assert p["stop_trailing"] == "percent_below_highest" and p["trigger"] == ("percent", 0.8)
    bad = C.parse_text(Path(__file__).resolve().parents[1].joinpath("examples", "signal_to_check.txt").read_text())
    assert any("long dash" in m for m in bad["raw_issues"])
    fixed = C.normalize({k: v for k, v in C.parse_text(Path(__file__).resolve().parents[1].joinpath(
        "examples", "signal_to_check.txt").read_text().replace("–", "-")).items() if k != "raw_issues"})
    err, _ = C.validate(fixed)
    assert any("Target (2)" in e for e in err), err          # Moving 2 Target with Target (1)


def parsed(text, ref=None):
    return C.parse_signal(text, ref)


def test_cornix_keywords_free_text():
    # prices on one line, no colons, pair without '#', SL keyword, Sell as TP keyword
    s, err, warn, notes = parsed("BTC/USDT\nBuy 100 300 200 400\nSell 450 500\nSL 90\nLev 10x")
    assert not err, err
    assert s["symbol"] == "BTCUSDT" and s["side"] == "long" and s["leverage"] == 10
    assert s["entries"] == [400, 300, 200, 100], s["entries"]      # sorted by direction like Cornix
    assert s["tps"] == [450, 500] and s["stop"] == 90
    s, err, _, _ = parsed("#ETHUSDT SHORT\nEntry: 2000 - 2050\nTP1: 1900\nTP2: 1800\nStop Loss: 2150")
    assert not err, err
    assert s["side"] == "short" and s["entries"] == [2000, 2050] and s["tps"] == [1900, 1800] and s["stop"] == 2150


def test_direct_leverage_breakout_zone_amount():
    s, err, _, _ = parsed("SOL/USDT\nShort Isolated x5\nEnter below 100-98\nTarget 1: 95\nTarget 2: 90\nStop: 103")
    assert not err, err
    assert s["side"] == "short" and s["leverage"] == 5 and s["leverage_type"] == "isolated"
    assert s["signal_type"] == "breakout" and len(s["entries"]) == 2
    s, err, _, _ = parsed("#XRP/USDT\nBuy zone 0.50-0.52\nTake Profit 1: 0.55\nStop: 0.48\nAmount per trade 5%\n"
                          "Risk management: Risk 1% - 1.5% of balance")
    assert not err, err
    assert s["entry_zone"] and s["entries"] == [0.5, 0.52] and s["amount_pct"] == 5 and s["risk_pct"] == 1
    s, _, _, _ = parsed("🚀 #DOGE/USDT\n📍 Entry: 0.1 (40%)\n🎯 TP: 0.12\n⛔ Stop: 0.09\nRM: 10.0%")
    assert s["entries"] == [0.1] and s["tps"] == [0.12] and s["stop"] == 0.09 and s["risk_pct"] == 10


def test_price_scale():
    # one price written without "0." inside an otherwise normal signal
    s, err, _, notes = parsed("#ADA/USDT\nEntry: 0.4256\nTP: 0.44\nStop: 4100")
    assert s["stop"] == 0.41 and notes and not err, (s["stop"], notes, err)
    # whole signal without decimals: needs the exchange price
    s, err, _, notes = parsed("#ADA/USDT\nEntry: 4256\nTP: 4400\nStop: 4100", ref=0.43)
    assert s["entries"] == [0.4256] and s["tps"] == [0.44] and s["stop"] == 0.41, s
    # satoshi style from the Cornix docs: 30K = 0.0003
    s, _, _, _ = parsed("#ABC/BTC\nBuy 30K\nSell 33K\nStop 27K", ref=0.000301)
    assert s["entries"] == [0.0003] and s["stop"] == 0.00027



def test_one_letter_symbol():
    s, err, _, _ = parsed("# QUSDT\nSignal Type: Regular (Short)\nEntry Targets:\n1) 0.02223\n2) 0.02252\n"
                          "Stop loss:\n0.02365")
    assert s["symbol"] == "QUSDT" and s["stop"] == 0.02365 and not err, (s["symbol"], err)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
