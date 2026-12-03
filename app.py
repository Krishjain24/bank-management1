import hashlib
import html
import json
import os
import random
import secrets
import string
from datetime import datetime

import pandas as pd
import streamlit as st

DB_FILE = "data.json"
MAX_DEPOSIT = 10000
MAX_FAILED_LOGINS = 3

st.set_page_config(page_title="PyBank", page_icon="🏦", layout="centered")

# --------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Manrope:wght@400;500;700&display=swap');
html, body, [class*="css"] { font-family: 'Manrope', sans-serif; }
h1, h2, h3 { font-family: 'Fraunces', serif !important; color: #12263A; letter-spacing: -0.01em; }
.block-container { padding-top: 2rem; max-width: 960px; }
#MainMenu, footer { visibility: hidden; }

.hero { padding: 1.6rem 0 1rem 0; }
.hero h1 { font-size: 2.6rem; margin: 0; }
.hero p  { font-size: 1.05rem; color: #4A5D70; margin: .3rem 0 0 0; max-width: 34rem; }

.balance-card {
    background: linear-gradient(135deg, #12263A 0%, #0E6F73 100%);
    color: #fff; border-radius: 18px; padding: 1.6rem 1.8rem; margin-bottom: 1rem;
}
.balance-card .label  { opacity: .75; font-size: .9rem; }
.balance-card .amount { font-family: 'Fraunces', serif; font-size: 2.8rem; line-height: 1.15; margin: .2rem 0 .8rem 0; }
.balance-card .meta   { display: flex; gap: 2rem; flex-wrap: wrap; font-size: .9rem; opacity: .9; }
.balance-card code    { background: rgba(255,255,255,.15); color: #fff; padding: 2px 8px; border-radius: 6px; }

.stButton > button, .stFormSubmitButton > button { border-radius: 10px; font-weight: 700; }
.demo-note { font-size: .8rem; color: #6B7C8D; text-align: center; margin-top: 2.5rem; }
</style>
""",
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------
# Data layer
# --------------------------------------------------------------------------
class Bank:
    @staticmethod
    def load():
        if not os.path.exists(DB_FILE):
            return []
        try:
            with open(DB_FILE, "r") as fs:
                return json.loads(fs.read())
        except (json.JSONDecodeError, OSError):
            return []

    @staticmethod
    def save(data):
        with open(DB_FILE, "w") as fs:
            fs.write(json.dumps(data, indent=2))

    @staticmethod
    def get(data, accountno):
        for u in data:
            if u["accountno."] == accountno:
                return u
        return None

    @staticmethod
    def generate_account(existing):
        while True:
            chars = (
                random.choices(string.digits, k=3)
                + random.choices("!@#$%^&*_", k=1)
                + random.choices(string.ascii_letters, k=2)
            )
            random.shuffle(chars)
            acc = "".join(chars)
            if acc not in existing:
                return acc


def hash_pin(pin: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt.encode(), 100_000).hex()


def set_pin(user: dict, pin: str):
    user["salt"] = secrets.token_hex(8)
    user["pin_hash"] = hash_pin(pin, user["salt"])
    user.pop("pin", None)  # drop any legacy plain-text PIN


def check_pin(user: dict, pin: str) -> bool:
    if "pin_hash" in user:
        return secrets.compare_digest(hash_pin(pin, user["salt"]), user["pin_hash"])
    return str(user.get("pin")) == pin  # legacy accounts from the old version


def log_txn(user: dict, kind: str, amount: int, note: str = ""):
    user.setdefault("history", []).append(
        {
            "time": datetime.now().strftime("%d %b %Y, %H:%M"),
            "type": kind,
            "amount": amount,
            "note": note,
            "balance": user["balance"],
        }
    )


def valid_pin(pin: str) -> bool:
    return pin.isdigit() and len(pin) == 4


def rupees(n) -> str:
    return f"₹{int(n):,}"


# --------------------------------------------------------------------------
# Session helpers
# --------------------------------------------------------------------------
st.session_state.setdefault("acc", None)
st.session_state.setdefault("fails", 0)


def flash(kind: str, msg: str):
    st.session_state["flash"] = (kind, msg)


def show_flash():
    item = st.session_state.pop("flash", None)
    if item:
        kind, msg = item
        getattr(st, kind)(msg)
        st.toast(msg, icon="✅" if kind == "success" else "⚠️")


def logout():
    st.session_state.acc = None
    st.session_state.fails = 0


# --------------------------------------------------------------------------
# Landing: log in / open account
# --------------------------------------------------------------------------
def auth_screen():
    st.markdown(
        """<div class="hero"><h1>🏦 PyBank</h1>
        <p>Open an account, move money and keep track of every rupee — all in one place.</p></div>""",
        unsafe_allow_html=True,
    )
    show_flash()
    tab_login, tab_open = st.tabs(["Log in", "Open an account"])

    with tab_login:
        if st.session_state.fails >= MAX_FAILED_LOGINS:
            st.error("Too many wrong attempts. Refresh the page to try again.")
        else:
            with st.form("login_form"):
                acc = st.text_input("Account number")
                pin = st.text_input("PIN", type="password", max_chars=4)
                go = st.form_submit_button("Log in", type="primary", use_container_width=True)
            if go:
                data = Bank.load()
                user = Bank.get(data, acc.strip())
                if user and check_pin(user, pin.strip()):
                    if "pin_hash" not in user:  # upgrade legacy plain-text PIN
                        set_pin(user, pin.strip())
                        Bank.save(data)
                    st.session_state.acc = user["accountno."]
                    st.session_state.fails = 0
                    st.rerun()
                else:
                    st.session_state.fails += 1
                    left = MAX_FAILED_LOGINS - st.session_state.fails
                    st.error(f"Account number or PIN is incorrect. {left} attempt(s) left.")

    with tab_open:
        with st.form("open_form"):
            name = st.text_input("Full name")
            c1, c2 = st.columns(2)
            age = c1.number_input("Age", min_value=0, max_value=120, value=18)
            phone = c2.text_input("Phone number")
            email = st.text_input("Email")
            c3, c4 = st.columns(2)
            pin = c3.text_input("Choose a 4-digit PIN", type="password", max_chars=4)
            pin2 = c4.text_input("Confirm PIN", type="password", max_chars=4)
            go = st.form_submit_button("Open account", type="primary", use_container_width=True)
        if go:
            if not name.strip():
                st.error("Enter your name.")
            elif age < 18:
                st.error("You must be 18 or older to open an account.")
            elif not phone.strip().isdigit():
                st.error("Phone number must contain digits only.")
            elif "@" not in email:
                st.error("Enter a valid email address.")
            elif not valid_pin(pin):
                st.error("PIN must be exactly 4 digits.")
            elif pin != pin2:
                st.error("The two PINs don't match.")
            else:
                data = Bank.load()
                user = {
                    "name": name.strip(),
                    "age": int(age),
                    "phone": int(phone),
                    "email": email.strip(),
                    "accountno.": Bank.generate_account({u["accountno."] for u in data}),
                    "balance": 0,
                    "history": [],
                }
                set_pin(user, pin)
                log_txn(user, "Account opened", 0)
                data.append(user)
                Bank.save(data)
                st.session_state.acc = user["accountno."]
                st.session_state.just_created = True
                st.rerun()

    st.markdown(
        '<div class="demo-note">Demo project — not a real bank. Please don\'t enter real personal details.</div>',
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------
# Transaction callbacks (run before the page re-renders)
# --------------------------------------------------------------------------
def do_deposit(acc):
    amt = int(st.session_state.get("dep_amt", 0))
    data = Bank.load()
    u = Bank.get(data, acc)
    if amt <= 0:
        flash("error", "Enter an amount greater than ₹0.")
    elif amt > MAX_DEPOSIT:
        flash("error", f"You can deposit up to {rupees(MAX_DEPOSIT)} at a time.")
    else:
        u["balance"] += amt
        log_txn(u, "Deposit", amt)
        Bank.save(data)
        st.session_state["dep_amt"] = 0
        flash("success", f"Deposited {rupees(amt)}. New balance: {rupees(u['balance'])}.")


def do_withdraw(acc):
    amt = int(st.session_state.get("wd_amt", 0))
    data = Bank.load()
    u = Bank.get(data, acc)
    if amt <= 0:
        flash("error", "Enter an amount greater than ₹0.")
    elif amt > u["balance"]:
        flash("error", f"Insufficient balance. You have {rupees(u['balance'])}.")
    else:
        u["balance"] -= amt
        log_txn(u, "Withdrawal", amt)
        Bank.save(data)
        st.session_state["wd_amt"] = 0
        flash("success", f"Withdrew {rupees(amt)}. New balance: {rupees(u['balance'])}.")


def do_transfer(acc):
    amt = int(st.session_state.get("tr_amt", 0))
    to = st.session_state.get("tr_to", "").strip()
    data = Bank.load()
    me, other = Bank.get(data, acc), Bank.get(data, to)
    if not other:
        flash("error", "We couldn't find that account number.")
    elif to == acc:
        flash("error", "You can't transfer to your own account.")
    elif amt <= 0:
        flash("error", "Enter an amount greater than ₹0.")
    elif amt > me["balance"]:
        flash("error", f"Insufficient balance. You have {rupees(me['balance'])}.")
    else:
        me["balance"] -= amt
        other["balance"] += amt
        log_txn(me, "Transfer sent", amt, f"to {other['name']}")
        log_txn(other, "Transfer received", amt, f"from {me['name']}")
        Bank.save(data)
        st.session_state["tr_amt"] = 0
        st.session_state["tr_to"] = ""
        flash("success", f"Sent {rupees(amt)} to {other['name']}.")


def quick_amount(key: str, label_values=(500, 1000, 5000, 10000)):
    cols = st.columns(len(label_values))
    for c, v in zip(cols, label_values):
        c.button(rupees(v), key=f"{key}_q{v}", use_container_width=True,
                 on_click=lambda k=key, x=v: st.session_state.__setitem__(k, x))


# --------------------------------------------------------------------------
# Dashboard pages
# --------------------------------------------------------------------------
def page_overview(user):
    st.markdown(
        f"""<div class="balance-card">
        <div class="label">Available balance</div>
        <div class="amount">{rupees(user['balance'])}</div>
        <div class="meta"><span>Account <code>{html.escape(user['accountno.'])}</code></span>
        <span>{html.escape(user['name'])}</span></div></div>""",
        unsafe_allow_html=True,
    )
    hist = user.get("history", [])
    money = [h for h in hist if h["type"] != "Account opened"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Transactions", len(money))
    c2.metric("Total deposited", rupees(sum(h["amount"] for h in money if h["type"] == "Deposit")))
    c3.metric("Total withdrawn", rupees(sum(h["amount"] for h in money if h["type"] == "Withdrawal")))

    if len(hist) >= 2:
        st.subheader("Balance over time")
        df = pd.DataFrame({"Balance": [h["balance"] for h in hist]})
        df.index = range(1, len(df) + 1)
        st.area_chart(df, color="#0E9F8E", height=220)

    st.subheader("Recent activity")
    if not money:
        st.info("No transactions yet. Make your first deposit from the menu.")
    for h in reversed(money[-5:]):
        sign = "+" if h["type"] in ("Deposit", "Transfer received") else "−"
        note = f" · {h['note']}" if h.get("note") else ""
        st.write(f"**{sign}{rupees(h['amount'])}** {h['type']}{note}  \n:gray[{h['time']}]")


def page_deposit(user):
    st.header("Deposit")
    st.caption(f"Up to {rupees(MAX_DEPOSIT)} per deposit.")
    quick_amount("dep_amt")
    st.number_input("Amount (₹)", min_value=0, step=100, key="dep_amt")
    st.button("Deposit money", type="primary", on_click=do_deposit, args=(user["accountno."],))


def page_withdraw(user):
    st.header("Withdraw")
    st.caption(f"You have {rupees(user['balance'])} available.")
    quick_amount("wd_amt")
    st.number_input("Amount (₹)", min_value=0, step=100, key="wd_amt")
    st.button("Withdraw money", type="primary", on_click=do_withdraw, args=(user["accountno."],))


def page_transfer(user):
    st.header("Send money")
    st.caption("Send money to another PyBank account.")
    st.text_input("Recipient's account number", key="tr_to")
    quick_amount("tr_amt", (100, 500, 1000, 5000))
    st.number_input("Amount (₹)", min_value=0, step=100, key="tr_amt")
    st.button("Send money", type="primary", on_click=do_transfer, args=(user["accountno."],))


def page_history(user):
    st.header("Transaction history")
    hist = user.get("history", [])
    if len(hist) <= 1:
        st.info("Nothing here yet. Your deposits, withdrawals and transfers will appear here.")
        return
    df = pd.DataFrame(hist[::-1]).rename(
        columns={"time": "Date", "type": "Type", "amount": "Amount (₹)", "note": "Details", "balance": "Balance (₹)"}
    )
    st.dataframe(df, hide_index=True, use_container_width=True)
    st.download_button("Download statement (CSV)", df.to_csv(index=False), "statement.csv", "text/csv")


def page_settings(user, data):
    st.header("Settings")
    st.subheader("Profile")
    with st.form("profile_form"):
        name = st.text_input("Name", value=user["name"])
        c1, c2 = st.columns(2)
        age = c1.number_input("Age", min_value=18, max_value=120, value=int(user["age"]))
        phone = c2.text_input("Phone number", value=str(user["phone"]))
        email = st.text_input("Email", value=user["email"])
        save = st.form_submit_button("Save changes", type="primary")
    if save:
        if not name.strip():
            st.error("Name can't be empty.")
        elif not phone.strip().isdigit():
            st.error("Phone number must contain digits only.")
        elif "@" not in email:
            st.error("Enter a valid email address.")
        else:
            user.update(name=name.strip(), age=int(age), phone=int(phone), email=email.strip())
            Bank.save(data)
            flash("success", "Profile updated.")
            st.rerun()

    st.subheader("Change PIN")
    with st.form("pin_form", clear_on_submit=True):
        old = st.text_input("Current PIN", type="password", max_chars=4)
        new = st.text_input("New 4-digit PIN", type="password", max_chars=4)
        go = st.form_submit_button("Change PIN")
    if go:
        if not check_pin(user, old):
            st.error("Current PIN is incorrect.")
        elif not valid_pin(new):
            st.error("New PIN must be exactly 4 digits.")
        else:
            set_pin(user, new)
            Bank.save(data)
            st.success("PIN changed.")

    with st.expander("Delete account"):
        st.warning("This permanently deletes your account and its balance.")
        pin = st.text_input("Enter your PIN", type="password", max_chars=4, key="del_pin")
        sure = st.text_input("Type DELETE to confirm", key="del_confirm")
        if st.button("Delete my account", disabled=sure != "DELETE"):
            if check_pin(user, pin):
                data.remove(user)
                Bank.save(data)
                logout()
                flash("success", "Your account has been deleted.")
                st.rerun()
            else:
                st.error("PIN is incorrect.")


# --------------------------------------------------------------------------
# App shell
# --------------------------------------------------------------------------
def dashboard():
    data = Bank.load()
    user = Bank.get(data, st.session_state.acc)
    if not user:
        logout()
        st.rerun()

    if st.session_state.pop("just_created", False):
        st.balloons()
        st.success(f"Welcome, {user['name']}! Your account number is **{user['accountno.']}** — save it, you need it to log in.")

    with st.sidebar:
        st.markdown(f"### 👋 Hi, {user['name'].split()[0]}")
        page = st.radio("Menu", ["Overview", "Deposit", "Withdraw", "Send money", "History", "Settings"],
                        label_visibility="collapsed")
        st.divider()
        st.button("Log out", on_click=logout, use_container_width=True)

    show_flash()
    pages = {
        "Overview": lambda: page_overview(user),
        "Deposit": lambda: page_deposit(user),
        "Withdraw": lambda: page_withdraw(user),
        "Send money": lambda: page_transfer(user),
        "History": lambda: page_history(user),
        "Settings": lambda: page_settings(user, data),
    }
    pages[page]()
    st.markdown(
        '<div class="demo-note">Demo project — not a real bank.</div>', unsafe_allow_html=True
    )


if st.session_state.acc:
    dashboard()
else:
    auth_screen()