
from recommender.database.base import Base
from recommender.database.connection import engine
from recommender.database import models


def initialize_database():
    print("Connecting to PostgreSQL...")

    try:
        Base.metadata.create_all(bind=engine)
        print("Database tables created successfully!")

        print("\nCreated tables:")
        for table_name in Base.metadata.tables:
            print(f"- {table_name}")

    except Exception as error:
        print("Database initialization failed.")
        print(f"Error: {error}")
        raise


if __name__ == "__main__":
    initialize_database()
