import psycopg2
from psycopg2 import OperationalError

class CDatabase:

    def __init__(self, host, port, user, password, database=None):
        """Inicializace"""
        self.m_host = host
        self.m_port = port
        self.m_user = user
        self.m_password = password
        self.m_database = database
        self.m_connection = None
        self.m_cursor = None

    def connect_to_database(self):
        """Připojení k databázi"""
        try:
            self.m_connection = psycopg2.connect(
                host = self.m_host,
                port = self.m_port,
                user = self.m_user,
                password = self.m_password,
                database=self.m_database
            )
            self.m_cursor = self.m_connection.cursor()
            print("CDatabase: Úspěšně připojeno k databázi.") # Debug
        except OperationalError as e:
            print(f"CDatabase: Connection error: {e}") # Debug

    def is_connected(self):
        """Jsem připojen k databázi?"""
        return self.m_connection is not None and self.m_connection.closed == 0
    
    def reconnect(self):
        """Znovupřipojení k databázi"""
        print("CDatabase: Trying to reconnect to database..") # Debug
        self.close_db_connection()
        self.connect_to_database()

    def send_record_to_db(self, query, values):
        """Zápis do databáze"""
        try:
            if not self.is_connected():
                self.reconnect()
            
            self.m_cursor.execute(query, values)
            self.m_connection.commit()

            if "RETURNING" in query.upper():
                row = self.m_cursor.fetchone()
                return row[0] if row else None
            return None

        except (Exception, psycopg2.Error) as error:
            print(f"CDatabase class: Error: {error}") # Debug
            if self.m_connection:
                self.m_connection.rollback()
            self.reconnect()
            return None

    def fetch_record_from_db(self, query, values=None):
        """Načíst záznam"""
        try:
            if not self.is_connected():
                self.reconnect()
            
            if values:
                self.m_cursor.execute(query, values)
            else:
                self.m_cursor.execute(query)
            return self.m_cursor.fetchone()
        except (Exception, psycopg2.Error) as error:
            print(f"CDatabase class: Error fetching: {error}") # Debug
            if self.m_connection:
                self.m_connection.rollback()
            self.reconnect()
            return None

    def close_db_connection(self):
        """Zavřít připojení k databázi"""
        if self.m_cursor:
            self.m_cursor.close()
            self.m_cursor = None
        if self.m_connection:
            self.m_connection.close()
            self.m_connection = None