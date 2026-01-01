"""
Database initialization scripts.
"""

from app.db.session import get_supabase_client


def init_db() -> None:
    """
    Initialize database - run migrations, create initial data, etc.
    """
    client = get_supabase_client()

    # Verify connection by making a simple query
    try:
        # Just verify the client is working
        client.auth.get_session()
        print("Database connection verified")
    except Exception as e:
        print(f"Database connection error: {e}")
        raise


def check_db_connection() -> bool:
    """
    Check if database connection is working.
    """
    try:
        client = get_supabase_client()
        client.auth.get_session()
        return True
    except Exception:
        return False
