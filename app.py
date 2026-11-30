import streamlit as st
import sqlite3
import pandas as pd
from datetime import date
import plotly.express as px
import os
from fpdf import FPDF
from io import BytesIO

st.set_page_config(page_title="ChinaWalaGlobal Tracker", page_icon="📦", layout="wide", initial_sidebar_state="expanded")

DB_PATH = "chinawalaglobal.db"
LOGO_PATH = "logo.png"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS clients (
        client_id TEXT PRIMARY KEY, name TEXT NOT NULL, address TEXT, email TEXT, contact TEXT, company TEXT, notes TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        transaction_id TEXT PRIMARY KEY, date TEXT, client_id TEXT, description TEXT,
        payment_received REAL DEFAULT 0, supplier_payment REAL DEFAULT 0, domestic_shipping REAL DEFAULT 0,
        international_shipping REAL DEFAULT 0, other_expenses REAL DEFAULT 0, currency TEXT DEFAULT 'USD',
        status TEXT DEFAULT 'Pending', notes TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS invoice_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT, transaction_id TEXT, product_name TEXT, description TEXT,
        quantity REAL DEFAULT 1, unit_price REAL DEFAULT 0, domestic_shipping REAL DEFAULT 0,
        international_shipping REAL DEFAULT 0, image_path TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS salaries (
        id INTEGER PRIMARY KEY AUTOINCREMENT, employee_name TEXT, position TEXT, amount REAL, month TEXT, date_paid TEXT, notes TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS company_expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, category TEXT, description TEXT, amount REAL, notes TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS va_commissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, client_id TEXT, service_type TEXT,
        description TEXT, commission_amount REAL, currency TEXT DEFAULT 'USD', status TEXT DEFAULT 'Received', notes TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS products_catalog (
        id INTEGER PRIMARY KEY AUTOINCREMENT, product_name TEXT NOT NULL,
        supplier_cost_cny REAL DEFAULT 0, shipping_rate_cny REAL DEFAULT 0, quote_price_cny REAL DEFAULT 0,
        description TEXT, notes TEXT, image_path TEXT)''')
    # Add missing columns safely
    for table, col, typ in [
        ("products_catalog", "image_path", "TEXT"),
        ("products_catalog", "supplier_cost_cny", "REAL DEFAULT 0"),
        ("products_catalog", "shipping_rate_cny", "REAL DEFAULT 0"),
        ("products_catalog", "quote_price_cny", "REAL DEFAULT 0"),
        ("transactions", "currency", "TEXT DEFAULT 'USD'"),
        ("invoice_products", "domestic_shipping", "REAL DEFAULT 0"),
        ("invoice_products", "international_shipping", "REAL DEFAULT 0"),
    ]:
        try:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
        except:
            pass
    conn.commit()
    conn.close()

init_db()

def get_conn():
    return sqlite3.connect(DB_PATH)

def generate_invoice_pdf(trans, client, products):
    pdf = FPDF()
    pdf.add_page()
    if os.path.exists(LOGO_PATH):
        pdf.image(LOGO_PATH, x=10, y=8, w=40)
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "ChinaWalaGlobal", ln=True, align="R")
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 6, "Global Service", ln=True, align="R")
    pdf.ln(15)
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "INVOICE", ln=True, align="C")
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, f"Invoice No: {trans.get('transaction_id','')}", ln=True)
    pdf.cell(0, 8, f"Date: {trans.get('date','')}", ln=True)
    if client:
        pdf.ln(4)
        pdf.set_font("Arial", "B", 11)
        pdf.cell(0, 8, "Bill To:", ln=True)
        pdf.set_font("Arial", "", 11)
        pdf.cell(0, 6, str(client.get('name','')), ln=True)
        if client.get('address'):
            pdf.multi_cell(0, 6, str(client['address']))
        if client.get('email'):
            pdf.cell(0, 6, f"Email: {client.get('email')}", ln=True)
        if client.get('contact'):
            pdf.cell(0, 6, f"Contact: {client.get('contact')}", ln=True)
    pdf.ln(8)
    pdf.set_font("Arial", "B", 9)
    pdf.cell(50, 8, "Product", border=1)
    pdf.cell(20, 8, "Qty", border=1)
    pdf.cell(25, 8, "Unit Price", border=1)
    pdf.cell(25, 8, "Dom Ship", border=1)
    pdf.cell(25, 8, "Intl Ship", border=1)
    pdf.cell(25, 8, "Total", border=1, ln=True)
    pdf.set_font("Arial", "", 9)
    sym = "$" if trans.get('currency','USD') == "USD" else "Rs "
    for p in products:
        qty = p.get('quantity') or 1
        unit = p.get('unit_price') or 0
        dom = p.get('domestic_shipping') or 0
        intl = p.get('international_shipping') or 0
        tot = (qty * unit) + dom + intl
        pdf.cell(50, 8, str(p.get('product_name',''))[:20], border=1)
        pdf.cell(20, 8, str(qty), border=1)
        pdf.cell(25, 8, f"{sym}{unit:,.2f}", border=1)
        pdf.cell(25, 8, f"{sym}{dom:,.2f}", border=1)
        pdf.cell(25, 8, f"{sym}{intl:,.2f}", border=1)
        pdf.cell(25, 8, f"{sym}{tot:,.2f}", border=1, ln=True)
    pdf.ln(6)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, f"Total Amount: {sym}{trans.get('payment_received',0):,.2f}", ln=True)
    pdf.ln(12)
    pdf.set_font("Arial", "I", 9)
    pdf.cell(0, 6, "ChinaWalaGlobal | WhatsApp: +923214819005 | WeChat: Chinawalaglobal_", ln=True)
    pdf.cell(0, 6, "Email: chinawalaglobal@gmail.com", ln=True)
    buf = BytesIO()
    pdf.output(buf)
    buf.seek(0)
    return buf.getvalue()

# Sidebar
st.sidebar.title("ChinaWalaGlobal")
if os.path.exists(LOGO_PATH):
    st.sidebar.image(LOGO_PATH, width=150)
st.sidebar.markdown("---")
menu = st.sidebar.radio("Navigation", [
    "Dashboard", "PNL", "Clients", "Client Dashboard", "Products Catalog",
    "Transactions", "Add Transaction", "VA Services", "Salaries", "Company Expenses", "Reports & Export"
])
st.sidebar.markdown("### Exchange Rates")
usd_to_cny = st.sidebar.number_input("1 USD = CNY", min_value=1.0, value=7.25, step=0.01)
usd_to_pkr = st.sidebar.number_input("1 USD = PKR", min_value=1.0, value=278.0, step=0.5)
st.sidebar.markdown("---")
st.sidebar.info("Data stored in chinawalaglobal.db")

def format_money(amount_usd):
    """Show amount clearly in USD, CNY and PKR"""
    if amount_usd is None:
        amount_usd = 0
    cny = amount_usd * usd_to_cny
    pkr = amount_usd * usd_to_pkr
    return f"${amount_usd:,.2f}\n¥{cny:,.0f}\nRs {pkr:,.0f}"

# ========== DASHBOARD ==========
if menu == "Dashboard":
    st.title("ChinaWalaGlobal Dashboard")
    conn = get_conn()
    orders = pd.read_sql("SELECT * FROM transactions", conn)
    va_sum = pd.read_sql("SELECT COALESCE(SUM(commission_amount),0) t FROM va_commissions", conn).iloc[0]['t'] or 0
    sal_sum = pd.read_sql("SELECT COALESCE(SUM(amount),0) t FROM salaries", conn).iloc[0]['t'] or 0
    exp_sum = pd.read_sql("SELECT COALESCE(SUM(amount),0) t FROM company_expenses", conn).iloc[0]['t'] or 0
    clients_count = pd.read_sql("SELECT COUNT(*) c FROM clients", conn).iloc[0]['c'] or 0
    products_count = pd.read_sql("SELECT COUNT(*) c FROM products_catalog", conn).iloc[0]['c'] or 0
    conn.close()

    inc = orders['payment_received'].sum() if not orders.empty else 0
    cost = 0
    if not orders.empty:
        cost = (orders['supplier_payment'] + orders['domestic_shipping'] + 
                orders['international_shipping'] + orders['other_expenses']).sum()
    net = inc + va_sum - cost - sal_sum - exp_sum

    st.subheader("Key Metrics")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Orders Income", f"${inc:,.2f}")
        st.caption(f"¥{inc*usd_to_cny:,.0f} | Rs {inc*usd_to_pkr:,.0f}")
    with c2:
        st.metric("VA Commissions", f"${va_sum:,.2f}")
        st.caption(f"¥{va_sum*usd_to_cny:,.0f} | Rs {va_sum*usd_to_pkr:,.0f}")
    with c3:
        total_exp = cost + sal_sum + exp_sum
        st.metric("Total Expenses", f"${total_exp:,.2f}")
        st.caption(f"¥{total_exp*usd_to_cny:,.0f} | Rs {total_exp*usd_to_pkr:,.0f}")
    with c4:
        st.metric("Net Profit", f"${net:,.2f}")
        st.caption(f"¥{net*usd_to_cny:,.0f} | Rs {net*usd_to_pkr:,.0f}")

    st.subheader("Business Stats")
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Total Clients", clients_count)
    c6.metric("Products in Catalog", products_count)
    c7.metric("Total Transactions", len(orders))
    with c8:
        st.metric("Salaries Paid", f"${sal_sum:,.2f}")
        st.caption(f"¥{sal_sum*usd_to_cny:,.0f} | Rs {sal_sum*usd_to_pkr:,.0f}")

    if not orders.empty:
        st.subheader("Recent Transactions")
        st.dataframe(orders[['transaction_id','date','description','payment_received','status']].head(10), 
                     use_container_width=True, hide_index=True)

# ========== PNL ==========
elif menu == "PNL":
    st.title("Profit & Loss Statement")
    conn = get_conn()
    orders = pd.read_sql("SELECT * FROM transactions", conn)
    va = pd.read_sql("SELECT COALESCE(SUM(commission_amount),0) t FROM va_commissions", conn).iloc[0]['t'] or 0
    sal = pd.read_sql("SELECT COALESCE(SUM(amount),0) t FROM salaries", conn).iloc[0]['t'] or 0
    exp = pd.read_sql("SELECT COALESCE(SUM(amount),0) t FROM company_expenses", conn).iloc[0]['t'] or 0
    conn.close()

    order_inc = orders['payment_received'].sum() if not orders.empty else 0
    order_cost = 0
    if not orders.empty:
        order_cost = (orders['supplier_payment'] + orders['domestic_shipping'] + 
                      orders['international_shipping'] + orders['other_expenses']).sum()
    total_income = order_inc + va
    total_exp = order_cost + sal + exp
    net = total_income - total_exp

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Income", f"${total_income:,.2f}")
        st.caption(f"¥{total_income*usd_to_cny:,.0f} | Rs {total_income*usd_to_pkr:,.0f}")
    with col2:
        st.metric("Total Expenses", f"${total_exp:,.2f}")
        st.caption(f"¥{total_exp*usd_to_cny:,.0f} | Rs {total_exp*usd_to_pkr:,.0f}")
    with col3:
        st.metric("Net Profit / Loss", f"${net:,.2f}")
        st.caption(f"¥{net*usd_to_cny:,.0f} | Rs {net*usd_to_pkr:,.0f}")

    pnl_data = pd.DataFrame({
        "Item": ["Orders Income", "VA Commissions", "Order Costs", "Salaries", "Company Expenses", "NET PROFIT"],
        "Amount": [order_inc, va, -order_cost, -sal, -exp, net]
    })
    st.dataframe(pnl_data, use_container_width=True, hide_index=True)
    fig = px.bar(pnl_data[pnl_data['Item']!="NET PROFIT"], x="Item", y="Amount", color="Amount",
                 color_continuous_scale=["red","green"], title="Income vs Expenses")
    st.plotly_chart(fig, use_container_width=True)

# ========== CLIENTS ==========
elif menu == "Clients":
    st.title("Client Management")
    tab1, tab2, tab3 = st.tabs(["View Clients", "Add New Client", "Edit / Delete"])
    with tab1:
        conn = get_conn()
        df = pd.read_sql("SELECT * FROM clients ORDER BY name", conn)
        conn.close()
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No clients yet.")
    with tab2:
        with st.form("add_client"):
            col1, col2 = st.columns(2)
            with col1:
                cid = st.text_input("Client ID *")
                name = st.text_input("Client Name *")
                email = st.text_input("Email")
                contact = st.text_input("Contact / WhatsApp")
            with col2:
                address = st.text_area("Address")
                company = st.text_input("Company / Platform")
                notes = st.text_area("Notes")
            if st.form_submit_button("Add Client"):
                if cid and name:
                    try:
                        conn = get_conn()
                        conn.execute("INSERT INTO clients VALUES (?,?,?,?,?,?,?)", (cid, name, address, email, contact, company, notes))
                        conn.commit()
                        conn.close()
                        st.success("Client added!")
                        st.rerun()
                    except:
                        st.error("Client ID already exists!")
    with tab3:
        conn = get_conn()
        cl = pd.read_sql("SELECT client_id, name FROM clients", conn)
        conn.close()
        if not cl.empty:
            sel = st.selectbox("Select Client", cl['client_id'] + " - " + cl['name'])
            cid = sel.split(" - ")[0]
            conn = get_conn()
            r = pd.read_sql("SELECT * FROM clients WHERE client_id=?", conn, params=(cid,)).iloc[0]
            conn.close()
            with st.form("edit_client"):
                name = st.text_input("Name", value=r['name'])
                email = st.text_input("Email", value=r['email'] or "")
                contact = st.text_input("Contact", value=r['contact'] or "")
                address = st.text_area("Address", value=r['address'] or "")
                company = st.text_input("Company", value=r['company'] or "")
                notes = st.text_area("Notes", value=r['notes'] or "")
                c1, c2 = st.columns(2)
                with c1:
                    if st.form_submit_button("Update"):
                        conn = get_conn()
                        conn.execute("UPDATE clients SET name=?,email=?,contact=?,address=?,company=?,notes=? WHERE client_id=?",
                                     (name, email, contact, address, company, notes, cid))
                        conn.commit()
                        conn.close()
                        st.success("Updated!")
                        st.rerun()
                with c2:
                    if st.form_submit_button("Delete"):
                        conn = get_conn()
                        conn.execute("DELETE FROM clients WHERE client_id=?", (cid,))
                        conn.commit()
                        conn.close()
                        st.success("Deleted!")
                        st.rerun()

# ========== CLIENT DASHBOARD ==========
elif menu == "Client Dashboard":
    st.title("Client Dashboard")
    conn = get_conn()
    cl = pd.read_sql("SELECT client_id, name FROM clients ORDER BY name", conn)
    conn.close()
    if cl.empty:
        st.info("No clients yet.")
    else:
        sel = st.selectbox("Select Client", cl['client_id'] + " - " + cl['name'])
        cid = sel.split(" - ")[0]
        cname = sel.split(" - ")[1]
        conn = get_conn()
        info = pd.read_sql("SELECT * FROM clients WHERE client_id=?", conn, params=(cid,)).iloc[0]
        orders = pd.read_sql("SELECT * FROM transactions WHERE client_id=? ORDER BY date DESC", conn, params=(cid,))
        va = pd.read_sql("SELECT * FROM va_commissions WHERE client_id=? ORDER BY date DESC", conn, params=(cid,))
        conn.close()

        st.header(f"Business with {cname}")
        st.write(f"**Email:** {info['email'] or '-'} | **Contact:** {info['contact'] or '-'} | **Company:** {info['company'] or '-'}")
        if info['address']:
            st.write(f"**Address:** {info['address']}")

        oi = orders['payment_received'].sum() if not orders.empty else 0
        oc = 0
        if not orders.empty:
            oc = (orders['supplier_payment'] + orders['domestic_shipping'] + orders['international_shipping'] + orders['other_expenses']).sum()
        vai = va['commission_amount'].sum() if not va.empty else 0
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Orders Income", f"${oi:,.2f}")
        c2.metric("Order Costs", f"${oc:,.2f}")
        c3.metric("VA Commissions", f"${vai:,.2f}")
        c4.metric("Client Profit", f"${oi - oc + vai:,.2f}")

        st.subheader("Orders / Transactions")
        if not orders.empty:
            st.dataframe(orders[['transaction_id','date','description','payment_received','status']], use_container_width=True, hide_index=True)
        else:
            st.info("No orders with this client.")
        st.subheader("VA Services")
        if not va.empty:
            st.dataframe(va[['date','service_type','description','commission_amount','status']], use_container_width=True, hide_index=True)
        else:
            st.info("No VA commissions.")

# ========== PRODUCTS CATALOG ==========
elif menu == "Products Catalog":
    st.title("Products Catalog (For Quoting)")
    tab1, tab2, tab3 = st.tabs(["View Products", "Add Product", "Edit / Delete"])
    with tab1:
        conn = get_conn()
        prod = pd.read_sql("SELECT * FROM products_catalog ORDER BY product_name", conn)
        conn.close()
        if not prod.empty:
            for _, row in prod.iterrows():
                cols = st.columns([1, 4])
                with cols[0]:
                    if row.get('image_path') and os.path.exists(str(row['image_path'])):
                        st.image(row['image_path'], width=140)
                    else:
                        st.write("No Image")
                with cols[1]:
                    st.write(f"**{row['product_name']}**")
                    sc = row.get('supplier_cost_cny') or 0
                    qp = row.get('quote_price_cny') or 0
                    st.write(f"Supplier: ¥{sc:,.2f} ≈ ${sc/usd_to_cny:,.2f} | Rs {(sc/usd_to_cny)*usd_to_pkr:,.0f}")
                    st.write(f"Quote Price: ¥{qp:,.2f} ≈ ${qp/usd_to_cny:,.2f} | Rs {(qp/usd_to_cny)*usd_to_pkr:,.0f}")
                    if row.get('description'):
                        st.caption(row['description'])
                st.divider()
            st.caption(f"Rates: 1 USD = {usd_to_cny} CNY | 1 USD = {usd_to_pkr} PKR")
        else:
            st.info("No products yet.")
    with tab2:
        with st.form("add_prod"):
            name = st.text_input("Product Name *")
            sc = st.number_input("Supplier Cost (CNY)", 0.0)
            ship = st.number_input("Shipping Rate (CNY) optional", 0.0)
            qp = st.number_input("Quote Price (CNY)", 0.0)
            desc = st.text_area("Description")
            notes = st.text_area("Notes")
            img = st.file_uploader("Product Picture", type=["png","jpg","jpeg"])
            if sc > 0: st.write(f"≈ Supplier: **${sc/usd_to_cny:,.2f}** | **Rs {(sc/usd_to_cny)*usd_to_pkr:,.0f}**")
            if qp > 0: st.write(f"≈ Quote: **${qp/usd_to_cny:,.2f}** | **Rs {(qp/usd_to_cny)*usd_to_pkr:,.0f}**")
            if st.form_submit_button("Save Product") and name:
                path = None
                if img:
                    os.makedirs("catalog_images", exist_ok=True)
                    path = f"catalog_images/{name[:30].replace(' ','_')}.jpg"
                    with open(path, "wb") as f:
                        f.write(img.getbuffer())
                conn = get_conn()
                conn.execute('''INSERT INTO products_catalog 
                                (product_name, supplier_cost_cny, shipping_rate_cny, quote_price_cny, description, notes, image_path)
                                VALUES (?,?,?,?,?,?,?)''', (name, sc, ship, qp, desc, notes, path))
                conn.commit()
                conn.close()
                st.success("Saved!")
                st.rerun()
    with tab3:
        conn = get_conn()
        lst = pd.read_sql("SELECT id, product_name, quote_price_cny FROM products_catalog", conn)
        conn.close()
        if not lst.empty:
            sel = st.selectbox("Select", [f"{r['id']} | {r['product_name']} | ¥{r['quote_price_cny']}" for _, r in lst.iterrows()])
            pid = int(sel.split(" | ")[0])
            conn = get_conn()
            r = pd.read_sql("SELECT * FROM products_catalog WHERE id=?", conn, params=(pid,)).iloc[0]
            conn.close()
            with st.form("edit_prod"):
                name = st.text_input("Name", value=r['product_name'])
                sc = st.number_input("Supplier CNY", value=float(r.get('supplier_cost_cny') or 0))
                ship = st.number_input("Shipping CNY", value=float(r.get('shipping_rate_cny') or 0))
                qp = st.number_input("Quote CNY", value=float(r.get('quote_price_cny') or 0))
                desc = st.text_area("Description", value=r['description'] or "")
                notes = st.text_area("Notes", value=r['notes'] or "")
                newimg = st.file_uploader("New Picture", type=["png","jpg","jpeg"])
                if r.get('image_path') and os.path.exists(str(r['image_path'])):
                    st.image(r['image_path'], width=150, caption="Current")
                c1, c2 = st.columns(2)
                with c1:
                    if st.form_submit_button("Update"):
                        path = r.get('image_path')
                        if newimg:
                            os.makedirs("catalog_images", exist_ok=True)
                            path = f"catalog_images/{name[:30].replace(' ','_')}.jpg"
                            with open(path, "wb") as f:
                                f.write(newimg.getbuffer())
                        conn = get_conn()
                        conn.execute('''UPDATE products_catalog SET product_name=?, supplier_cost_cny=?, shipping_rate_cny=?,
                                        quote_price_cny=?, description=?, notes=?, image_path=? WHERE id=?''',
                                     (name, sc, ship, qp, desc, notes, path, pid))
                        conn.commit()
                        conn.close()
                        st.success("Updated!")
                        st.rerun()
                with c2:
                    if st.form_submit_button("Delete"):
                        conn = get_conn()
                        conn.execute("DELETE FROM products_catalog WHERE id=?", (pid,))
                        conn.commit()
                        conn.close()
                        st.success("Deleted!")
                        st.rerun()

# ========== TRANSACTIONS ==========
elif menu == "Transactions":
    st.title("All Transactions / Invoices")
    conn = get_conn()
    df = pd.read_sql('''SELECT t.*, c.name as client_name FROM transactions t 
                        LEFT JOIN clients c ON t.client_id = c.client_id ORDER BY t.date DESC''', conn)
    conn.close()
    if not df.empty:
        st.dataframe(df[['transaction_id','date','client_name','description','payment_received','currency','status']], 
                     use_container_width=True, hide_index=True)
        st.subheader("Generate Invoice PDF")
        sel = st.selectbox("Select Invoice", df['transaction_id'])
        if st.button("Download PDF Invoice"):
            tr = df[df['transaction_id']==sel].iloc[0]
            client = None
            if pd.notna(tr['client_id']):
                conn = get_conn()
                cd = pd.read_sql("SELECT * FROM clients WHERE client_id=?", conn, params=(tr['client_id'],))
                conn.close()
                if not cd.empty:
                    client = cd.iloc[0].to_dict()
            conn = get_conn()
            prods = pd.read_sql("SELECT * FROM invoice_products WHERE transaction_id=?", conn, params=(sel,))
            conn.close()
            pdf = generate_invoice_pdf(tr.to_dict(), client, prods.to_dict('records') if not prods.empty else [])
            st.download_button("Download Invoice", pdf, f"Invoice_{sel}.pdf", "application/pdf")
        st.subheader("Delete Transaction")
        delid = st.selectbox("Select to Delete", df['transaction_id'], key="del")
        confirm = st.checkbox(f"I confirm I want to delete {delid}")
        if st.button("Delete Selected") and confirm:
            conn = get_conn()
            conn.execute("DELETE FROM invoice_products WHERE transaction_id=?", (delid,))
            conn.execute("DELETE FROM transactions WHERE transaction_id=?", (delid,))
            conn.commit()
            conn.close()
            st.success("Deleted!")
            st.rerun()
        elif st.button("Delete Selected") and not confirm:
            st.warning("Please check the confirmation box first.")
    else:
        st.info("No transactions yet.")

# ========== ADD TRANSACTION ==========
elif menu == "Add Transaction":
    st.title("Add New Transaction / Invoice")
    conn = get_conn()
    cls = pd.read_sql("SELECT client_id, name FROM clients", conn)
    conn.close()
    opts = ["-- Select Client --"] + [f"{r['client_id']} - {r['name']}" for _, r in cls.iterrows()]
    with st.form("add_trans"):
        col1, col2 = st.columns(2)
        with col1:
            tid = st.text_input("Invoice / Transaction ID *")
            tdate = st.date_input("Date", value=date.today())
            ch = st.selectbox("Client", opts)
            desc = st.text_input("Description")
            curr = st.selectbox("Currency", ["USD", "PKR"])
            status = st.selectbox("Status", ["Pending", "In Progress", "Completed", "Cancelled"])
        with col2:
            received = st.number_input("Payment Received", 0.0)
            supplier = st.number_input("Supplier Payment", 0.0)
            dom = st.number_input("Domestic Shipping", 0.0)
            intl = st.number_input("International Shipping", 0.0)
            other = st.number_input("Other Expenses", 0.0)
        notes = st.text_area("Notes")
        st.markdown("### Products in this Invoice")
        st.info("Fill the products you need (leave empty ones blank). All products will be saved under the same Invoice ID.")
        
        products = []
        for i in range(5):  # Allow up to 5 products
            with st.expander(f"Product {i+1}", expanded=(i < 2)):
                pc1, pc2, pc3 = st.columns(3)
                with pc1:
                    pn = st.text_input(f"Product Name", key=f"pn{i}")
                    pdesc = st.text_area(f"Description", key=f"pd{i}")
                with pc2:
                    pq = st.number_input(f"Quantity", min_value=0.0, value=1.0, key=f"pq{i}")
                    pp = st.number_input(f"Unit Price", min_value=0.0, value=0.0, key=f"pp{i}")
                with pc3:
                    pdom = st.number_input(f"Domestic Shipping", min_value=0.0, value=0.0, key=f"pdom{i}")
                    pintl = st.number_input(f"International Shipping", min_value=0.0, value=0.0, key=f"pintl{i}")
                    pimg = st.file_uploader(f"Product Picture", type=["png","jpg","jpeg"], key=f"pimg{i}")
                products.append((pn, pdesc, pq, pp, pdom, pintl, pimg))
        
        if st.form_submit_button("Save Transaction", type="primary") and tid:
            cid = ch.split(" - ")[0] if ch != "-- Select Client --" else None
            try:
                conn = get_conn()
                c = conn.cursor()
                c.execute('''INSERT INTO transactions (transaction_id,date,client_id,description,payment_received,
                             supplier_payment,domestic_shipping,international_shipping,other_expenses,currency,status,notes)
                             VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
                          (tid, str(tdate), cid, desc, received, supplier, dom, intl, other, curr, status, notes))
                os.makedirs("invoice_product_images", exist_ok=True)
                saved_count = 0
                for pn, pdesc, pq, pp, pdom, pintl, pimg in products:
                    if pn and pn.strip():
                        img_path = None
                        if pimg:
                            img_path = f"invoice_product_images/{tid}_{pn[:20].replace(' ','_')}.jpg"
                            with open(img_path, "wb") as f:
                                f.write(pimg.getbuffer())
                        c.execute('''INSERT INTO invoice_products (transaction_id,product_name,description,quantity,unit_price,domestic_shipping,international_shipping,image_path)
                                     VALUES (?,?,?,?,?,?,?,?)''', (tid, pn, pdesc, pq, pp, pdom, pintl, img_path))
                        saved_count += 1
                conn.commit()
                conn.close()
                st.success(f"Transaction saved with {saved_count} product(s)!")
                st.rerun()
            except sqlite3.IntegrityError:
                st.error("This Invoice/Transaction ID already exists. Please use a different ID (e.g. T002, INV-002).")
            except Exception as e:
                st.error(str(e))

# ========== VA SERVICES ==========
elif menu == "VA Services":
    st.title("E-commerce VA Services - Commissions")
    tab1, tab2, tab3 = st.tabs(["View", "Add", "Edit / Delete"])
    with tab1:
        conn = get_conn()
        df = pd.read_sql('''SELECT v.*, c.name as client_name FROM va_commissions v 
                            LEFT JOIN clients c ON v.client_id = c.client_id ORDER BY v.date DESC''', conn)
        conn.close()
        if not df.empty:
            st.dataframe(df[['date','client_name','service_type','description','commission_amount','currency','status']], 
                         use_container_width=True, hide_index=True)
            st.metric("Total Commissions", f"${df['commission_amount'].sum():,.2f}")
        else:
            st.info("No records yet.")
    with tab2:
        conn = get_conn()
        cls = pd.read_sql("SELECT client_id, name FROM clients", conn)
        conn.close()
        opts = ["-- Select --"] + [f"{r['client_id']} - {r['name']}" for _, r in cls.iterrows()]
        with st.form("add_va"):
            d = st.date_input("Date", value=date.today())
            ch = st.selectbox("Client", opts)
            stype = st.selectbox("Service Type", ["Amazon VA","eBay VA","Shopify VA","Etsy VA","Walmart VA","Product Listing","Customer Service","Other"])
            desc = st.text_input("Description")
            amt = st.number_input("Commission Amount *", 0.0)
            curr = st.selectbox("Currency", ["USD","PKR"])
            status = st.selectbox("Status", ["Received","Pending","Partial"])
            notes = st.text_area("Notes")
            if st.form_submit_button("Add") and amt > 0:
                cid = ch.split(" - ")[0] if ch != "-- Select --" else None
                conn = get_conn()
                conn.execute('''INSERT INTO va_commissions (date,client_id,service_type,description,commission_amount,currency,status,notes)
                                VALUES (?,?,?,?,?,?,?,?)''', (str(d), cid, stype, desc, amt, curr, status, notes))
                conn.commit()
                conn.close()
                st.success("Added!")
                st.rerun()
    with tab3:
        conn = get_conn()
        lst = pd.read_sql("SELECT id, date, service_type, commission_amount FROM va_commissions ORDER BY date DESC", conn)
        conn.close()
        if not lst.empty:
            sel = st.selectbox("Select", [f"{r['id']} | {r['date']} | {r['service_type']} | ${r['commission_amount']}" for _, r in lst.iterrows()])
            vid = int(sel.split(" | ")[0])
            conn = get_conn()
            r = pd.read_sql("SELECT * FROM va_commissions WHERE id=?", conn, params=(vid,)).iloc[0]
            conn.close()
            with st.form("edit_va"):
                amt = st.number_input("Amount", value=float(r['commission_amount']))
                status = st.selectbox("Status", ["Received","Pending","Partial"])
                desc = st.text_input("Description", value=r['description'] or "")
                notes = st.text_area("Notes", value=r['notes'] or "")
                c1, c2 = st.columns(2)
                with c1:
                    if st.form_submit_button("Update"):
                        conn = get_conn()
                        conn.execute("UPDATE va_commissions SET commission_amount=?,status=?,description=?,notes=? WHERE id=?",
                                     (amt, status, desc, notes, vid))
                        conn.commit()
                        conn.close()
                        st.success("Updated!")
                        st.rerun()
                with c2:
                    if st.form_submit_button("Delete"):
                        conn = get_conn()
                        conn.execute("DELETE FROM va_commissions WHERE id=?", (vid,))
                        conn.commit()
                        conn.close()
                        st.success("Deleted!")
                        st.rerun()

# ========== SALARIES ==========
elif menu == "Salaries":
    st.title("Salaries")
    tab1, tab2, tab3 = st.tabs(["View", "Add", "Edit / Delete"])
    with tab1:
        conn = get_conn()
        df = pd.read_sql("SELECT * FROM salaries ORDER BY date_paid DESC", conn)
        conn.close()
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.metric("Total Paid", f"${df['amount'].sum():,.2f}")
        else:
            st.info("No records.")
    with tab2:
        with st.form("add_sal"):
            name = st.text_input("Employee Name *")
            pos = st.text_input("Position")
            amt = st.number_input("Amount *", 0.0)
            mon = st.text_input("Month")
            dp = st.date_input("Date Paid", value=date.today())
            notes = st.text_area("Notes")
            if st.form_submit_button("Add") and name and amt:
                conn = get_conn()
                conn.execute("INSERT INTO salaries (employee_name,position,amount,month,date_paid,notes) VALUES (?,?,?,?,?,?)",
                             (name, pos, amt, mon, str(dp), notes))
                conn.commit()
                conn.close()
                st.success("Added!")
                st.rerun()
    with tab3:
        conn = get_conn()
        lst = pd.read_sql("SELECT id, employee_name, amount FROM salaries", conn)
        conn.close()
        if not lst.empty:
            sel = st.selectbox("Select", [f"{r['id']} | {r['employee_name']} | ${r['amount']}" for _, r in lst.iterrows()])
            sid = int(sel.split(" | ")[0])
            conn = get_conn()
            r = pd.read_sql("SELECT * FROM salaries WHERE id=?", conn, params=(sid,)).iloc[0]
            conn.close()
            with st.form("edit_sal"):
                name = st.text_input("Name", value=r['employee_name'])
                pos = st.text_input("Position", value=r['position'] or "")
                amt = st.number_input("Amount", value=float(r['amount']))
                mon = st.text_input("Month", value=r['month'] or "")
                notes = st.text_area("Notes", value=r['notes'] or "")
                c1, c2 = st.columns(2)
                with c1:
                    if st.form_submit_button("Update"):
                        conn = get_conn()
                        conn.execute("UPDATE salaries SET employee_name=?,position=?,amount=?,month=?,notes=? WHERE id=?",
                                     (name, pos, amt, mon, notes, sid))
                        conn.commit()
                        conn.close()
                        st.success("Updated!")
                        st.rerun()
                with c2:
                    if st.form_submit_button("Delete"):
                        conn = get_conn()
                        conn.execute("DELETE FROM salaries WHERE id=?", (sid,))
                        conn.commit()
                        conn.close()
                        st.success("Deleted!")
                        st.rerun()

# ========== COMPANY EXPENSES ==========
elif menu == "Company Expenses":
    st.title("Company Expenses")
    tab1, tab2, tab3 = st.tabs(["View", "Add", "Edit / Delete"])
    with tab1:
        conn = get_conn()
        df = pd.read_sql("SELECT * FROM company_expenses ORDER BY date DESC", conn)
        conn.close()
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.metric("Total", f"${df['amount'].sum():,.2f}")
        else:
            st.info("No records.")
    with tab2:
        with st.form("add_exp"):
            d = st.date_input("Date", value=date.today())
            cat = st.selectbox("Category", ["Rent","Utilities","Office Supplies","Marketing","Travel","Other"])
            desc = st.text_input("Description *")
            amt = st.number_input("Amount *", 0.0)
            notes = st.text_area("Notes")
            if st.form_submit_button("Add") and desc and amt:
                conn = get_conn()
                conn.execute("INSERT INTO company_expenses (date,category,description,amount,notes) VALUES (?,?,?,?,?)",
                             (str(d), cat, desc, amt, notes))
                conn.commit()
                conn.close()
                st.success("Added!")
                st.rerun()
    with tab3:
        conn = get_conn()
        lst = pd.read_sql("SELECT id, date, category, amount FROM company_expenses", conn)
        conn.close()
        if not lst.empty:
            sel = st.selectbox("Select", [f"{r['id']} | {r['date']} | {r['category']} | ${r['amount']}" for _, r in lst.iterrows()])
            eid = int(sel.split(" | ")[0])
            conn = get_conn()
            r = pd.read_sql("SELECT * FROM company_expenses WHERE id=?", conn, params=(eid,)).iloc[0]
            conn.close()
            with st.form("edit_exp"):
                cat = st.selectbox("Category", ["Rent","Utilities","Office Supplies","Marketing","Travel","Other"])
                desc = st.text_input("Description", value=r['description'] or "")
                amt = st.number_input("Amount", value=float(r['amount']))
                notes = st.text_area("Notes", value=r['notes'] or "")
                c1, c2 = st.columns(2)
                with c1:
                    if st.form_submit_button("Update"):
                        conn = get_conn()
                        conn.execute("UPDATE company_expenses SET category=?,description=?,amount=?,notes=? WHERE id=?",
                                     (cat, desc, amt, notes, eid))
                        conn.commit()
                        conn.close()
                        st.success("Updated!")
                        st.rerun()
                with c2:
                    if st.form_submit_button("Delete"):
                        conn = get_conn()
                        conn.execute("DELETE FROM company_expenses WHERE id=?", (eid,))
                        conn.commit()
                        conn.close()
                        st.success("Deleted!")
                        st.rerun()

# ========== REPORTS ==========
elif menu == "Reports & Export":
    st.title("Reports & Export")
    conn = get_conn()
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.read_sql("SELECT * FROM clients", conn).to_excel(w, index=False, sheet_name="Clients")
        pd.read_sql("SELECT * FROM transactions", conn).to_excel(w, index=False, sheet_name="Transactions")
        pd.read_sql("SELECT * FROM invoice_products", conn).to_excel(w, index=False, sheet_name="Invoice_Products")
        pd.read_sql("SELECT * FROM products_catalog", conn).to_excel(w, index=False, sheet_name="Products_Catalog")
        pd.read_sql("SELECT * FROM va_commissions", conn).to_excel(w, index=False, sheet_name="VA_Commissions")
        pd.read_sql("SELECT * FROM salaries", conn).to_excel(w, index=False, sheet_name="Salaries")
        pd.read_sql("SELECT * FROM company_expenses", conn).to_excel(w, index=False, sheet_name="Company_Expenses")
    conn.close()
    st.download_button("Download Full Excel Report", buf.getvalue(), "ChinaWalaGlobal_Report.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.success("All data included in the report.")

    st.markdown("---")
    st.subheader("Reset Transactions (Keep Clients)")
    st.warning("This will delete ALL transactions, products in invoices, VA commissions, salaries, and company expenses. Clients will be kept.")
    reset_confirm = st.checkbox("I understand this cannot be undone")
    if st.button("Reset All Transactions & Records") and reset_confirm:
        conn = get_conn()
        conn.execute("DELETE FROM invoice_products")
        conn.execute("DELETE FROM transactions")
        conn.execute("DELETE FROM va_commissions")
        conn.execute("DELETE FROM salaries")
        conn.execute("DELETE FROM company_expenses")
        conn.commit()
        conn.close()
        st.success("All transaction records have been cleared. Clients are still saved.")
        st.rerun()
    elif st.button("Reset All Transactions & Records") and not reset_confirm:
        st.warning("Please check the confirmation box first.")

st.sidebar.caption("ChinaWalaGlobal • Full Tracker")
