from database import Database
from api import HHAPI
from db_manager import DBManager


def main() -> None:
    """Основная функция программы"""
    print("=== Система анализа вакансий с hh.ru ===\n")

    # Инициализация базы данных
    db = Database()
    db.create_database()
    db.create_tables()

    # Получение данных с API
    print("Получаем данные с hh.ru...")
    api = HHAPI()
    companies_data = api.get_all_data()

    # Заполнение базы данных
    print("\nЗаполняем базу данных...")
    db_manager = DBManager()

    total_vacancies = 0
    for company in companies_data:
        employer_id = db_manager.insert_employer_data(company)
        if employer_id:
            vacancies_count = 0
            for vacancy in company['vacancies']:
                db_manager.insert_vacancy_data(vacancy, employer_id)
                vacancies_count += 1

            total_vacancies += vacancies_count
            print(f"Добавлено {vacancies_count} вакансий для компании {company['company_name']}")

    print(f"\nВсего добавлено {total_vacancies} вакансий")

    # Закрытие соединения с основной БД
    db.close_connection()

    # Работа с пользователем
    user_interface(db_manager)


def user_interface(db_manager):
    """Интерфейс взаимодействия с пользователем"""
    while True:
        print("\n" + "=" * 50)
        print("Меню:")
        print("1. Список компаний и количество вакансий")
        print("2. Список всех вакансий")
        print("3. Средняя зарплата по вакансиям")
        print("4. Вакансии с зарплатой выше средней")
        print("5. Поиск вакансий по ключевому слову")
        print("0. Выход")
        print("=" * 50)

        choice = input("Выберите пункт меню: ").strip()

        if choice == "1":
            show_companies_and_vacancies(db_manager)
        elif choice == "2":
            show_all_vacancies(db_manager)
        elif choice == "3":
            show_avg_salary(db_manager)
        elif choice == "4":
            show_higher_salary_vacancies(db_manager)
        elif choice == "5":
            search_vacancies(db_manager)
        elif choice == "0":
            print("До свидания!")
            break
        else:
            print("Неверный выбор. Попробуйте снова.")


def show_companies_and_vacancies(db_manager):
    """Показать компании и количество вакансий"""
    print("\n--- Компании и количество вакансий ---")
    companies = db_manager.get_companies_and_vacancies_count()

    for company, count in companies:
        print(f"{company}: {count} вакансий")


def show_all_vacancies(db_manager):
    """Показать все вакансии"""
    print("\n--- Все вакансии ---")
    vacancies = db_manager.get_all_vacancies()

    for company, name, salary_from, salary_to, currency, url in vacancies:
        salary_info = format_salary(salary_from, salary_to, currency)
        print(f"Компания: {company}")
        print(f"Вакансия: {name}")
        print(f"Зарплата: {salary_info}")
        print(f"Ссылка: {url}")
        print("-" * 50)


def show_avg_salary(db_manager):
    """Показать среднюю зарплату"""
    print("\n--- Средняя зарплата ---")
    avg_salary = db_manager.get_avg_salary()
    print(f"Средняя зарплата по всем вакансиям: {avg_salary:,} руб.")


def show_higher_salary_vacancies(db_manager):
    """Показать вакансии с зарплатой выше средней"""
    print("\n--- Вакансии с зарплатой выше средней ---")
    vacancies = db_manager.get_vacancies_with_higher_salary()

    if not vacancies:
        print("Вакансий с зарплатой выше средней не найдено")
        return

    for company, name, salary_from, salary_to, currency, url in vacancies:
        salary_info = format_salary(salary_from, salary_to, currency)
        print(f"Компания: {company}")
        print(f"Вакансия: {name}")
        print(f"Зарплата: {salary_info}")
        print(f"Ссылка: {url}")
        print("-" * 50)


def search_vacancies(db_manager):
    """Поиск вакансий по ключевому слову"""
    keyword = input("\nВведите ключевое слово для поиска: ").strip()
    if not keyword:
        print("Ключевое слово не может быть пустым")
        return

    print(f"\n--- Результаты поиска по '{keyword}' ---")
    vacancies = db_manager.get_vacancies_with_keyword(keyword)

    if not vacancies:
        print(f"Вакансии по запросу '{keyword}' не найдены")
        return

    for company, name, salary_from, salary_to, currency, url in vacancies:
        salary_info = format_salary(salary_from, salary_to, currency)
        print(f"Компания: {company}")
        print(f"Вакансия: {name}")
        print(f"Зарплата: {salary_info}")
        print(f"Ссылка: {url}")
        print("-" * 50)


def format_salary(salary_from, salary_to, currency):
    """Форматирование информации о зарплате"""
    if salary_from and salary_to:
        return f"{salary_from:,} - {salary_to:,} {currency}"
    elif salary_from:
        return f"от {salary_from:,} {currency}"
    elif salary_to:
        return f"до {salary_to:,} {currency}"
    else:
        return "не указана"

