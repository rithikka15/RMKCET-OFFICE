"""Convert a number to Indian-English words (lakh/crore system) for 'Rupees in words'."""

ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
        "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
        "Seventeen", "Eighteen", "Nineteen"]
TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _two_digit(n):
    if n < 20:
        return ONES[n]
    return (TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")).strip()


def _three_digit(n):
    if n >= 100:
        rest = n % 100
        return ONES[n // 100] + " Hundred" + (" " + _two_digit(rest) if rest else "")
    return _two_digit(n)


def number_to_words(n):
    """Indian numbering: ones/thousands/lakhs/crores."""
    n = int(round(n))
    if n == 0:
        return "Zero"
    parts = []
    crore = n // 10000000
    n %= 10000000
    lakh = n // 100000
    n %= 100000
    thousand = n // 1000
    n %= 1000
    hundred = n

    if crore:
        parts.append(_three_digit(crore) + " Crore")
    if lakh:
        parts.append(_three_digit(lakh) + " Lakh")
    if thousand:
        parts.append(_three_digit(thousand) + " Thousand")
    if hundred:
        parts.append(_three_digit(hundred))
    return " ".join(parts)


def rupees_in_words(amount):
    amount = float(amount)
    rupees = int(amount)
    paise = int(round((amount - rupees) * 100))
    words = number_to_words(rupees) + " Rupees"
    if paise:
        words += " and " + number_to_words(paise) + " Paise"
    words += " Only"
    return words


if __name__ == "__main__":
    for v in [0, 5, 100, 1250, 15000, 206100, 1234567, 100000]:
        print(v, "->", rupees_in_words(v))
