import psycopg2
from config import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT


class Database:
    """Класс для работы с базой данных PostgreSQL"""

    def __init__(self):
        self.conn = None
        self.cur = None

    def connect(self, dbname=DB_NAME):
        """Подключение к базе данных"""
        try:
            self.conn = psycopg2.connect(
                dbname=dbname,
                user=DB_USER,
                password=DB_PASSWORD,
                host=DB_HOST,
                port=DB_PORT
            )
            self.cur = self.conn.cursor()
            print("Успешное подключение к базе данных")
        except Exception as e:
            print(f"Ошибка подключения к базе данных: {e}")

    def create_database(self):
        """Создание базы данных"""
        try:
            # Подключаемся к базе данных postgres по умолчанию
            self.connect("postgres")
            self.conn.autocommit = True

            # Создаем базу данных, если она не существует
            self.cur.execute(f"CREATE DATABASE {DB_NAME}")
            print(f"База данных {DB_NAME} создана успешно")

            self.cur.close()
            self.conn.close()

            # Подключаемся к созданной базе данных
            self.connect()

        except psycopg2.Error as e:
            print(f"Ошибка при создании базы данных: {e}")

    def create_tables(self):
        """Создание таблиц в базе данных"""
        try:
            # Таблица компаний
            self.cur.execute("""
                CREATE TABLE IF NOT EXISTS employers (
                    employer_id SERIAL PRIMARY KEY,
                    company_id INTEGER UNIQUE NOT NULL,
                    company_name VARCHAR(255) NOT NULL,
                    description TEXT,
                    website VARCHAR(255),
                    vacancies_url VARCHAR(255)
                )
            """)

            # Таблица вакансий
            self.cur.execute("""
                CREATE TABLE IF NOT EXISTS vacancies (
                    vacancy_id SERIAL PRIMARY KEY,
                    employer_id INTEGER REFERENCES employers(employer_id) ON DELETE CASCADE,
                    vacancy_name VARCHAR(255) NOT NULL,
                    salary_from INTEGER,
                    salary_to INTEGER,
                    salary_currency VARCHAR(10),
                    vacancy_url VARCHAR(255) UNIQUE NOT NULL,
                    experience VARCHAR(100),
                    employment VARCHAR(100)
                )
            """)

            self.conn.commit()
            print("Таблицы созданы успешно")

        except psycopg2.Error as e:
            print(f"Ошибка при создании таблиц: {e}")

    def close_connection(self):
        """Закрытие соединения с базой данных"""
        if self.cur:
            self.cur.close()
        if self.conn:
            self.conn.close()