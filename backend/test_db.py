from database import get_connection

conn = get_connection()

if conn:

    print(
        "Connexion PostgreSQL réussie"
    )

    conn.close()

else:

    print(
        "Connexion échouée"
    )