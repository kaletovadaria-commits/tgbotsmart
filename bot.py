import asyncio
import os
import glob
import importlib
import logging
import re

from aiogram import Bot, Dispatcher, types

from config import TOKEN
from keyboards import main_menu, theory_menu, test_menu, make_question_keyboard
from db import init_db, add_user, save_test_result, save_idea

# Логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ===== ДИНАМИЧЕСКАЯ ЗАГРУЗКА ТЕСТОВ (tests/*.py) =====
tests = {}  # {"Тест 1": [questions], ...}
tests_dir = "tests"

if os.path.isdir(tests_dir):
    for path in glob.glob(os.path.join(tests_dir, "*.py")):
        name = os.path.basename(path)[:-3]  # block1_test
        module_name = f"tests.{name}"
        try:
            module = importlib.import_module(module_name)
            if hasattr(module, "questions"):

                # выделяем номер теста
                m = re.search(r"\d+", name)
                if m:
                    key = f"Тест {m.group(0)}"
                else:
                    key = name

                tests[key] = getattr(module, "questions")
                logger.info(f"Loaded: {module_name} as [{key}] ({len(tests[key])} questions)")

            else:
                logger.warning(f"{module_name} has no variable 'questions'.")

        except Exception as e:
            logger.exception(f"Import failed {module_name}: {e}")
else:
    logger.warning(f"Directory '{tests_dir}' is missing!")


# ===== Состояние тестов =====
current_test = {}  # chat_id: {"test": str, "index": int, "score": int}

# ===== Теория (6 блоков) =====
blocks = {f"Блок {i}": f"knowledge/block{i}.txt" for i in range(1, 7)}

# ===== Идеи для бизнеса =====
from ideas.ideas_questions import questions as idea_questions
user_idea_answers = {}

# ===== РАСЧЁТЫ =====
user_context = {}  # chat_id: "elasticity" / "profit"


# ===== ИНИЦИАЛИЗАЦИЯ =====
bot = Bot(token=TOKEN)
dp = Dispatcher()


# ===== START =====
@dp.message(lambda m: m.text in ["/start", "старт"])
async def start(message: types.Message):
    add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )

    await message.answer(
        "Привет! Я IT-помощник.\nВыберите раздел:",
        reply_markup=main_menu()
    )


# ============================================================
#                       ТЕОРИЯ
# ============================================================
@dp.message(lambda m: m.text == "📚 Теория")
async def theory(message: types.Message):
    await message.answer("Выберите блок теории:", reply_markup=theory_menu())


@dp.message(lambda m: m.text in blocks.keys())
async def send_theory(message: types.Message):
    path = blocks[message.text]

    if not os.path.exists(path):
        await message.answer("Теория отсутствует.", reply_markup=main_menu())
        return

    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    MAX = 3500
    for i in range(0, len(text), MAX):
        await message.answer(text[i:i + MAX])

    await message.answer("Готово.", reply_markup=main_menu())


# ============================================================
#                       ТЕСТЫ
# ============================================================
@dp.message(lambda m: m.text == "📝 Тест")
async def tests_start(message: types.Message):
    if not tests:
        await message.answer("Нет доступных тестов.", reply_markup=main_menu())
        return

    await message.answer("Выберите тест:", reply_markup=test_menu())


@dp.message(lambda m: m.text in tests.keys())
async def start_test(message: types.Message):
    chat_id = message.chat.id

    current_test[chat_id] = {
        "test": message.text,
        "index": 0,
        "score": 0
    }

    await send_question(chat_id)


async def send_question(chat_id: int):
    data = current_test.get(chat_id)
    if not data:
        return

    test_name = data["test"]          # ← определяем
    index = data["index"]
    q_list = tests[test_name]         # ← определяем

    # ===== ТЕСТ ЗАВЕРШЁН =====
    if index >= len(q_list):

        # ===== СОХРАНЕНИЕ В БД =====
        save_test_result(
            user_id=chat_id,
            block=test_name,          # ВАЖНО: block, а не test_name
            score=data["score"],
            total=len(q_list)
        )

        await bot.send_message(
            chat_id,
            f"Тест завершён! Результат: {data['score']}/{len(q_list)}",
            reply_markup=main_menu()
        )

        del current_test[chat_id]
        return

    # ===== ОТПРАВКА ВОПРОСА =====
    q = q_list[index]
    kb = make_question_keyboard(q["options"])

    await bot.send_message(chat_id, q["q"], reply_markup=kb)


@dp.message(lambda m: m.chat.id in current_test)
async def handle_test(message: types.Message):
    chat_id = message.chat.id
    text = message.text

    # Возврат в меню
    if text == "⬅️ Главное меню":
        del current_test[chat_id]
        await message.answer("Главное меню:", reply_markup=main_menu())
        return

    data = current_test[chat_id]
    test_name = data["test"]
    index = data["index"]
    q_list = tests[test_name]

    q = q_list[index]
    correct = q["options"][q["answer"]]

    if text == correct:
        data["score"] += 1
        await message.answer("Правильно!")
    else:
        await message.answer(f"Неправильно. Правильный ответ: {correct}")

    data["index"] += 1
    await send_question(chat_id)



# ============================================================
#               ИДЕЯ ДЛЯ БИЗНЕСА
# ============================================================
@dp.message(lambda m: m.text == "💡 Идея для бизнеса")
async def idea_start(message: types.Message):
    chat_id = message.chat.id
    user_idea_answers[chat_id] = {"index": 0, "answers": []}
    await ask_idea(chat_id)


async def ask_idea(chat_id: int):
    data = user_idea_answers.get(chat_id)
    if not data:
        return

    q = idea_questions[data["index"]]
    kb = make_question_keyboard(q["options"])

    await bot.send_message(chat_id, q["text"], reply_markup=kb)


@dp.message(lambda m: m.chat.id in user_idea_answers)
async def handle_idea(message: types.Message):
    chat_id = message.chat.id
    text = message.text

    if text == "⬅️ Главное меню":
        del user_idea_answers[chat_id]
        await message.answer("Главное меню:", reply_markup=main_menu())
        return

    data = user_idea_answers[chat_id]
    data["answers"].append(text)
    data["index"] += 1

    if data["index"] < len(idea_questions):
        await ask_idea(chat_id)
    else:
        # ===== СОХРАНЕНИЕ В БД =====
        save_idea(
            user_id=chat_id,
            answers=data["answers"]
        )

        await message.answer(
            "Ваши ответы:\n" + "\n".join(data["answers"]),
            reply_markup=main_menu()
        )
        del user_idea_answers[chat_id]


# ============================================================
#                       РАСЧЁТЫ
# ============================================================
@dp.message(lambda m: m.text == "📊 Расчёт эластичности")
async def elasticity_start(message: types.Message):
    user_context[message.chat.id] = "elasticity"
    await message.answer("Введите старую цену и новый спрос через пробел: 100 150")


@dp.message(lambda m: m.text == "💰 Расчёт прибыли")
async def profit_start(message: types.Message):
    user_context[message.chat.id] = "profit"
    await message.answer("Введите цену и количество через пробел: 50 100")


@dp.message(lambda m: m.chat.id in user_context)
async def process_calc(message: types.Message):
    chat_id = message.chat.id

    try:
        a, b = map(float, message.text.split())
    except:
        await message.answer("Введите два числа через пробел.")
        return

    mode = user_context[chat_id]

    if mode == "elasticity":
        result = (b - a) / a
        await message.answer(f"Эластичность: {result:.2f}")

    elif mode == "profit":
        result = a * b
        await message.answer(f"Прибыль: {result:.2f}")

    del user_context[chat_id]
    await message.answer("Готово.", reply_markup=main_menu())


# ============================================================
#                       СОВЕТЫ
# ============================================================
@dp.message(lambda m: m.text == "📝 Советы")
async def tips(message: types.Message):
    path = "tips/tips.txt"

    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("Пример советов:\n- Учитесь каждый день.\n- Анализируйте ошибки.\n")

    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    MAX = 3500
    for i in range(0, len(text), MAX):
        await message.answer(text[i:i + MAX])

    await message.answer("Готово.", reply_markup=main_menu())


# ============================================================
#                    ВОЗВРАТ В МЕНЮ
# ============================================================
@dp.message(lambda m: m.text == "⬅️ Главное меню")
async def back(message: types.Message):
    await message.answer("Главное меню:", reply_markup=main_menu())


# ============================================================
#                        POLLING
# ============================================================
async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()   # создаёт database.db и таблицы
    logger.info("Starting polling...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
