from reportlab.lib.pagesizes import letter
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                 TableStyle, HRFlowable, PageBreak)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT, TA_JUSTIFY
import os

OUT = "data/statements/"
os.makedirs(OUT, exist_ok=True)

# ── Palette ──────────────────────────────────────────────────────────────────
DARK_RED   = colors.HexColor("#8B0000")
MID_RED    = colors.HexColor("#B22222")
LIGHT_RED  = colors.HexColor("#FDECEA")
GRAY_DARK  = colors.HexColor("#333333")
GRAY_MID   = colors.HexColor("#666666")
GRAY_LIGHT = colors.HexColor("#F5F5F5")
WHITE      = colors.white

# ── Styles ────────────────────────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()
    def s(name, **kw):
        return ParagraphStyle(name, parent=base["Normal"], **kw)
    return {
        "bank_name": s("BN", fontSize=22, textColor=DARK_RED, fontName="Helvetica-Bold",
                        spaceAfter=2),
        "bank_sub":  s("BS", fontSize=9,  textColor=GRAY_MID,  fontName="Helvetica"),
        "section":   s("SEC", fontSize=10, textColor=DARK_RED,  fontName="Helvetica-Bold",
                        spaceBefore=10, spaceAfter=4),
        "label":     s("LBL", fontSize=8,  textColor=GRAY_MID,  fontName="Helvetica"),
        "value":     s("VAL", fontSize=9,  textColor=GRAY_DARK, fontName="Helvetica-Bold"),
        "body":      s("BOD", fontSize=7.5,textColor=GRAY_DARK, fontName="Helvetica",
                        leading=11, spaceAfter=6, alignment=TA_JUSTIFY),
        "footer":    s("FTR", fontSize=7,  textColor=GRAY_MID,  fontName="Helvetica",
                        alignment=TA_CENTER),
        "total_label": s("TL", fontSize=9, textColor=DARK_RED, fontName="Helvetica-Bold",
                          alignment=TA_RIGHT),
        "total_val":   s("TV", fontSize=9, textColor=DARK_RED, fontName="Helvetica-Bold"),
    }

# ── Policy filler blocks ──────────────────────────────────────────────────────
POLICY_BLOCKS = [
    ("Important Notice: Account Terms & Conditions",
     "Your account is governed by the Raccoon City Bank Personal Account Agreement, the Schedule of Fees, "
     "and applicable federal and state regulations. By maintaining your account, you agree to be bound by "
     "these terms, which may be amended from time to time upon proper notice. Copies of all governing "
     "documents are available at any branch or at www.racconcitybank.com/legal."),

    ("Electronic Funds Transfer Disclosure",
     "This statement may include electronic fund transfers (EFTs) such as ATM transactions, point-of-sale "
     "debits, preauthorized credits, and online bill payments. Your rights and responsibilities regarding "
     "EFTs are described in the Electronic Fund Transfer Act disclosure provided at account opening. "
     "Raccoon City Bank's liability for unauthorized EFTs is limited as described therein."),

    ("Error Resolution & Customer Rights",
     "If you believe there is an error on this statement, or if you need more information about a "
     "transaction listed, please contact us within 60 days of the statement date. You may call us at "
     "1-800-RCB-BANK (1-800-722-2265), write to P.O. Box 1998, Raccoon City, MO 63901, or visit any "
     "branch. We will investigate your complaint and correct any error promptly. Failure to notify us "
     "within 60 days may limit your rights under applicable law."),

    ("Overdraft Protection Policy",
     "Raccoon City Bank offers optional Overdraft Protection linked to a savings account or line of credit. "
     "Standard overdraft fees of $35.00 per item apply if your account is overdrawn and Overdraft "
     "Protection is not enrolled. We will not authorize and pay overdrafts for ATM and everyday debit card "
     "transactions unless you have opted in to our standard overdraft practices. Please review your "
     "enrollment status by logging into Online Banking or contacting Customer Service."),

    ("Interest & APY Disclosure",
     "Interest on interest-bearing accounts is calculated using the daily balance method, which applies a "
     "daily periodic rate to the principal balance each day. Annual Percentage Yields (APYs) disclosed "
     "at account opening are variable and subject to change. Interest is credited on the last business day "
     "of each statement cycle. Please refer to the current Rate Sheet for applicable rates."),

    ("Privacy Notice Summary",
     "Raccoon City Bank is committed to protecting your personal information. We collect information you "
     "provide, information about your transactions, and information from third parties. We share this "
     "information only as permitted by law and as described in our full Privacy Notice. You have the right "
     "to opt out of certain sharing. For a full copy of our Privacy Notice, visit any branch or "
     "www.racconcitybank.com/privacy."),

    ("Deposit Insurance Coverage",
     "Your deposits at Raccoon City Bank are insured by the Federal Deposit Insurance Corporation (FDIC) "
     "up to at least $250,000 per depositor, per insured bank, for each account ownership category. "
     "Certain retirement accounts may be insured separately. For more information about FDIC coverage, "
     "visit www.fdic.gov or call 1-877-ASK-FDIC."),

    ("Dispute Resolution & Arbitration",
     "Any disputes between you and Raccoon City Bank arising out of or relating to your account shall be "
     "resolved by binding arbitration under the American Arbitration Association's Consumer Arbitration "
     "Rules, except for claims that may be brought in small claims court. You have the right to opt out "
     "of this arbitration agreement within 60 days of account opening by sending written notice to the "
     "address above. Class action waivers apply; please review your Account Agreement for details."),
]

POLICY_TEXT = [
    ("Important Notice: Account Terms & Conditions",
     "Your account is governed by the Raccoon City Bank Personal Account Agreement and the Schedule of Fees. "
     "By maintaining your account you agree to be bound by these terms. Visit www.racconcitybank.com/legal."),
    ("Error Resolution",
     "Contact us within 60 days of the statement date for any errors: 1-800-RCB-BANK or P.O. Box 1998, "
     "Raccoon City, MO 63901. Failure to notify us within this period may limit your rights under applicable law."),
    ("Electronic Fund Transfer Disclosure",
     "EFTs on this statement are subject to the Electronic Fund Transfer Act. Your rights regarding "
     "unauthorized transfers are described in your EFT disclosure provided at account opening."),
    ("Overdraft Policy",
     "Standard overdraft fee: $35.00/item. ATM and everyday debit card transactions will not be covered "
     "unless you have opted in. Enroll in Overdraft Protection at any branch or via Online Banking."),
    ("Privacy Notice",
     "Raccoon City Bank protects your personal information and shares it only as permitted by law. "
     "For the full Privacy Notice visit www.racconcitybank.com/privacy or contact Customer Service."),
    ("FDIC Insurance",
     "Deposits are insured by the FDIC up to $250,000 per depositor, per ownership category. "
     "Visit www.fdic.gov for details."),
]

# ── Transaction data ──────────────────────────────────────────────────────────
MONTHS = ["October 2024","November 2024","December 2024","January 2025","February 2025"]

CHRIS_TXN = {
    "October 2024": [
        ("10/01","Opening Balance","","",3420.55),
        ("10/03","Direct Deposit - Umbrella Corp Payroll","","",2850.00),
        ("10/05","Raccoon City Electric Co.","Utility","","-185.40"),
        ("10/07","Whole Foods Market #0342","Grocery","","-213.67"),
        ("10/10","Netflix Streaming Service","Subscription","","-15.99"),
        ("10/12","ATM Withdrawal - Main St Branch","Cash","","-200.00"),
        ("10/15","Raccoon City Gym & Fitness","Fitness","","-49.00"),
        ("10/18","Amazon.com Purchase","Online Shopping","","-134.22"),
        ("10/22","Gas Station - Circle K","Fuel","","-62.50"),
        ("10/28","Restaurant - Raccoon Grill","Dining","","-87.35"),
        ("10/31","Closing Balance","","",5322.42),
    ],
    "November 2024": [
        ("11/01","Opening Balance","","",5322.42),
        ("11/03","Direct Deposit - Umbrella Corp Payroll","","",2850.00),
        ("11/06","Raccoon City Water & Sewer","Utility","","-92.10"),
        ("11/08","Walmart Supercenter","Grocery","","-178.44"),
        ("11/10","Spotify Premium","Subscription","","-9.99"),
        ("11/13","Online Bill Pay - Raccoon City Mortgage","Mortgage","","-1250.00"),
        ("11/15","Walgreens Pharmacy","Health","","-43.87"),
        ("11/19","Target Store #1204","Shopping","","-96.21"),
        ("11/22","Zelle Transfer - Leon Kennedy","Transfer","","-300.00"),
        ("11/25","ATM Withdrawal - Airport Branch","Cash","","-100.00"),
        ("11/29","Thanksgiving Grocery - Kroger","Grocery","","-221.58"),
        ("11/30","Closing Balance","","",5880.23),
    ],
    "December 2024": [
        ("12/01","Opening Balance","","",5880.23),
        ("12/03","Direct Deposit - Umbrella Corp Payroll","","",2850.00),
        ("12/05","Holiday Gift Shopping - Amazon","Online Shopping","","-412.88"),
        ("12/08","Best Buy #1089","Electronics","","-329.99"),
        ("12/10","Raccoon City Electric Co.","Utility","","-210.55"),
        ("12/12","Online Bill Pay - Raccoon City Mortgage","Mortgage","","-1250.00"),
        ("12/15","Costco Wholesale #723","Grocery","","-287.34"),
        ("12/20","Delta Airlines - Holiday Travel","Travel","","-548.00"),
        ("12/24","Christmas Dinner - Raccoon Steakhouse","Dining","","-198.45"),
        ("12/28","ATM Withdrawal - Downtown Branch","Cash","","-300.00"),
        ("12/31","Closing Balance","","",5193.02),
    ],
    "January 2025": [
        ("01/01","Opening Balance","","",5193.02),
        ("01/03","Direct Deposit - Umbrella Corp Payroll","","",2850.00),
        ("01/05","New Year Gym Membership - Planet Fitness","Fitness","","-199.00"),
        ("01/07","Raccoon City Water & Sewer","Utility","","-88.20"),
        ("01/10","Online Bill Pay - Raccoon City Mortgage","Mortgage","","-1250.00"),
        ("01/13","Whole Foods Market #0342","Grocery","","-195.67"),
        ("01/16","Apple One Subscription","Subscription","","-29.99"),
        ("01/20","Raccoon City Gas & Electric","Utility","","-230.10"),
        ("01/23","ATM Withdrawal - Main St Branch","Cash","","-200.00"),
        ("01/27","IKEA Store #008","Home","","-456.78"),
        ("01/31","Closing Balance","","",5473.28),
    ],
    "February 2025": [
        ("02/01","Opening Balance","","",5473.28),
        ("02/03","Direct Deposit - Umbrella Corp Payroll","","",2850.00),
        ("02/06","Raccoon City Electric Co.","Utility","","-198.30"),
        ("02/10","Online Bill Pay - Raccoon City Mortgage","Mortgage","","-1250.00"),
        ("02/12","Valentine's Dinner - Le Chateau Rouge","Dining","","-245.60"),
        ("02/14","FTD Flowers Online","Shopping","","-89.99"),
        ("02/17","Walmart Supercenter","Grocery","","-163.45"),
        ("02/20","Zelle Transfer - Jill Valentine","Transfer","","-500.00"),
        ("02/24","Netflix Streaming Service","Subscription","","-15.99"),
        ("02/28","Closing Balance","","",5859.95),
    ],
}

CLAIRE_TXN = {
    "October 2024": [
        ("10/01","Opening Balance","","",2180.10),
        ("10/02","Direct Deposit - TerraSave NGO","","",3100.00),
        ("10/04","Raccoon City Apartment Rent","Rent","","-1450.00"),
        ("10/06","Whole Foods Market #0341","Grocery","","-142.88"),
        ("10/09","Shell Gas Station","Fuel","","-55.20"),
        ("10/12","Amazon Prime Purchase","Online Shopping","","-78.34"),
        ("10/15","Planet Fitness Membership","Fitness","","-24.99"),
        ("10/19","Coffee Bean & Tea Leaf","Dining","","-38.45"),
        ("10/23","Target Store #1204","Shopping","","-115.67"),
        ("10/31","Closing Balance","","",3574.57),
    ],
    "November 2024": [
        ("11/01","Opening Balance","","",3574.57),
        ("11/02","Direct Deposit - TerraSave NGO","","",3100.00),
        ("11/04","Raccoon City Apartment Rent","Rent","","-1450.00"),
        ("11/07","Kroger Grocery Store","Grocery","","-188.23"),
        ("11/09","Raccoon City Utility - Gas","Utility","","-72.15"),
        ("11/13","Online Transfer to Savings","Transfer","","-400.00"),
        ("11/16","Hulu + Live TV","Subscription","","-76.99"),
        ("11/20","Nordstrom Rack","Shopping","","-234.50"),
        ("11/25","Zelle Transfer - Leon Kennedy","Transfer","","-150.00"),
        ("11/29","Holiday Grocery Run - Trader Joe's","Grocery","","-202.17"),
        ("11/30","Closing Balance","","",4001.53),
    ],
    "December 2024": [
        ("12/01","Opening Balance","","",4001.53),
        ("12/02","Direct Deposit - TerraSave NGO","","",3100.00),
        ("12/04","Raccoon City Apartment Rent","Rent","","-1450.00"),
        ("12/07","Amazon Holiday Shopping","Online Shopping","","-387.65"),
        ("12/10","Raccoon City Utility - Gas","Utility","","-98.40"),
        ("12/14","Sephora Beauty","Shopping","","-143.22"),
        ("12/18","Southwest Airlines - Holiday Travel","Travel","","-412.00"),
        ("12/22","Holiday Dinner - Spencer Estate Inn","Dining","","-178.90"),
        ("12/26","ATM Withdrawal - Main St Branch","Cash","","-200.00"),
        ("12/31","Closing Balance","","",4231.36),
    ],
    "January 2025": [
        ("01/01","Opening Balance","","",4231.36),
        ("01/02","Direct Deposit - TerraSave NGO","","",3100.00),
        ("01/04","Raccoon City Apartment Rent","Rent","","-1450.00"),
        ("01/08","Whole Foods Market #0341","Grocery","","-167.34"),
        ("01/11","Raccoon City Electric Co.","Utility","","-115.80"),
        ("01/14","Online Transfer to Savings","Transfer","","-500.00"),
        ("01/17","Spotify Premium","Subscription","","-9.99"),
        ("01/21","Bike Shop - S.T.A.R.S. Cycles","Recreation","","-289.00"),
        ("01/25","ATM Withdrawal - College Blvd Branch","Cash","","-100.00"),
        ("01/31","Closing Balance","","",4818.23),
    ],
    "February 2025": [
        ("02/01","Opening Balance","","",4818.23),
        ("02/02","Direct Deposit - TerraSave NGO","","",3100.00),
        ("02/04","Raccoon City Apartment Rent","Rent","","-1450.00"),
        ("02/07","Kroger Grocery Store","Grocery","","-154.60"),
        ("02/10","Raccoon City Utility - Gas","Utility","","-81.55"),
        ("02/13","Valentine Gift - Kay Jewelers Online","Shopping","","-215.00"),
        ("02/17","Amazon Purchase","Online Shopping","","-67.88"),
        ("02/20","Online Transfer to Savings","Transfer","","-400.00"),
        ("02/24","Coffee & Books - Raccoon City Reads","Dining","","-29.15"),
        ("02/28","Closing Balance","","",5520.05),
    ],
}

ACCOUNT_INFO = {
    "CHRIS REDFIELD": {
        "account_no": "****-****-7823",
        "routing_no": "082901250",
        "account_type": "Premium Checking",
        "address": "143 Arklay Drive, Apt 2B\nRaccoon City, MO 63901",
        "transactions": CHRIS_TXN,
    },
    "CLAIRE REDFIELD": {
        "account_no": "****-****-4491",
        "routing_no": "082901250",
        "account_type": "Standard Checking",
        "address": "27 Birkin Boulevard\nRaccoon City, MO 63901",
        "transactions": CLAIRE_TXN,
    },
}

MONTH_DATES = {
    "October 2024":  ("October 1, 2024",  "October 31, 2024"),
    "November 2024": ("November 1, 2024", "November 30, 2024"),
    "December 2024": ("December 1, 2024", "December 31, 2024"),
    "January 2025":  ("January 1, 2025",  "January 31, 2025"),
    "February 2025": ("February 1, 2025", "February 28, 2025"),
}

# ── Build one statement ───────────────────────────────────────────────────────
def build_statement(holder, month, info, txns, styles, policy_idx):
    slug = f"{holder.replace(' ','_')}_{month.replace(' ','_')}"
    path = f"{OUT}{slug}.pdf"
    doc = SimpleDocTemplate(path, pagesize=letter,
                            leftMargin=0.65*inch, rightMargin=0.65*inch,
                            topMargin=0.6*inch, bottomMargin=0.6*inch)
    story = []
    start_date, end_date = MONTH_DATES[month]

    # ── Header ─────────────────────────────────────────────────────────────
    header_data = [[
        Paragraph("RACCOON CITY BANK", styles["bank_name"]),
        Paragraph(f"<b>ACCOUNT STATEMENT</b>", ParagraphStyle("ACS",
            parent=styles["bank_name"], fontSize=13, alignment=TA_RIGHT, textColor=GRAY_DARK)),
    ]]
    ht = Table(header_data, colWidths=[3.8*inch, 3.6*inch])
    ht.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story.append(ht)
    story.append(Paragraph("Member FDIC  •  Equal Housing Lender  •  www.raccooncitybank.com",
                            styles["bank_sub"]))
    story.append(HRFlowable(width="100%", thickness=2, color=DARK_RED, spaceAfter=8))

    # ── Account summary box ────────────────────────────────────────────────
    def cell(label, value):
        return [Paragraph(label, styles["label"]), Paragraph(value, styles["value"])]

    opening_bal = txns[0][-1]
    closing_bal = txns[-1][-1]
    # compute total credits / debits
    credits = sum(float(str(r[-1]).replace(",","")) for r in txns[1:-1] if float(str(r[-1]).replace(",","")) > 0)
    debits  = sum(abs(float(str(r[-1]).replace(",",""))) for r in txns[1:-1] if float(str(r[-1]).replace(",","")) < 0)

    summary_data = [
        [Paragraph(f"Account Holder: <b>{holder}</b>", styles["value"]),
         Paragraph(f"Statement Period: <b>{start_date} – {end_date}</b>", styles["value"])],
        [Paragraph(f"Account Number: <b>{info['account_no']}</b>", styles["value"]),
         Paragraph(f"Account Type: <b>{info['account_type']}</b>", styles["value"])],
        [Paragraph(f"Routing Number: <b>{info['routing_no']}</b>", styles["value"]),
         Paragraph(f"Address: {info['address'].replace(chr(10),' | ')}", styles["value"])],
    ]
    st = Table(summary_data, colWidths=[3.8*inch, 3.6*inch])
    st.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,-1),LIGHT_RED),
        ("BOX",(0,0),(-1,-1),0.5,DARK_RED),
        ("INNERGRID",(0,0),(-1,-1),0.25,colors.HexColor("#E0C0C0")),
        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LEFTPADDING",(0,0),(-1,-1),8),("RIGHTPADDING",(0,0),(-1,-1),8),
    ]))
    story.append(st)
    story.append(Spacer(1, 8))

    # ── Balance snapshot ───────────────────────────────────────────────────
    bal_data = [
        [Paragraph("Opening Balance", styles["label"]),
         Paragraph("Total Credits",   styles["label"]),
         Paragraph("Total Debits",    styles["label"]),
         Paragraph("Closing Balance", styles["label"])],
        [Paragraph(f"${opening_bal:,.2f}", styles["total_val"]),
         Paragraph(f"${credits:,.2f}",     styles["total_val"]),
         Paragraph(f"${debits:,.2f}",      styles["total_val"]),
         Paragraph(f"${closing_bal:,.2f}", styles["total_val"])],
    ]
    bt = Table(bal_data, colWidths=[1.85*inch]*4)
    bt.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),DARK_RED),
        ("TEXTCOLOR",(0,0),(-1,0),WHITE),
        ("BACKGROUND",(0,1),(-1,1),GRAY_LIGHT),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("BOX",(0,0),(-1,-1),0.5,DARK_RED),
        ("INNERGRID",(0,0),(-1,-1),0.25,colors.HexColor("#CCCCCC")),
        ("FONTNAME",(0,1),(-1,1),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),9),
    ]))
    story.append(bt)
    story.append(Spacer(1, 10))

    # ── Transaction table ──────────────────────────────────────────────────
    story.append(Paragraph("Transaction Detail", styles["section"]))

    col_headers = ["Date", "Description", "Category", "Reference", "Amount ($)"]
    rows = [col_headers]
    for r in txns[1:-1]:          # skip opening / closing rows
        date, desc, cat, ref, amt = r
        amt_str = str(amt).replace(",","")
        try:
            val = float(amt_str)
            fmt = f"({abs(val):,.2f})" if val < 0 else f"{val:,.2f}"
        except:
            fmt = str(amt)
        rows.append([date, desc, cat, ref or "—", fmt])

    # closing balance row
    rows.append(["", "Closing Balance", "", "", f"{closing_bal:,.2f}"])

    col_w = [0.65*inch, 3.0*inch, 1.1*inch, 0.75*inch, 0.9*inch]
    tt = Table(rows, colWidths=col_w, repeatRows=1)
    ts = TableStyle([
        # header
        ("BACKGROUND",(0,0),(-1,0),DARK_RED),
        ("TEXTCOLOR",(0,0),(-1,0),WHITE),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,0),8),
        ("ALIGN",(0,0),(-1,0),"CENTER"),
        ("TOPPADDING",(0,0),(-1,0),5),("BOTTOMPADDING",(0,0),(-1,0),5),
        # data rows
        ("FONTSIZE",(0,1),(-1,-1),8),
        ("FONTNAME",(0,1),(-1,-1),"Helvetica"),
        ("TOPPADDING",(0,1),(-1,-1),3),("BOTTOMPADDING",(0,1),(-1,-1),3),
        ("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),
        ("ALIGN",(-1,1),(-1,-1),"RIGHT"),
        ("BOX",(0,0),(-1,-1),0.5,DARK_RED),
        ("LINEBELOW",(0,0),(-1,-1),0.25,colors.HexColor("#DDDDDD")),
        # closing balance row
        ("BACKGROUND",(0,-1),(-1,-1),LIGHT_RED),
        ("FONTNAME",(0,-1),(-1,-1),"Helvetica-Bold"),
        ("TEXTCOLOR",(0,-1),(-1,-1),DARK_RED),
        ("LINEABOVE",(0,-1),(-1,-1),1,DARK_RED),
    ])
    # zebra
    for i in range(1, len(rows)-1):
        if i % 2 == 0:
            ts.add("BACKGROUND",(0,i),(-1,i),GRAY_LIGHT)
    # color debits red-ish, credits green-ish
    for i, r in enumerate(rows[1:-1], start=1):
        amt_cell = r[-1]
        if amt_cell.startswith("("):
            ts.add("TEXTCOLOR",(-1,i),(-1,i),MID_RED)
        else:
            ts.add("TEXTCOLOR",(-1,i),(-1,i),colors.HexColor("#1A6B2A"))
    tt.setStyle(ts)
    story.append(tt)
    story.append(Spacer(1, 14))

    # ── Policy / filler text ───────────────────────────────────────────────
    # rotate through policies so each statement has slightly different ones
    policies = POLICY_TEXT + POLICY_BLOCKS  # mix short + long
    for pi in range(3):
        idx = (policy_idx + pi) % len(policies)
        title, body = policies[idx]
        story.append(Paragraph(title, styles["section"]))
        story.append(Paragraph(body,  styles["body"]))

    story.append(HRFlowable(width="100%", thickness=1, color=GRAY_MID, spaceBefore=8, spaceAfter=4))
    story.append(Paragraph(
        "Raccoon City Bank, N.A.  •  P.O. Box 1998, Raccoon City, MO 63901  •  "
        "1-800-RCB-BANK  •  www.raccooncitybank.com  |  "
        "This statement is for informational purposes only. Please retain for your records.",
        styles["footer"]))

    doc.build(story)
    return path

# ── Main ──────────────────────────────────────────────────────────────────────
S = make_styles()
generated = []
policy_counter = 0

for holder, info in ACCOUNT_INFO.items():
    for month in MONTHS:
        txns = info["transactions"][month]
        path = build_statement(holder, month, info, txns, S, policy_counter)
        policy_counter += 2
        generated.append(path)
        print(f"Generated: {path}")

print(f"\nTotal: {len(generated)} PDFs")
