import psycopg2
from config import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT


class DBManager:
    """Класс для управления базой данных вакансий"""

    def __init__(self):
        self.conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        self.cur = self.conn.cursor()

    def __del__(self):
        """Закрытие соединения при удалении объекта"""
        if hasattr(self, 'cur'):
            self.cur.close()
        if hasattr(self, 'conn'):
            self.conn.close()

    def get_companies_and_vacancies_count(self):
        """
        Получает список всех компаний и количество вакансий у каждой компании

        Returns:
            list: Список кортежей (название_компании, количество_вакансий)
        """
        try:
            self.cur.execute("""
                SELECT e.company_name, COUNT(v.vacancy_id) as vacancy_count
                FROM employers e
                LEFT JOIN vacancies v ON e.employer_id = v.employer_id
                GROUP BY e.company_name
                ORDER BY vacancy_count DESC
            """)
            return self.cur.fetchall()
        except psycopg2.Error as e:
            print(f"Ошибка при получении данных: {e}")
            return []

    def get_all_vacancies(self):
        """
        Получает список всех вакансий с указанием названия компании,
        названия вакансии, зарплаты и ссылки на вакансию

        Returns:
            list: Список кортежей с информацией о вакансиях
        """
        try:
            self.cur.execute("""
                SELECT 
                    e.company_name,
                    v.vacancy_name,
                    COALESCE(v.salary_from, 0) as salary_from,
                    COALESCE(v.salary_to, 0) as salary_to,
                    v.salary_currency,
                    v.vacancy_url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                ORDER BY e.company_name, (COALESCE(v.salary_from, 0) + COALESCE(v.salary_to, 0)) / 2 DESC
            """)
            return self.cur.fetchall()
        except psycopg2.Error as e:
            print(f"Ошибка при получении данных: {e}")
            return []

    def get_avg_salary(self):
        """
        Получает среднюю зарплату по вакансиям

        Returns:
            float: Средняя зарплата
        """
        try:
            self.cur.execute("""
                SELECT AVG((COALESCE(salary_from, 0) + COALESCE(salary_to, 0)) / 2) as avg_salary
                FROM vacancies 
                WHERE salary_from IS NOT NULL OR salary_to IS NOT NULL
            """)
            result = self.cur.fetchone()
            return round(result[0]) if result[0] else 0
        except psycopg2.Error as e:
            print(f"Ошибка при получении данных: {e}")
            return 0

    def get_vacancies_with_higher_salary(self):
        """
        Получает список всех вакансий, у которых зарплата выше средней по всем вакансиям

        Returns:
            list: Список вакансий с зарплатой выше средней
        """
        try:
            avg_salary = self.get_avg_salary()
            self.cur.execute("""
                SELECT 
                    e.company_name,
                    v.vacancy_name,
                    COALESCE(v.salary_from, 0) as salary_from,
                    COALESCE(v.salary_to, 0) as salary_to,
                    v.salary_currency,
                    v.vacancy_url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                WHERE (COALESCE(v.salary_from, 0) + COALESCE(v.salary_to, 0)) / 2 > %s
                ORDER BY (COALESCE(v.salary_from, 0) + COALESCE(v.salary_to, 0)) / 2 DESC
            """, (avg_salary,))
            return self.cur.fetchall()
        except psycopg2.Error as e:
            print(f"Ошибка при получении данных: {e}")
            return []

    def get_vacancies_with_keyword(self, keyword):
        """
        Получает список всех вакансий, в названии которых содержатся переданные слова

        Args:
            keyword (str): Ключевое слово для поиска

        Returns:
            list: Список вакансий, содержащих ключевое слово
        """
        try:
            self.cur.execute("""
                SELECT 
                    e.company_name,
                    v.vacancy_name,
                    COALESCE(v.salary_from, 0) as salary_from,
                    COALESCE(v.salary_to, 0) as salary_to,
                    v.salary_currency,
                    v.vacancy_url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                WHERE LOWER(v.vacancy_name) LIKE LOWER(%s)
                ORDER BY e.company_name, (COALESCE(v.salary_from, 0) + COALESCE(v.salary_to, 0)) / 2 DESC
            """, (f'%{keyword}%',))
            return self.cur.fetchall()
        except psycopg2.Error as e:
            print(f"Ошибка при получении данных: {e}")
            return []

    def insert_employer_data(self, company_data):
        """Вставка данных о компании в базу данных"""
        try:
            self.cur.execute("""
                INSERT INTO employers (company_id, company_name, description, website, vacancies_url)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (company_id) DO UPDATE SET
                    company_name = EXCLUDED.company_name,
                    description = EXCLUDED.description,
                    website = EXCLUDED.website,
                    vacancies_url = EXCLUDED.vacancies_url
                RETURNING employer_id
            """, (
                company_data['company_id'],
                company_data['company_name'],
                company_data['description'][:1000] if company_data['description'] else None,
                company_data['website'],
                company_data['vacancies_url']
            ))

            employer_id = self.cur.fetchone()[0]
            self.conn.commit()
            return employer_id

        except psycopg2.Error as e:
            self.conn.rollback()
            print(f"Ошибка при вставке данных компании: {e}")
            return None

    def insert_vacancy_data(self, vacancy_data, employer_id):
        """Вставка данных о вакансии в базу данных"""
        try:
            salary = vacancy_data.get('salary')
            salary_from = salary.get('from') if salary else None
            salary_to = salary.get('to') if salary else None
            salary_currency = salary.get('currency') if salary else None

            self.cur.execute("""
                INSERT INTO vacancies (employer_id, vacancy_name, salary_from, salary_to, 
                                    salary_currency, vacancy_url, experience, employment)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (vacancy_url) DO UPDATE SET
                    vacancy_name = EXCLUDED.vacancy_name,
                    salary_from = EXCLUDED.salary_from,
                    salary_to = EXCLUDED.salary_to,
                    salary_currency = EXCLUDED.salary_currency,
                    experience = EXCLUDED.experience,
                    employment = EXCLUDED.employment
            """, (
                employer_id,
                vacancy_data['name'],
                salary_from,
                salary_to,
                salary_currency,
                vacancy_data['alternate_url'],
                vacancy_data['experience']['name'] if vacancy_data.get('experience') else None,
                vacancy_data['employment']['name'] if vacancy_data.get('employment') else None
            ))

        except psycopg2.Error as e:
            print(f"Ошибка при вставке вакансии: {e}")