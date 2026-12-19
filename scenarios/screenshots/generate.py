"""Draw synthetic payment screenshots (made-up values) for testing screenshot reading.

    python3 scenarios/screenshots/generate.py   -> scenarios/screenshots/*.png and expected.json

Generic layouts in the style of UPI app receipts and a bank app; no real app branding, names or data.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

SHOTS = [
    {"file": "receipt_upi_app.png", "bg": (255, 255, 255), "fg": (32, 33, 36),
     "lines": [("bold", 30, "₹25,000"), ("", 20, "Paid to"), ("bold", 24, "Refund Help Desk"), ("", 20, "refund.help@ybl"),
               ("", 18, ""), ("", 18, "Completed"), ("", 18, "5 Jan 2027, 2:05 pm"), ("", 18, ""),
               ("", 18, "UPI transaction ID"), ("bold", 20, "412809375521"), ("", 18, "From: Sunita S (State Bank of India) ****1234")],
     "expected": {"amount": "25000", "datetime": "2027-01-05T14:05", "bank": "State Bank of India", "utr": "412809375521", "payee": "refund.help@ybl"}},
    {"file": "receipt_dark_app.png", "bg": (24, 26, 33), "fg": (236, 236, 240),
     "lines": [("bold", 22, "Transaction Successful"), ("", 18, "05 Jan 2027 at 11:05 AM"), ("", 18, ""),
               ("", 18, "Paid to"), ("bold", 22, "KYC Update Help"), ("", 18, "kyc.update.help@okaxis"), ("bold", 28, "₹48,500"),
               ("", 18, ""), ("", 18, "Debited from"), ("", 18, "HDFC Bank XXXX7730"), ("", 18, "UTR: 633820147755")],
     "expected": {"amount": "48500", "datetime": "2027-01-05T11:05", "bank": "HDFC Bank", "utr": "633820147755", "payee": "kyc.update.help@okaxis"}},
    {"file": "bank_app_statement.png", "bg": (245, 247, 250), "fg": (20, 30, 60),
     "lines": [("bold", 22, "Account Statement - ICICI Bank"), ("", 18, "A/c XX0912"), ("", 18, ""),
               ("", 18, "04-01-2027 11:20"), ("", 18, "UPI/DR/702210559843/JOB TASK PAY"), ("bold", 22, "Debit  Rs. 1,20,000.00"),
               ("", 18, "Balance  Rs. 3,512.40")],
     "expected": {"amount": "120000", "datetime": "2027-01-04T11:20", "bank": "ICICI Bank", "utr": "702210559843", "payee": "JOB TASK PAY"}},
]


def draw(shot: dict) -> None:
    img = Image.new("RGB", (720, 1280), shot["bg"])
    d = ImageDraw.Draw(img)
    y = 120
    for weight, size, text in shot["lines"]:
        font = ImageFont.truetype(BOLD if weight else FONT, size * 2)
        if text:
            w = d.textlength(text, font=font)
            d.text(((720 - w) / 2, y), text, fill=shot["fg"], font=font)
        y += int(size * 2 * 1.6)
    d.text((24, 1230), "DEMO · SYNTHETIC SCREENSHOT", fill=(150, 150, 150), font=ImageFont.truetype(FONT, 20))
    img.save(HERE / shot["file"])


if __name__ == "__main__":
    for s in SHOTS:
        draw(s)
    (HERE / "expected.json").write_text(json.dumps({s["file"]: s["expected"] for s in SHOTS}, indent=2) + "\n")
    print("wrote", ", ".join(s["file"] for s in SHOTS))
