# SmartRetail

Retail Management & Financial Intelligence System (Django)

SmartRetail is a local web app for managing retail operations: products, inventory, purchases, sales/POS, customers, suppliers, expenses, reports, and rule-based business insights.

## Quick start after cloning (Windows)
### Option A (recommended)
1. Double-click `Start-SmartRetail.bat`. On first run it automatically runs `setup.ps1` to create `.venv`, install dependencies, apply migrations, and load demo data.
2. Your browser opens at: http://127.0.0.1:8000/
3. Log in:
   - Username: `elissa`
   - Password: `SmartRetail@2026`
4. Go to **Profile > Change Password** immediately.

> If an older `.env` still contains `yourdomain.com` or a placeholder PostgreSQL URL, re-run `setup.ps1`; it will replace those placeholder values with safe local defaults automatically.

### Option B (manual)
```powershell
cd path\to\smart-retail
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_smartretail
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

## First-time setup on another Windows PC
1. Install Python 3.11+ (with pip).
2. Clone/copy this project folder.
3. Run `setup.ps1` (or double-click `Start-SmartRetail.bat` - it will auto-setup if needed).
4. Start the app with `Start-SmartRetail.bat`.

## What is included
- Dashboard (sales, gross/net profit, expenses, inventory value, low/out-of-stock, debts, trends)
- Product, category, supplier, customer management
- Inventory tracking (movements, adjustments, damage/expired/loss reasons)
- Box & piece support (smallest-unit stock, e.g. 1 box = 20 bottles)
- Purchases with draft/received workflow (stock increases only when received)
- POS/sales (cart, discount, tax config, cash/mobile money/bank/card/credit, electronic receipt view)
- Credit balances, payments, and sale returns (auditable reversal, stock restored)
- Expense management + categories
- Reports (sales, inventory, profit & loss, outstanding balances)
- Rule-based insights + restocking recommendations
- Notifications, audit logs, user roles/permissions, settings, backup download/record
- Demo data loaded by `seed_smartretail` (72 products, categories, suppliers, owner account)

## Roles
Owner, Manager, Cashier, Stock Manager, Accountant (permission-based access).

## Security (hardened)
- Django password hashing and password validators
- Role-based access control + login required
- Business-scoped data queries
- CSRF protection and secure session/cookie settings (production-ready via `.env`)
- Login brute-force throttling (5 failed attempts / 10 min lockout)
- Audit logs for important actions
- Upload size limits
- `.env` excluded from git; use `.env.example` for deployment config

### Production checklist
- Set `DEBUG=False`
- Set a strong unique `SECRET_KEY`
- Set real `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`
- Enable HTTPS and set secure cookie/SSL env vars to True
- Use PostgreSQL (`DATABASE_URL`)
- Run with a production server (not `runserver`), behind HTTPS
- Run `python manage.py collectstatic`
- Change the default password and create individual staff accounts

## Electronic records only
Receipts/documents are handled electronically in the system. No printer/scanner/hardware is required.
