"""Server-authoritative integer-cent installment estimates."""
FEES = {6: 38800, 12: 68800, 18: 98800}

def quote(price: int, down: int, months: int) -> dict:
    if type(price) is not int or type(down) is not int or type(months) is not int:
        raise ValueError("Invalid monetary inputs")
    if not 0 < price <= 9_999_999_999 or not (price+3)//4 <= down <= price or months not in FEES:
        raise ValueError("Invalid price, down payment or term")
    fee = 0 if down == price else FEES[months]
    balance = price - down + fee
    n = 0 if down == price else months
    payment = balance // n if n else 0
    return dict(price=price, down=down, months=n, fee=fee, balance=balance,
                payment=payment, final_payment=balance-payment*(n-1) if n else 0,
                total=price+fee)
