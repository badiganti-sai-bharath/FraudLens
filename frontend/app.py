from datetime import datetime
from statistics import median
from zoneinfo import ZoneInfo

import streamlit as st

st.set_page_config(page_title="IntelliGuard | Payment Review", page_icon="🛡️", layout="wide")

HISTORY = (
    ("Groceries", "Vizianagaram", 2000),
    ("Fuel", "Vizianagaram", 3000),
    ("Shopping", "Vizianagaram", 5000),
    ("Bill payment", "Vizianagaram", 10000),
)
PAYMENT_TYPES = ("Groceries", "Fuel", "Shopping", "Bill payment", "Bank transfer", "Other")
LOCATIONS = ("Vizianagaram", "Visakhapatnam", "Hyderabad", "Other location")
EXAMPLES = {
    "₹500 groceries": (500, "Groceries"),
    "₹2,000 fuel": (2000, "Fuel"),
    "₹1,50,000 transfer": (150000, "Bank transfer"),
}
REVIEW = "Awaiting confirmation"

def inr(amount):
    digits = str(amount)
    groups = [digits[-3:]]
    digits = digits[:-3]
    while digits:
        groups.insert(0, digits[-2:])
        digits = digits[:-2]
    return "₹" + ",".join(groups)


def check_payment(amount, location, new_device):
    amounts = [entry[2] for entry in HISTORY]
    typical = median(amounts)
    reasons = []
    if amount >= 3 * typical:
        reasons.append(f"{inr(amount)} is {amount / typical:.1f}× the account’s typical payment of {inr(int(typical))}.")
    if location not in {entry[1] for entry in HISTORY}:
        reasons.append(f"{location} is outside this account’s usual payment location.")
    if new_device:
        reasons.append("This payment is from a new device.")
    return reasons


def load_example(amount, payment_type):
    st.session_state.update(
        amount=amount, payment_type=payment_type, location=LOCATIONS[0], new_device=False,
    )


def resolve_payment(status):
    payment = st.session_state.current_payment
    if payment and payment["Status"] == REVIEW:
        payment["Status"] = status


if "current_payment" not in st.session_state:
    st.session_state.current_payment = None
    st.session_state.demo_payments = []

st.title("IntelliGuard")
st.write("Review a payment before it goes through.")
st.caption("Banking prototype with fictional data. Payments and confirmations are simulated.")

form_col, history_col = st.columns([3, 2], gap="large")
current = st.session_state.current_payment
pending = current is not None and current["Status"] == REVIEW

with form_col:
    st.subheader("New payment")
    sample_columns = st.columns(3)
    for column, (label, (sample_amount, sample_type)) in zip(sample_columns, EXAMPLES.items()):
        column.button(label, on_click=load_example, args=(sample_amount, sample_type), disabled=pending)

    with st.form("payment"):
        amount = st.number_input(
            "Payment amount (₹)", min_value=1, max_value=10000000, value=500, step=100, key="amount",
        )
        payment_type = st.selectbox("Payment type", PAYMENT_TYPES, key="payment_type")
        location = st.selectbox("Payment location", LOCATIONS, key="location")
        new_device = st.checkbox("Using a new device", key="new_device")
        submitted = st.form_submit_button("Check payment", type="primary", disabled=pending)

    if submitted:
        reasons = check_payment(amount, location, new_device)
        current = {
            "Amount": inr(amount),
            "Type": payment_type,
            "Location": location,
            "Time (IST)": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b, %H:%M"),
            "Risk": "Suspicious" if reasons else "Normal",
            "Status": REVIEW if reasons else "Approved",
            "Reasons": reasons,
        }
        st.session_state.current_payment = current
        st.session_state.demo_payments.insert(0, current)
        st.rerun()

    if current:
        st.markdown(f"**{current['Amount']} · {current['Type']}**")
        if current["Status"] == REVIEW:
            st.warning("Suspicious payment paused. No money has been deducted in this simulation.")
            for reason in current["Reasons"]:
                st.write(f"- {reason}")
            approve_col, cancel_col = st.columns(2)
            approve_col.button(
                "Yes, this was me", key="approve", on_click=resolve_payment, args=("Confirmed",),
            )
            cancel_col.button(
                "No, block this payment", key="cancel", on_click=resolve_payment, args=("Blocked",),
            )
        elif current["Status"] == "Blocked":
            st.error("Payment blocked after you said it wasn’t yours. No simulated debit took place.")
        elif current["Status"] == "Confirmed":
            st.success("You confirmed this payment. The simulated payment went through.")
        else:
            st.success("Normal payment. The simulated payment went through.")

with history_col:
    st.subheader("Demo account history")
    st.caption("These earlier payments are the reference for the risk check.")
    st.dataframe(
        [{"Payment": kind, "Location": city, "Amount": inr(value)} for kind, city, value in HISTORY],
        hide_index=True,
    )
    st.caption("Examples and payment decisions in this session do not change the reference history.")

if st.session_state.demo_payments:
    st.subheader("This session’s payments")
    st.dataframe(
        [{key: value for key, value in row.items() if key != "Reasons"}
         for row in st.session_state.demo_payments],
        hide_index=True,
    )
