import psycopg2
import os
from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).parent / 'passwor.env'
load_dotenv(env_path)


class CustomerManagement:
    def __init__(self):
        self.conn = psycopg2.connect(
            database=os.getenv('DB_NAME', 'customer_management'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD'),
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', '5432'))
        )
        self.cur = self.conn.cursor()

    def create_tables(self):
        """Создание структуры БД"""
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS clients(
                id SERIAL PRIMARY KEY,
                first_name VARCHAR(60) NOT NULL,
                last_name VARCHAR(60) NOT NULL,
                email VARCHAR(60) UNIQUE
            );
        """)

        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS phones(
                id SERIAL PRIMARY KEY,
                client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
                phone VARCHAR(40)
            );
        """)

        self.conn.commit()

    def add_client(self, first_name, last_name, email):
        """Добавление нового клиента"""
        query = """
            INSERT INTO clients (first_name, last_name, email)
            VALUES (%s, %s, %s)
            RETURNING id;
        """
        self.cur.execute(query, (first_name, last_name, email))
        client_id = self.cur.fetchone()[0]
        self.conn.commit()
        return client_id

    def add_phone(self, client_id, phone):
        """Добавление телефона для существующего клиента"""
        query = """
            INSERT INTO phones (client_id, phone)
            VALUES (%s, %s)
            RETURNING id;
        """
        self.cur.execute(query, (client_id, phone))
        phone_id = self.cur.fetchone()[0]
        self.conn.commit()
        return phone_id

    def delete_phone(self, client_id, phone):
        """Удаление телефона"""
        query = """
            DELETE FROM phones
            WHERE client_id = %s AND phone = %s;
        """
        self.cur.execute(query, (client_id, phone))
        self.conn.commit()
        return self.cur.rowcount

    def delete_client(self, client_id):
        """Удаление клиента"""
        query = """
            DELETE FROM clients
            WHERE id = %s;
        """
        self.cur.execute(query, (client_id,))
        self.conn.commit()
        return self.cur.rowcount

    def find_client(self, first_name=None, last_name=None, email=None, phone=None):
        """Поиск клиента"""
        query = """
            SELECT DISTINCT c.id, c.first_name, c.last_name, c.email
            FROM clients c
            LEFT JOIN phones p ON c.id = p.client_id
            WHERE (%s IS NULL OR c.first_name = %s)
              AND (%s IS NULL OR c.last_name = %s)
              AND (%s IS NULL OR c.email = %s)
              AND (%s IS NULL OR p.phone = %s)
        """
        params = (
            first_name, first_name,
            last_name, last_name,
            email, email,
            phone, phone
        )
        self.cur.execute(query, params)
        return self.cur.fetchall()

    def close(self):
        self.cur.close()
        self.conn.close()

if __name__ == '__main__':
    cm = CustomerManagement()
    cm.create_tables()

    # Очистка перед тестом
    cm.cur.execute("DELETE FROM phones;")
    cm.cur.execute("DELETE FROM clients;")
    cm.conn.commit()

    client_id = cm.add_client("Иван", "Иванов", ".com")
    print(f"Добавлен клиент с ID: {client_id}")

    cm.add_phone(client_id, "+79999999999")

    results = cm.find_client(email=".com")
    print(f"Найдено клиентов: {results}")

    cm.close()