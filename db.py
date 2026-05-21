import os

import psycopg2
from dotenv import load_dotenv


load_dotenv()


def get_conn():
    database_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ipl_tracker")
    return psycopg2.connect(database_url)
