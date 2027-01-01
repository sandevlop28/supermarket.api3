# Market Lane • single-store demo

FastAPI / MySQL / React. This is a local INR demo. Cash and UPI record the operator's choice only. Verify payment separately. No tax filing, refunds or bank integration.

## Run on the configured Windows machine

Start MySQL. In PowerShell, from backend, run:

    .\.venv\Scripts\python.exe -m scripts.prepare_demo
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload

The first command prompts privately for a new admin password only when the account is missing. It loads the ten categories and inserts 12 starter products only if the entire catalogue is empty. If FastAPI is already listening on 8000 skip the second command.

In a second terminal from frontend:

    npm.cmd run dev

Open http://localhost:5173 and sign in as admin. The JWT is kept in memory. Refresh requires signing in again. Sign out revokes existing tokens for this admin.

## Fresh clone

Use Python 3.12, Node 24+ and MySQL 8. Create separate utf8mb4 databases supermarket_demo and supermarket_demo_test. Use credentials restricted to those demo schemas. In backend create .venv and install requirements.txt with pip. Copy .env.example to .env, substitute URL-encoded passwords and a unique JWT signing secret generated with secrets.token_urlsafe(48). Never commit .env. Run .\.venv\Scripts\alembic.exe upgrade head, then the startup commands above. In frontend run npm.cmd ci before starting Vite.

## Demo walkthrough

1. Products → Add product. Use a unique barcode. Change price or active status through Edit.
2. Inventory → Add stock. Check the low-stock filter. Stock at or below minimum is flagged.
3. POS billing → search 10001 and add two milk packs. Select cash or UPI. Confirm payment before pressing Complete sale.
4. Print the receipt or save to PDF. Sales history opens the same receipt without deducting stock again. Filter by date in India time.
5. Dashboard shows the last seven store days. If a checkout response is interrupted, use Recover bill and Retry same checkout in the same tab before starting another sale. The request key is reused.

## Checks

From frontend run npm.cmd run lint and npm.cmd run build. From backend run:

    .\.venv\Scripts\python.exe -m pytest -q
    .\.venv\Scripts\python.exe -m tests.browser_demo

Tests require a dedicated disposable supermarket_demo_test schema. The browser check uses local Edge and ports 18361 and 15361. It creates isolated test data and rolls it back. Do not run the test suite against customer data.
