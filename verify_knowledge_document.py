
from sqlalchemy import text

# Import the existing database engine from our project.
from app.core.database import engine


# Reuse the application's database connection.
with engine.connect() as conn:

    # Check whether file_size exists and whether NULL is allowed.
    result = conn.execute(
        text("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'knowledge_documents'
              AND column_name = 'file_size'
        """)
    )

    # Display the verification result.
    print("Database column verification:")
    print(result.fetchall())
