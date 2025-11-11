from collections import UserDict
from datetime import datetime, timedelta
from typing import Callable, Any
# 1. Імпортуємо модуль pickle
import pickle 
import os # Додамо os для перевірки шляху, якщо потрібно, але можна і без нього

# -----------------------------------------------------------------
"""СУТНОСТІ"""
# -----------------------------------------------------------------

class Field:
    def __init__(self, value):
        # Використовуємо self._value для зберігання внутрішнього значення
        self._value = value 

    def __str__(self):
        return str(self._value)
    
    @property
    def value(self):
        return self._value
    
    @value.setter
    def value(self, new_value):
        self._value = new_value

class Name(Field):
    pass

class Phone(Field):
    def __init__(self, value):
        # Валідація виконується при створенні об'єкта
        super().__init__(self._validate_phone(value))

    @staticmethod
    def _validate_phone(phone: str) -> str:
        # Видаляємо всі символи, крім цифр, для більш гнучкої валідації
        cleaned_phone = ''.join(filter(str.isdigit, phone))
        
        if len(cleaned_phone) != 10 or not cleaned_phone.isdigit():
            raise ValueError("Номер телефону має містити рівно 10 цифр.")
        return cleaned_phone
    
    @Field.value.setter
    def value(self, new_value):
        # Перевизначаємо сеттер, щоб завжди викликати валідацію
        self._value = self._validate_phone(new_value)

class Birthday(Field):
    def __init__(self, value):
        date_obj = self._validate_birthday(value)
        super().__init__(date_obj)

    @staticmethod
    def _validate_birthday(date_str: str) -> datetime.date:
        try:
            date_obj = datetime.strptime(date_str, "%d.%m.%Y").date()
            return date_obj
        except ValueError:
            raise ValueError("Не дійсний формат дати. Повинен бути 'DD.MM.YYYY'.")

    def __str__(self):
        # Повертаємо дату у форматі DD.MM.YYYY
        return self._value.strftime("%d.%m.%Y")
    
    @Field.value.setter
    def value(self, new_date_str):
        self._value = self._validate_birthday(new_date_str)


class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones: list[Phone] = []
        self.birthday: Birthday | None = None

    def add_phone(self, phone: str):
        if phone in [p.value for p in self.phones]:
            print(f"Попередження: Телефон {phone} вже існує для {self.name}.")
            return
        phone_obj = Phone(phone) # Валідація тут
        self.phones.append(phone_obj)

    def remove_phone(self, phone: str):
        initial_count = len(self.phones)
        self.phones = [p for p in self.phones if p.value != phone]
        if len(self.phones) == initial_count:
            raise ValueError(f"Телефон {phone} не знайдено в контакті {self.name}.")

    def edit_phone(self, old_phone: str, new_phone: str):
        for phone_obj in self.phones:
            if phone_obj.value == old_phone:
                # Встановлюємо нове значення через сеттер Phone з валідацією
                phone_obj.value = new_phone 
                return
        raise ValueError(f"Старий номер телефону {old_phone} не знайдено для контакту {self.name}.")

    def find_phone(self, phone: str) -> Phone | None:
        for phone_obj in self.phones:
            if phone_obj.value == phone:
                return phone_obj
        return None

    def add_birthday(self, birthday: str):
        # Валідація відбувається всередині конструктора Birthday
        self.birthday = Birthday(birthday)

    def __str__(self):
        phone_strings = '; '.join(str(p) for p in self.phones)
        birthday_str = f", день народження: {self.birthday}" if self.birthday else ""
        return f"Імя контакту: {self.name.value}, телефон: {phone_strings}{birthday_str}"

class AddressBook(UserDict):
    def add_record(self, record: Record):
        self.data[record.name.value] = record
        
    def find(self, name: str) -> Record | None:
        # Забезпечуємо пошук за капіталізованим іменем
        return self.data.get(name.capitalize()) 
    
    def delete(self, name: str):
        capitalized_name = name.capitalize()
        if capitalized_name in self.data:
            del self.data[capitalized_name]
        else:
            raise KeyError(f"Контакт {capitalized_name} не знайдено в адресній книзі.")

    def get_upcoming_birthdays(self) -> str:
        today = datetime.now().date()
        # Визначаємо проміжок: від завтра (today + 1 day) до 7 днів включно
        next_week_start = today + timedelta(days=1)
        next_week_end = today + timedelta(days=7)

        upcoming_birthdays = {}
        
        for record in self.data.values():
            if record.birthday is None:
                continue

            birthday_date = record.birthday.value
            birthday_this_year = birthday_date.replace(year=today.year)

            # Переносимо на наступний рік, якщо ДН вже відбувся
            if birthday_this_year < today:
                birthday_this_year = birthday_date.replace(year=today.year + 1)

            # Перевірка, чи потрапляє ДН у проміжок [завтра, через 7 днів]
            if next_week_start <= birthday_this_year <= next_week_end:
                congratulation_date = birthday_this_year
                day_of_week = birthday_this_year.weekday()
                
                # Обробка вихідних (субота/неділя) - переносимо на понеділок
                if day_of_week >= 5: # 5: субота, 6: неділя
                    days_to_monday = 7 - day_of_week
                    congratulation_date = birthday_this_year + timedelta(days=days_to_monday)

                # Зберігаємо результат
                date_str = congratulation_date.strftime("%d.%m.%Y")
                if date_str not in upcoming_birthdays:
                    upcoming_birthdays[date_str] = []
                
                upcoming_birthdays[date_str].append(record.name.value)
        
        # 5. Форматуємо результат
        if not upcoming_birthdays:
            return "Жодного дня народження наступного тижня."

        result = "Майбутні дні народження:\n"
        sorted_dates = sorted(upcoming_birthdays.keys(), key=lambda x: datetime.strptime(x, "%d.%m.%Y"))
        
        for date_str in sorted_dates:
            names = ", ".join(upcoming_birthdays[date_str])
            # Форматуємо назву дня тижня
            day_name = datetime.strptime(date_str, '%d.%m.%Y').strftime('%A')
            result += f"🗓️ {date_str} ({day_name}): {names}\n"
            
        return result.strip()


# -----------------------------------------------------------------
"""ФУНКЦІЇ ЗБЕРЕЖЕННЯ/ЗАВАНТАЖЕННЯ (PICKLE)"""
# -----------------------------------------------------------------

def save_data(book: AddressBook, filename="addressbook.pkl"):
    try:
        with open(filename, "wb") as f:
            pickle.dump(book, f)
        # print(f"Дані успішно збережено у {filename}") # Можна додати для дебагу
    except Exception as e:
        print(f"Помилка при збереженні даних: {e}")

def load_data(filename="addressbook.pkl") -> AddressBook:
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        # print(f"Файл {filename} не знайдено. Створюю нову адресну книгу.") # Можна додати для дебагу
        return AddressBook()
    except Exception as e:
        print(f"Помилка при завантаженні даних, створюю нову книгу: {e}")
        return AddressBook()

# -----------------------------------------------------------------
"""ДЕКОРАТОР ТА ПАРСЕР"""
# -----------------------------------------------------------------

def input_error(func: Callable) -> Callable:
    def inner(*args, **kwargs) -> str:
        try:
            return func(*args, **kwargs)
        except (ValueError, IndexError, TypeError) as e:
            # Обробка для команд, де не вистачає аргументів або невірний формат
            
            # Якщо виникла помилка валідації телефону/дати народження
            if "Номер телефону має містити" in str(e) or "Не дійсний формат дати" in str(e) or "Старий номер телефону" in str(e):
                return str(e)
            
            # Специфічні повідомлення для команд з 2/3 аргументами
            command = func.__name__.replace('_', '-')
            
            if command == 'add-contact' or command == 'add-birthday':
                 return "Вкажіть ім'я і телефон/дату народження, будь ласка. (add [ім'я] [телефон] | add-birthday [ім'я] [DD.MM.YYYY])"
            elif command == 'change-contact':
                 return "Вкажіть ім'я, старий телефон і новий телефон, будь ласка. (change [ім'я] [старий телефон] [новий телефон])"
            elif command == 'show-phone' or command == 'show-birthday':
                return "Введіть ім'я користувача. (phone [ім'я] | show-birthday [ім'я])"
            
            return f"Помилка вводу: {e}"
        except KeyError as e:
            # Обробка, коли ім'я не знайдено
            # e.args[0] може бути 'Контакт {Name} не знайдено в адресній книзі.' або тільки ім'я
            name_to_report = e.args[0] if not isinstance(e.args[0], str) or "Контакт" in e.args[0] else f"'{e.args[0]}'"
            return f"Контакт {name_to_report} не знайдено."
        except Exception as e:
            # Загальна обробка непередбачених помилок
            return f"Сталася неочікувана помилка: {e}"
    return inner

def parse_input(user_input: str) -> tuple[str, list[str]]:
    try:
        # Розбиваємо ввід на команду та аргументи
        cmd, *args = user_input.split()
        cmd = cmd.strip().lower()
        return cmd, args
    except ValueError:
        return "", []

# -----------------------------------------------------------------
"""ФУНКЦІЇ-ОБРОБНИКИ КОМАНД (Handlers)"""
# -----------------------------------------------------------------

@input_error
def add_contact(args: list[str], book: AddressBook) -> str:
    if len(args) < 2:
        # Викликаємо помилку, яку обробить декоратор
        raise IndexError 
        
    name, phone, *_ = args
    name = name.capitalize()
    
    record = book.find(name)
    message = "Контакт оновлено. Додано новий телефон."
    
    if record is None:
        # Якщо запис не знайдено, створюємо новий
        record = Record(name)
        book.add_record(record)
        message = "Контакт додано."
        
    # Додаємо телефон. Валідація відбувається всередині Record.add_phone.
    record.add_phone(phone)
    return message


@input_error
def change_contact(args: list[str], book: AddressBook) -> str:
    # Очікуємо: [ім'я], [старий телефон], [новий телефон]
    if len(args) < 3:
        raise IndexError 

    name, old_phone, new_phone, *_ = args
    name = name.capitalize()
    
    record = book.find(name)
    if not record:
        raise KeyError(name) # Обробка: "Контакт не знайдено."
    
    # Використовуємо метод Record.edit_phone, який має внутрішню валідацію
    record.edit_phone(old_phone, new_phone)
    return f"Номер телефону {old_phone} для {name} успішно змінено на {new_phone}."

@input_error
def show_phone(args: list[str], book: AddressBook) -> str:
    if not args:
        raise IndexError
        
    name = args[0].capitalize()
    
    record = book.find(name)
    if not record:
        raise KeyError(name)
    
    return str(record) # Record.__str__ повертає ім'я, телефони та ДН


def show_all(book: AddressBook) -> str:
    if not book.data:
        return "Контакти відсутні."
    
    result = "Усі контакти:\n"
    # Для красивого виводу
    max_name_len = max((len(name) for name in book.data.keys()), default=0) 
    
    # Сортуємо за іменем
    sorted_records = sorted(book.data.values(), key=lambda r: r.name.value)
    
    for record in sorted_records:
        phone_strings = '; '.join(str(p) for p in record.phones)
        birthday_str = f" | ДН: {record.birthday}" if record.birthday else ""
        # Вирівнювання імені ліворуч (ljust)
        result += f"{record.name.value.ljust(max_name_len)} : {phone_strings}{birthday_str}\n"
        
    return result.strip()

@input_error
def add_birthday(args: list[str], book: AddressBook) -> str:
    if len(args) < 2:
        raise IndexError 
    
    name, date_str, *_ = args
    name = name.capitalize()
    
    record = book.find(name)
    if not record:
        raise KeyError(name) 
    
    # Використовуємо метод Record.add_birthday, який має валідацію
    record.add_birthday(date_str)
    return f"День народження {name} додано/оновлено."

@input_error
def show_birthday(args: list[str], book: AddressBook) -> str:
    if not args:
        raise IndexError
        
    name = args[0].capitalize()
    
    record = book.find(name)
    if not record:
        raise KeyError(name)
        
    if record.birthday:
        return f"День народження {name}: {record.birthday}"
    else:
        return f"Для контакту {name} день народження не вказано."

@input_error
def show_birthdays(args: list[str], book: AddressBook) -> str:
    # Аргументи args ігноруються
    return book.get_upcoming_birthdays()

# -----------------------------------------------------------------
"""ОСНОВНИЙ ЦИКЛ БОТА"""
# -----------------------------------------------------------------

def main():
    # 2. Завантажуємо адресну книгу при запуску
    book = load_data() 
    
    # Реєстрація команд та відповідних функцій-обробників
    handlers = {
        "hello": lambda args, book: "Чим я можу вам допомогти?",
        "add": add_contact,
        "change": change_contact,
        "phone": show_phone,
        "all": show_all,
        "add-birthday": add_birthday,
        "show-birthday": show_birthday,
        "birthdays": show_birthdays
    }
    
    print("Ласкаво просимо до бота помічника! (версія AddressBook Bot)")
    
    while True:
        user_input = input("Введіть команду: ").strip()
        command, args = parse_input(user_input)

        if command in ["закрити", "вихід"]:
            # 3. Зберігаємо дані перед виходом
            save_data(book) 
            print("До побаченя! Дані збережено.")
            break

        if command in handlers:
            # Передаємо аргументи та об'єкт AddressBook
            print(handlers[command](args, book))
        else:
            print("Недійсна команда.")

if __name__ == "__main__":
    main()
    
    