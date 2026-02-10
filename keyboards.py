from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def main_menu():
    """
    Главное меню
    """
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 Теория")],
            [KeyboardButton(text="📝 Тест")],
            [KeyboardButton(text="💡 Идея для бизнеса")],
            [KeyboardButton(text="📊 Расчёт эластичности")],
            [KeyboardButton(text="💰 Расчёт прибыли")],
            [KeyboardButton(text="📝 Советы")]
        ],
        resize_keyboard=True
    )
    return kb


def theory_menu():
    """
    Меню выбора блока теории
    """
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Блок 1"), KeyboardButton(text="Блок 2")],
            [KeyboardButton(text="Блок 3"), KeyboardButton(text="Блок 4")],
            [KeyboardButton(text="Блок 5"), KeyboardButton(text="Блок 6")],
            [KeyboardButton(text="⬅️ Главное меню")]
        ],
        resize_keyboard=True
    )
    return kb


def test_menu():
    """
    Меню тестов (чтобы не конфликтовало с теорией)
    """
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Тест 1"), KeyboardButton(text="Тест 2")],
            [KeyboardButton(text="Тест 3"), KeyboardButton(text="Тест 4")],
            [KeyboardButton(text="Тест 5"), KeyboardButton(text="Тест 6")],
            [KeyboardButton(text="⬅️ Главное меню")]
        ],
        resize_keyboard=True
    )
    return kb


def make_question_keyboard(options):
    """
    Клавиатура для ответов на тестовые вопросы
    """
    rows = [[KeyboardButton(text=o)] for o in options]
    rows.append([KeyboardButton(text="⬅️ Главное меню")])

    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True
    )
