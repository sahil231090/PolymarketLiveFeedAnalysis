from config.settings import DEPTH_LEVELS


def analyse_book(data):
    asks = [(float(price), float(quantity)) for price, quantity in data["a"]]
    bids = [(float(price), float(quantity)) for price, quantity in data["b"]]

    asks.sort(key=lambda level: level[0])
    bids.sort(key=lambda level: level[0], reverse=True)

    if not asks or not bids:
        return None, []

    best_ask, best_ask_qty = asks[0]
    best_bid, best_bid_qty = bids[0]

    mid = (best_bid + best_ask) / 2
    spread = best_ask - best_bid
    metrics = {
        "best_bid": best_bid,
        "best_ask": best_ask,
        "mid": mid,
        "spread": spread,
        "spread_bps": spread / mid * 10000 if mid else 0,
    }

    for depth in DEPTH_LEVELS:
        bid_depth = sum(quantity for _, quantity in bids[:depth])
        ask_depth = sum(quantity for _, quantity in asks[:depth])
        total_depth = bid_depth + ask_depth
        metrics[f"bid_depth_{depth}"] = bid_depth
        metrics[f"ask_depth_{depth}"] = ask_depth
        metrics[f"imbalance_{depth}"] = (
            (bid_depth - ask_depth) / total_depth if total_depth else 0
        )

    total_top_quantity = best_bid_qty + best_ask_qty
    microprice = (
        (best_ask * best_bid_qty + best_bid * best_ask_qty)
        / total_top_quantity
        if total_top_quantity
        else mid
    )
    metrics["microprice"] = microprice
    metrics["microprice_deviation"] = microprice - mid

    metrics["bid_concentration_5_20"] = (
        metrics["bid_depth_5"] / metrics["bid_depth_20"]
        if metrics["bid_depth_20"]
        else 0
    )
    metrics["ask_concentration_5_20"] = (
        metrics["ask_depth_5"] / metrics["ask_depth_20"]
        if metrics["ask_depth_20"]
        else 0
    )

    levels = []
    for side, book in (("bid", bids), ("ask", asks)):
        for rank, (price, quantity) in enumerate(book, 1):
            levels.append({
                "side": side,
                "rank": rank,
                "price": price,
                "quantity": quantity,
                "notional": price * quantity,
            })

    return metrics, levels
