import requests
import time
from config import COMPANIES


class HHAPI:
    """Класс для работы с API HeadHunter"""

    def __init__(self):
        self.base_url = "https://api.hh.ru/"

    def get_employer_data(self, company_id):
        """Получение данных о компании по ID"""
        try:
            url = f"{self.base_url}employers/{company_id}"
            response = requests.get(url)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Ошибка при получении данных о компании {company_id}: {e}")
            return None

    def get_vacancies_data(self, company_id):
        """Получение вакансий компании по ID"""
        try:
            vacancies = []
            page = 0
            pages = 1

            while page < pages:
                url = f"{self.base_url}vacancies"
                params = {
                    'employer_id': company_id,
                    'page': page,
                    'per_page': 100
                }

                response = requests.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                vacancies.extend(data.get('items', []))
                pages = data.get('pages', 1)
                page += 1

                # Задержка для соблюдения лимитов API
                time.sleep(0.1)

            return vacancies
        except requests.RequestException as e:
            print(f"Ошибка при получении вакансий компании {company_id}: {e}")
            return []

    def get_all_data(self):
        """Получение данных обо всех компаниях и их вакансиях"""
        companies_data = []

        for company in COMPANIES:
            print(f"Получаем данные для компании: {company['name']}")

            employer_data = self.get_employer_data(company['id'])
            if employer_data:
                vacancies_data = self.get_vacancies_data(company['id'])

                company_info = {
                    'company_id': int(company['id']),
                    'company_name': employer_data.get('name', ''),
                    'description': employer_data.get('description', ''),
                    'website': employer_data.get('site_url', ''),
                    'vacancies_url': employer_data.get('alternate_url', ''),
                    'vacancies': vacancies_data
                }

                companies_data.append(company_info)

            time.sleep(0.5)  # Задержка между запросами к разным компаниям

        return companies_data