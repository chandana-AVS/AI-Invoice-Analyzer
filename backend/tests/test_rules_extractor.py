"""Unit tests for the offline rules-based invoice extractor.

These are self-contained: they feed the *text* of representative real invoices
(captured verbatim from the sample PDFs) into ``extract_fields`` and assert the
expected structured output. No PDF files, network, or EasyOCR needed — so they
run in CI. They also pin the trickier behaviours (Zomato's unlabelled tax block,
Swiggy's scrambled two-column layout) so future anchor edits can't silently
regress them.
"""
from datetime import date

import pytest

from app.services.rules_extractor import (
    _GSTIN_RE,
    _first_money,
    _parse_date,
    extract_fields,
)

# --------------------------------------------------------------------------- #
# Real invoice text fixtures (verbatim from the sample PDFs' text layer)
# --------------------------------------------------------------------------- #

ZOMATO_TEXT = (
    "Tax Invoice\nORIGINAL FOR RECIPIENT\nTax Invoice on behalf of -\n"
    "Legal Entity Name: Mysticai Solutions LLP\n"
    "Restaurant Name: The Burrito Bros\n"
    "Restaurant Address: Survey 31, Shop 18, Vrindavan Building, Lane 6, Koregaon Park, Pune\n"
    "Restaurant GSTIN: 27ACAFM1158K1Z6\nRestaurant FSSAI: 11525079000658\n"
    "Invoice No.: 26EWXDF900000219\nInvoice Date: 06/05/2026\nCustomer Name: Sagar\n"
    "Delivery Address: Oliva Skin And Hair Clinic, 411006\n"
    "State name and Place of Supply: Maharashtra (27)\nHSN Code: 996331\n"
    "Service Description: Restaurant Service\nParticulars\nGross value\nDiscount\n"
    "Net value\nCGST\n(Rate)\nCGST\n(INR)\nSGST\n(Rate)\nSGST\n(INR)\nTotal\n"
    "1 x Cilantro Lime Chicken\nRice Bowl (Large)\n319\n100.00\n219.00\n2.50%\n5.47\n"
    "2.50%\n5.47\n229.95\nItem(s) Total\n319.00\n100.00\n219.00\n5.47\n5.47\n229.95\n"
    "Restaurant Packaging\nCharge\n10.00\n0.00\n10.00\n2.50%\n0.25\n2.50%\n0.25\n10.50\n"
    "Total Value\n229.00\n5.72\n5.72\n240.45\n"
    "Amount (in words): Two Hundred Forty Rupees And Forty Five Paisa Only\n"
    "Amount of INR 240.45 settled digitally against Order ID 8081366064 dated 2026-05-06.\n"
    "Supply attracts reverse charge : No\n"
    "For ETERNAL LIMITED (FORMERLY KNOWN AS ZOMATO LIMITED)\nEternal PAN: AADCD4946L\n"
)

SWIGGY_TEXT = (
    " \nInvoice To: \nTAX INVOICE \nSagar \n"
    "Invoice issued by Swiggy Limited (formerly \n"
    "known as Swiggy Private Limited and Bundl \nTechnologies Private Limited) on behalf of: \n"
    "Unregistered \nRestaurant Name: \n202, Kzar Corporate Hotel, \nRestaurant GSTIN: \n"
    "Kolkata, West Bengal, India \n238339410596791 \nRestaurant FSSAI License: \nAddress: \n"
    "State: \nINV \nPlace of Supply: \n0341240052100043 \nService Description: \n21-05-2026 \n"
    "Category: \n996331 \nReverse Charges Applicable: \nGSTIN: \nLa Pino'z Pizza \n"
    "Customer Address: \n19AAHFE9365K1ZR \nOrder ID: \n12821019002631 \n"
    "10, WOOD STREET , \nCAMAC STREET AREA , \nKOLKATA - 700071 \nWest Bengal \nDocument: \n"
    "West Bengal \nInvoice No: \nRestaurant Service \nDate of Invoice: \nB2C \nHSN Code: \nNo \n"
    "Sr No \nDescription \nUnit Of Measure \nQuantity \nUnit Price \nAmount(Rs.) \nDiscount \n"
    "Net Assessable Value(Rs.) \n1. \nChoco Lava \nOTH \n1 \n115.00 \n115.00 \n20.36 \n94.64\n"
    "2. \nChicken Seekh Kebab & Chicken Bbq Taco's 2 Pcs \nOTH \n1 \n209.00 \n209.00 \n50.70 \n158.30\n"
    "3. \nOrder Packing Charges \nOTH \n1 \n35.00 \n35.00 \n0.00 \n35.00\n"
    "Subtotal \n287.94\nTaxes \nRate \nIGST \n0% \n0.00\nCGST \n2.5% \n7.19\n"
    "SGST/UTGST \n2.5% \n7.19\nTotal taxes \n14.38\nInvoice Total \n302.32\n"
    "Invoice total in words \nThree Hundred Two Rupees Thirty Two Paise Only\n"
    "Name: Swiggy Limited (formerly known as Swiggy Private Limited and Bundl Technologies Private Limited) \n"
    "GSTIN: 19AAFCB7707D1ZR Swiggy FSSAI: 10016043001588 \n"
)

OLA_TEXT = (
    "MANOJ KUMAR PATEL\n2.9 km    9 min\nAuto Saas - RE\nRide Details\n09:34 AM\n"
    "GVJG+747, Sangamvadi,\nPune, Maharashtra 411001,\nIndia\n09:43 AM\n"
    "Hotel Suyash Deluxe, 433/13,\nSomwar Peth, Pune,\nMaharashtra, 411011, India\n"
    "Ride Fare\n₹62.33\nSpecial Discount\n-₹5.99\nConvenience Fees\n₹3\n"
    "Total Bill (rounded)\n₹59\nBill Details\nPaid by Cash\n₹59\n05 May, 2026 \n₹59 \n"
    "   CRN10788854509    \nThanks for travelling with us, Sagar Varada\n"
    "Grievance officer, ANI Technologies Private Limited, Ola Campus\n"
    "Original Tax Invoice\nANI Technologies Pvt. Ltd.\nState GSTIN: 27AAJCA1389G1ZJ\n"
    "SAC Code: 999799\nInvoice ID CISNJDHXJ17603\nInvoice Date 05/05/2026\n"
)

ZEPTO_TEXT = (
    " \nTAX INVOICE/BILL OF SUPPLY \nInvoice No.: 260527D004856333 \n"
    "Order No.: PLGGJPLRL40779A \nPlace Of Supply : MAHARASTRA (27) \nDate : 09-05-2026 \n"
    "Bill To \nShip To \nVARADA SAGAR \nItem Total \n399.00 \n"
    "Zepto Limited (Formerly known as Zepto Private Limited and Kiranakart \n"
    "Seller Name: Drogheria Sellers Private Limited \nGSTIN: 27AAJCD2242F1ZW \n"
    "Invoice Value \n399.00 \n"
)


# --------------------------------------------------------------------------- #
# Template-level extraction (the headline behaviours)
# --------------------------------------------------------------------------- #

def test_zomato_tax_invoice():
    inv = extract_fields(ZOMATO_TEXT, "06aft.pdf")
    assert inv.invoice_number == "26EWXDF900000219"
    assert inv.vendor_name == "The Burrito Bros"
    assert inv.gstin == "27ACAFM1158K1Z6"
    assert inv.invoice_date == date(2026, 5, 6)
    # Subtotal/CGST+SGST/total come from the unlabelled "Total Value" block,
    # and the net subtotal (229.00) is preferred over the gross "Item(s) Total".
    assert inv.subtotal == 229.00
    assert inv.gst_amount == 11.44
    assert inv.total_amount == 240.45


def test_swiggy_two_column_invoice():
    inv = extract_fields(SWIGGY_TEXT, "21st night.pdf")
    # Order ID is used as the number (the scrambled "Invoice No:" leaks a word).
    assert inv.invoice_number == "12821019002631"
    # Address leaks into the name slot -> rejected -> known-vendor "Swiggy".
    assert inv.vendor_name == "Swiggy"
    assert inv.gstin == "19AAHFE9365K1ZR"
    assert inv.invoice_date == date(2026, 5, 21)
    assert inv.subtotal == 287.94
    assert inv.gst_amount == 14.38
    # "Invoice Total" must win over "Subtotal"/"Total taxes" (the latent bug).
    assert inv.total_amount == 302.32


def test_ola_cab_receipt():
    inv = extract_fields(OLA_TEXT, "0505stationtohotel.pdf")
    assert inv.invoice_number == "CRN10788854509"
    assert inv.vendor_name == "Ola"
    assert inv.gstin == "27AAJCA1389G1ZJ"
    assert inv.invoice_date == date(2026, 5, 5)
    assert inv.total_amount == 59.0
    # No tax line on Ola's selected-price receipt, and subtotal > total (discount)
    # so GST is NOT inferred.
    assert inv.gst_amount is None


def test_rapido_ride_id_and_selected_price():
    text = (
        "Booking History \nCustomer Name \nRide ID \nDriver name \n"
        "Sagar \nRD17790805953064856 \nRashid Nehal \n"
        "May 18th 2026, 10:37 AM \n"
        "This document is issued on request by the passenger. Rapido does not "
        "collect any fee/commission from passengers \nSelected Price \n₹ 203 \n"
    )
    inv = extract_fields(text, "CAB_RECEIPT_RD17790805953064856.pdf")
    assert inv.invoice_number == "RD17790805953064856"
    assert inv.vendor_name == "Rapido"  # recognised from the document text
    assert inv.invoice_date == date(2026, 5, 18)  # "May 18th 2026" ordinal
    assert inv.total_amount == 203.0


def test_uber_receipt_total_and_date():
    text = (
        "5 May 2026\n12:35\nThanks for riding, Sagar\nTotal\n₹67.69\n"
        "Suggested fare\n₹68.25\nBooking fee \n₹3.00\n"
        "No GST is being recovered by Uber from the riders on this trip.\n"
    )
    inv = extract_fields(text, "0505hoteltoshivaji.pdf")
    assert inv.vendor_name == "Uber"
    assert inv.invoice_date == date(2026, 5, 5)
    assert inv.total_amount == 67.69
    assert inv.gstin is None


def test_zepto_grocery_invoice():
    inv = extract_fields(ZEPTO_TEXT, "zepto_invoice_abc.pdf")
    assert inv.invoice_number == "260527D004856333"
    assert inv.vendor_name == "Zepto"
    assert inv.gstin == "27AAJCD2242F1ZW"
    assert inv.invoice_date == date(2026, 5, 9)
    assert inv.total_amount == 399.0


def test_empty_text_returns_blank_invoice():
    inv = extract_fields("", "x.pdf")
    assert inv.model_dump() == {
        "invoice_number": None, "vendor_name": None, "gstin": None,
        "invoice_date": None, "subtotal": None, "gst_amount": None,
        "total_amount": None,
    }


# --------------------------------------------------------------------------- #
# Focused helper behaviours
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Invoice Date: 06/05/2026", date(2026, 5, 6)),   # day-first numeric
        ("17-05-26", date(2026, 5, 17)),                   # 2-digit year
        ("2026-05-09", date(2026, 5, 9)),                  # ISO
        ("05 May, 2026", date(2026, 5, 5)),                # worded day-first
        ("May 18th 2026, 10:37 AM", date(2026, 5, 18)),    # ordinal month-first
        ("no date here", None),
        ("31/02/2026", None),                              # impossible -> None
    ],
)
def test_parse_date_variants(raw, expected):
    assert _parse_date(raw) == expected


@pytest.mark.parametrize(
    "valid",
    ["27ACAFM1158K1Z6", "19AAHFE9365K1ZR", "27AAJCA1389G1ZJ"],
)
def test_gstin_regex_matches_valid(valid):
    assert _GSTIN_RE.search(f"GSTIN: {valid} ").group(0) == valid


@pytest.mark.parametrize(
    "invalid",
    ["238339410596791", "ABCDே", "27AAJC"],  # 15 digits / junk / too short
)
def test_gstin_regex_rejects_invalid(invalid):
    assert _GSTIN_RE.search(invalid) is None


def test_money_requires_currency_or_decimal_cue():
    assert _first_money("₹59") == 59.0          # currency symbol
    assert _first_money("Total 240.45") == 240.45    # decimal
    assert _first_money("1,234.50") == 1234.50       # thousands + decimal
    # A bare quantity must NOT be read as money (the "tot=1.0" class of bug).
    assert _first_money("1 x Cilantro Lime Chicken") is None
    assert _first_money("Qty 5") is None
