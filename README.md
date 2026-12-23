# Local Farmer Market Information System

A beginner-friendly Flask + SQLite project based on the supplied synopsis.

## Features
- Farmer and consumer registration/login
- Farmer dashboard to add and delete crop listings
- Crop name and location search
- Price sorting (lowest price first)
- Crop availability and direct farmer contact details
- SQLite database created automatically

## Run in VS Code
1. Install Python 3.10+.
2. Open this folder in VS Code.
3. In the terminal run:
   `python -m venv .venv`
4. Activate it:
   - Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`
5. Install packages: `pip install -r requirements.txt`
6. Start: `python app.py`
7. Open `http://127.0.0.1:5000`

## Test
1. Register a Farmer account.
2. Log in and add a crop with price, quantity and location.
3. Log out and register/login as a Consumer.
4. Search for the crop and location; open the listing to view farmer contact details.

The SQLite file `farmer_market.db` is created automatically on first run.
For a classroom demo, use sample data only. Before public deployment, change `app.secret_key`, disable debug mode, add stronger validation and privacy protections.
