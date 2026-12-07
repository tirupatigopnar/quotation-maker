import streamlit as st
from io import BytesIO
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.units import mm

st.set_page_config(page_title="Quotation Maker", page_icon="🧾", layout="centered")
st.title("🧾 Quotation Maker")
st.caption("Create, calculate and download a professional quotation as PDF.")

with st.expander("Your business details", expanded=True):
    business = st.text_input("Business / Shop name", "Your Business Name")
    address = st.text_area("Business address", "")
    phone = st.text_input("Phone number", "")
    email = st.text_input("Email (optional)", "")
    gstin = st.text_input("GSTIN (optional)", "")

st.subheader("Customer details")
c1, c2 = st.columns(2)
with c1:
    customer = st.text_input("Customer name")
    customer_phone = st.text_input("Customer phone")
with c2:
    quotation_no = st.text_input("Quotation number", f"QT-{date.today():%Y%m%d}")
    quotation_date = st.date_input("Quotation date", date.today())

st.subheader("Items")
st.info("Enter each product or service on a separate row. You can add or remove rows in the table.")
import pandas as pd
default_items = pd.DataFrame([
    {"Description": "", "Quantity": 1, "Rate (₹)": 0.0},
])
items = st.data_editor(
    default_items,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Description": st.column_config.TextColumn("Description", required=True),
        "Quantity": st.column_config.NumberColumn("Quantity", min_value=0.0, step=1.0),
        "Rate (₹)": st.column_config.NumberColumn("Rate (₹)", min_value=0.0, step=1.0, format="₹%.2f"),
    },
    key="items_editor",
)

gst_rate = st.number_input("GST rate (%)", min_value=0.0, max_value=100.0, value=18.0, step=0.5)
notes = st.text_area("Terms / Notes (optional)", "This quotation is valid for 15 days.")

clean = items.copy()
clean["Quantity"] = pd.to_numeric(clean["Quantity"], errors="coerce").fillna(0)
clean["Rate (₹)"] = pd.to_numeric(clean["Rate (₹)"], errors="coerce").fillna(0)
clean["Amount"] = clean["Quantity"] * clean["Rate (₹)"]
clean = clean[(clean["Description"].astype(str).str.strip() != "") & (clean["Quantity"] > 0)]
subtotal = float(clean["Amount"].sum())
gst_amount = subtotal * gst_rate / 100
grand_total = subtotal + gst_amount

st.subheader("Quotation summary")
a, b, c = st.columns(3)
a.metric("Subtotal", f"₹{subtotal:,.2f}")
b.metric(f"GST ({gst_rate:g}%)", f"₹{gst_amount:,.2f}")
c.metric("Grand total", f"₹{grand_total:,.2f}")

def make_pdf():
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCustom", parent=styles["Title"], fontSize=20, textColor=colors.HexColor("#183153"), spaceAfter=8)
    small = styles["BodyText"]
    story = [Paragraph("QUOTATION", title_style)]
    story.append(Paragraph(f"<b>{business}</b>", styles["Heading2"]))
    if address.strip(): story.append(Paragraph(address.replace("\\n", "<br/>"), small))
    contact = " | ".join(x for x in [phone, email, f"GSTIN: {gstin}" if gstin else ""] if x)
    if contact: story.append(Paragraph(contact, small))
    story.append(Spacer(1, 10))
    details = [
        ["Quotation No.", quotation_no, "Date", str(quotation_date)],
        ["Customer", customer or "-", "Phone", customer_phone or "-"],
    ]
    dt = Table(details, colWidths=[25*mm, 55*mm, 20*mm, 55*mm])
    dt.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (0,-1), colors.HexColor("#EAF0F7")),
        ("BACKGROUND", (2,0), (2,-1), colors.HexColor("#EAF0F7")),
        ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#B8C4D1")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("PADDING", (0,0), (-1,-1), 7),
    ]))
    story += [dt, Spacer(1, 14)]
    data = [["#", "Description", "Qty", "Rate (₹)", "Amount (₹)"]]
    for i, row in enumerate(clean.itertuples(index=False), 1):
        data.append([str(i), str(row[0]), f"{row[1]:g}", f"{row[2]:,.2f}", f"{row[3]:,.2f}"])
    if len(data) == 1:
        data.append(["-", "No items entered", "-", "-", "0.00"])
    table = Table(data, colWidths=[10*mm, 75*mm, 18*mm, 32*mm, 32*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#183153")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#B8C4D1")),
        ("ALIGN", (0,0), (0,-1), "CENTER"),
        ("ALIGN", (2,1), (-1,-1), "RIGHT"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("PADDING", (0,0), (-1,-1), 7),
    ]))
    story += [table, Spacer(1, 12)]
    totals = [
        ["Subtotal", f"₹{subtotal:,.2f}"],
        [f"GST ({gst_rate:g}%)", f"₹{gst_amount:,.2f}"],
        ["GRAND TOTAL", f"₹{grand_total:,.2f}"],
    ]
    tt = Table(totals, colWidths=[45*mm, 35*mm], hAlign="RIGHT")
    tt.setStyle(TableStyle([
        ("ALIGN", (1,0), (1,-1), "RIGHT"),
        ("LINEABOVE", (0,2), (-1,2), 1, colors.HexColor("#183153")),
        ("FONTNAME", (0,2), (-1,2), "Helvetica-Bold"),
        ("PADDING", (0,0), (-1,-1), 6),
    ]))
    story += [tt, Spacer(1, 16)]
    if notes.strip():
        story += [Paragraph("<b>Terms / Notes</b>", styles["Heading3"]), Paragraph(notes.replace("\\n", "<br/>"), small), Spacer(1, 18)]
    story.append(Paragraph("Thank you for your business!", ParagraphStyle("Thanks", parent=small, alignment=TA_RIGHT, textColor=colors.HexColor("#183153"))))
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

if st.button("Generate PDF quotation", type="primary", use_container_width=True):
    if not customer.strip():
        st.warning("Please enter the customer name.")
    elif clean.empty:
        st.warning("Please add at least one item with a description and quantity.")
    else:
        pdf = make_pdf()
        st.success("Your quotation PDF is ready.")
        st.download_button("⬇️ Download Quotation PDF", data=pdf, file_name=f"{quotation_no or 'quotation'}.pdf", mime="application/pdf", use_container_width=True)

st.caption("Note: Check item details, GST rate and business information before sending the quotation.")
