"""Scenario generator (plan #7, issue #9): synthetic evidence drawn by code (ADR 007).

For each scenarios/<case>/expected.json this writes, next to it (or under --out/<case>/):
  - screenshot.png  a clearly fake UPI payment screen ("SAMPLE - NOT A REAL PAYMENT")
  - sms.txt         the bank SMS for the same payment

Because the evidence is drawn from expected.json, every test knows the exact right answer.
The output is deterministic: no randomness, no dates from the clock, no image metadata
(the same font and Pillow version give byte-identical files).

Run:  python3 scenarios/generate.py                  # every case, files written next to expected.json
      python3 scenarios/generate.py --out /tmp/out   # write somewhere else
      python3 scenarios/generate.py 01_sunita_fake_kyc

Only synthetic data: invented names, UTRs and UPI IDs, invented payment-app names (PayQuick ...),
no real logos. Pillow is needed here only; server.py never imports this file.
Field reference: scenarios/README.md.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Optional

try:  # Pillow is needed only to draw screenshots; reading expected.json and the SMS work without it
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:  # pragma: no cover
    Image = None

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:  # allow `python3 scenarios/generate.py` from anywhere
    sys.path.insert(0, str(HERE.parent))

from agents.shared.models import ExtractedField, ExtractedRecord  # noqa: E402
from agents.drafting.prechecks import fmt_inr  # noqa: E402

FLAGS = {"blurry", "cropped", "two_transfers", "missing_utr", "sms_only"}
LANGUAGES = {"en", "hi"}
REQUIRED = ("case_id", "utr", "amount_inr", "txn_datetime", "bank", "payee_handle",
            "scam_type", "coerced", "language")
RECORD_FIELDS = ("utr", "amount_inr", "txn_datetime", "bank", "payee_handle")
WATERMARK = "SAMPLE - NOT A REAL PAYMENT"
APP_COLORS = {"PayQuick": (46, 84, 160), "RupeeRail": (120, 60, 140), "SetuPay": (20, 120, 100)}
W, H = 540, 1000

BANK_SHORT = {"State Bank of India": "SBI", "HDFC Bank": "HDFC", "ICICI Bank": "ICICI", "Axis Bank": "Axis",
              "Kotak Mahindra Bank": "Kotak", "Punjab National Bank": "PNB", "Bank of Baroda": "BoB"}

# One English SMS style per bank, in the style of agents/shared/demo.py. {ref} is empty when there is no UTR.
SMS_EN = {
    "State Bank of India": "Rs.{amt_c}.00 debited from A/c XX{acct} on {when} to {to}{ref}. "
                           "Not you? Call 1800-XXX-XXXX -SBI",
    "HDFC Bank": "Dear Customer, INR {amt_c}.00 debited from a/c **{acct} on {date} at {time} to {to}.{ref} "
                 "-HDFC Bank",
    "ICICI Bank": "Rs {amt}.00 transferred from A/c XX{acct} on {when} to {to}{ref}. -ICICI Bank",
    "Punjab National Bank": "Your a/c no. XXXXXXXX{acct} is debited for Rs.{amt}.00 on {when} and credited "
                            "to {to}{ref} -PNB",
    "Axis Bank": "INR {amt_c}.00 debited from A/c no. XX{acct} on {when} to {to}.{ref} - Axis Bank",
    "Bank of Baroda": "Rs.{amt} debited from A/c XX{acct} on {when} via UPI to {to}.{ref} -Bank of Baroda",
}
SMS_EN_DEFAULT = "Rs.{amt_c} debited from A/c XX{acct} on {when} to {to}{ref}. -{short}"
SMS_HI = "₹{amt_c} आपके खाते XX{acct} से UPI द्वारा {when} पर {to} को डेबिट किए गए।{ref} -{short}"


# ---------------------------------------------------------------- reading expected.json

def validate_expected(data: dict, where: str = "expected.json") -> dict:
    """Check one expected.json and return it with defaults filled in. Raises ValueError."""
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise ValueError(f"{where}: missing fields {missing}")
    d = {"flags": [], "app_name": "PayQuick", "account_last4": "0000", "extra_transfers": [], **data}
    bad_flags = set(d["flags"]) - FLAGS
    if bad_flags:
        raise ValueError(f"{where}: unknown flags {sorted(bad_flags)}")
    if d["language"] not in LANGUAGES:
        raise ValueError(f"{where}: language must be one of {sorted(LANGUAGES)}")
    for t in [d] + list(d["extra_transfers"]):
        _check_transfer(t, where)
    if (d["utr"] is None) != ("missing_utr" in d["flags"]):
        raise ValueError(f"{where}: utr must be null exactly when the 'missing_utr' flag is set")
    if bool(d["extra_transfers"]) != ("two_transfers" in d["flags"]):
        raise ValueError(f"{where}: extra_transfers must be given exactly when 'two_transfers' is set")
    if not isinstance(d["coerced"], bool):
        raise ValueError(f"{where}: coerced must be true or false")
    if not re.fullmatch(r"\d{4}", str(d["account_last4"])):
        raise ValueError(f"{where}: account_last4 must be 4 digits")
    return d


def _check_transfer(t: dict, where: str) -> None:
    if t.get("utr") is not None and not re.fullmatch(r"\d{12}", str(t["utr"])):
        raise ValueError(f"{where}: utr must be 12 digits or null")
    if not isinstance(t.get("amount_inr"), int) or t["amount_inr"] <= 0:
        raise ValueError(f"{where}: amount_inr must be a whole number of rupees above 0")
    try:
        datetime.fromisoformat(t["txn_datetime"])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"{where}: txn_datetime must look like 2027-01-05T11:05") from None
    if not t.get("payee_handle"):
        raise ValueError(f"{where}: payee_handle is required")


def load_expected(path: Path) -> dict:
    return validate_expected(json.loads(Path(path).read_text(encoding="utf-8")), str(path))


def to_record(expected: dict, source: str = "screenshot") -> ExtractedRecord:
    """The ExtractedRecord a perfect Extractor would return (values as plain text, confidence 1)."""
    rec = ExtractedRecord()
    for key in RECORD_FIELDS:
        value = expected.get(key)
        if value is not None:
            setattr(rec, key, ExtractedField(value=str(value), confidence=1.0, source=source))
    rec.missing_fields = [k for k in RECORD_FIELDS if getattr(rec, k) is None]
    return rec


# ---------------------------------------------------------------- SMS

def sms_text(expected: dict) -> str:
    """The bank SMS (one message per transfer, separated by a blank line)."""
    return "\n\n".join(_one_sms(expected, t) for t in [expected] + list(expected["extra_transfers"])) + "\n"


def _one_sms(exp: dict, t: dict) -> str:
    dt = datetime.fromisoformat(t["txn_datetime"])
    payee = t["payee_handle"]
    hindi = exp["language"] == "hi"
    to = payee if hindi or "@" not in payee else f"VPA {payee}"
    if t.get("utr"):
        ref = f" UPI Ref {t['utr']}" if hindi else (f" UPI:{t['utr']}" if exp["bank"] == "HDFC Bank"
                                                    else f" UPI Ref No {t['utr']}")
    else:
        ref = ""
    template = SMS_HI if hindi else SMS_EN.get(exp["bank"], SMS_EN_DEFAULT)
    return template.format(amt=t["amount_inr"], amt_c=fmt_inr(t["amount_inr"]), acct=exp["account_last4"],
                           when=f"{dt:%d-%m-%y %H:%M}", date=f"{dt:%d-%m-%y}", time=f"{dt:%H:%M}",
                           to=to, ref=ref, short=BANK_SHORT.get(exp["bank"], exp["bank"]))


# ---------------------------------------------------------------- screenshot

FONT_CANDIDATES = {
    False: ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/Library/Fonts/Arial Unicode.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
            "C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf"],
    True: ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
           "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
           "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
           "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
           "DejaVuSans-Bold.ttf"],
}


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False):
    """A system font if one is found, else Pillow's built-in font. Nothing is downloaded."""
    for path in FONT_CANDIDATES[bold]:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1 has only the small bitmap font
        return ImageFont.load_default()


def _rupee(amount: int) -> str:
    f = font(20)
    symbol = "₹" if isinstance(f, ImageFont.FreeTypeFont) and f.getmask("₹").getbbox() else "Rs."
    return f"{symbol}{fmt_inr(amount)}"


def _pretty_time(iso: str) -> str:
    dt = datetime.fromisoformat(iso)
    return f"{dt.day} {dt:%b %Y}, {dt:%I:%M %p}"


def _center(draw: ImageDraw.ImageDraw, y: int, text: str, f, fill) -> None:
    w = draw.textlength(text, font=f)
    draw.text(((W - w) / 2, y), text, font=f, fill=fill)


def _rows(draw: ImageDraw.ImageDraw, y: int, rows: list[tuple[str, str]]) -> int:
    for label, value in rows:
        draw.text((40, y), label, font=font(17), fill=(110, 110, 110))
        draw.text((40, y + 24), value, font=font(21, True), fill=(30, 30, 30))
        draw.line((40, y + 62, W - 40, y + 62), fill=(225, 225, 225), width=1)
        y += 78
    return y


def _tick(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(34, 160, 90))
    draw.line([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)],
              fill="white", width=max(4, r // 6), joint="curve")


def screenshot(expected: dict) -> Image.Image:
    """Draw the fake payment screen. Text is in English, as payment apps show it."""
    if Image is None:
        raise SystemExit("Drawing screenshots needs Pillow: pip install pillow")
    app = expected["app_name"]
    color = APP_COLORS.get(app, (60, 60, 60))
    img = Image.new("RGB", (W, H), (248, 248, 250))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 90), fill=color)
    d.text((24, 26), app, font=font(30, True), fill="white")
    d.text((W - 160, 36), "sample app", font=font(16), fill=(220, 220, 235))
    acct = f"{BANK_SHORT.get(expected['bank'], expected['bank'])} XX{expected['account_last4']}"

    if expected["extra_transfers"]:
        _center(d, 120, "Recent payments", font(28, True), (30, 30, 30))
        y = 180
        for t in [expected] + list(expected["extra_transfers"]):
            d.rounded_rectangle((24, y, W - 24, y + 300), radius=14, fill="white", outline=(220, 220, 220))
            d.text((44, y + 18), _rupee(t["amount_inr"]), font=font(34, True), fill=(30, 30, 30))
            d.text((W - 150, y + 30), "Paid", font=font(20, True), fill=(34, 160, 90))
            rows = [("To", t["payee_handle"]), ("Date & time", _pretty_time(t["txn_datetime"]))]
            if t.get("utr"):
                rows.append(("UPI transaction ID", t["utr"]))
            _rows(d, y + 74, rows)
            y += 330
        d.text((40, y), f"From: {acct}", font=font(18), fill=(90, 90, 90))
    else:
        _tick(d, W // 2, 190, 56)
        _center(d, 266, "Payment successful", font(28, True), (30, 30, 30))
        _center(d, 316, _rupee(expected["amount_inr"]), font(54, True), (20, 20, 20))
        rows = [("Paid to", expected["payee_handle"]), ("Date & time", _pretty_time(expected["txn_datetime"])),
                ("From", acct)]
        if expected.get("utr"):
            rows.append(("UPI transaction ID", expected["utr"]))
        rows.append(("Status", "Completed"))
        _rows(d, 420, rows)

    _center(d, H - 44, "Synthetic test image - made up for a student demo", font(15), (130, 130, 130))
    img = _watermark(img)
    if "cropped" in expected["flags"]:
        img = img.crop((0, 120, W, int(H * 0.62)))  # top bar and the lower rows are cut off
    if "blurry" in expected["flags"]:
        img = img.filter(ImageFilter.GaussianBlur(2.2))
    return img


def _watermark(img: Image.Image) -> Image.Image:
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    f = font(26, True)
    for i, y in enumerate((W // 2 - 40, W // 2 + 10)):
        text = WATERMARK if i == 0 else "SYNTHETIC TEST DATA"
        w = ld.textlength(text, font=f)
        ld.text(((W - w) / 2, y), text, font=f, fill=(210, 30, 30, 90))
    layer = layer.rotate(30, resample=Image.BICUBIC)
    base = img.convert("RGBA")
    for top in (H // 2 - W // 2 - 220, H // 2 - W // 2 + 260):
        base.alpha_composite(layer, (0, top))
    return base.convert("RGB")


# ---------------------------------------------------------------- driver

def generate_case(case_dir: Path, out_dir: Optional[Path] = None) -> list[Path]:
    """Write screenshot.png (unless the case is SMS-only) and sms.txt for one case folder."""
    exp = load_expected(case_dir / "expected.json")
    target = out_dir or case_dir
    target.mkdir(parents=True, exist_ok=True)
    written = []
    sms = target / "sms.txt"
    sms.write_text(sms_text(exp), encoding="utf-8")
    written.append(sms)
    if "sms_only" not in exp["flags"]:
        png = target / "screenshot.png"
        screenshot(exp).save(png, format="PNG")
        written.append(png)
    return written


def case_dirs(root: Path = HERE) -> list[Path]:
    return sorted(p.parent for p in Path(root).glob("[0-9][0-9]_*/expected.json"))  # numbered case folders only


def generate_all(root: Path = HERE, out: Optional[Path] = None, only: Optional[list[str]] = None) -> list[Path]:
    written = []
    for case in case_dirs(root):
        if only and case.name not in only:
            continue
        written += generate_case(case, Path(out) / case.name if out else None)
    return written


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Draw fake payment screenshots and SMS from expected.json.")
    ap.add_argument("cases", nargs="*", help="case folder names (default: all)")
    ap.add_argument("--root", type=Path, default=HERE, help="folder that holds the case folders")
    ap.add_argument("--out", type=Path, help="write here instead of next to each expected.json")
    args = ap.parse_args(argv)
    for path in generate_all(args.root, args.out, args.cases or None):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
