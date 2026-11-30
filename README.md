# ChinaWalaGlobal Payment Tracker v2

A database software to track clients, payments, expenses, and profits for ChinaWalaGlobal.

## Features
- Client management (add, edit, delete)
- Transaction tracking with automatic profit calculation
- Support for **USD** and **PKR**
- Generate **PDF Invoices**
- Dashboard with key metrics and charts
- Separate tracking for supplier payments, domestic & international shipping
- Export reports to Excel or CSV
- All data stored locally in SQLite (`chinawalaglobal.db`)

## How to Run

### Step 1: Install requirements (one time)
```bash
pip install -r requirements.txt
```

### Step 2: Run the application
```bash
streamlit run app.py
```

Or double-click `start_app.bat` on Windows.

The app opens in your browser at http://localhost:8501

## Notes
- Data stays on your computer.
- Back up the `chinawalaglobal.db` file regularly.
- You can generate professional PDF invoices directly from any transaction.
