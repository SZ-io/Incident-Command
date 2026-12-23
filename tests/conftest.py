import os

# Set before any app code runs, so tests never use DATABASE_URL from .env.
os.environ["DATABASE_URL"] = "sqlite://"
