import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
import asyncio
from ollama_ans import grade_with_ollama

# REPLACE IT WITH WON TOKEN
TOKEN = ""

with open("questions.json", "r", encoding="utf-8") as f:
    questions = json.load(f)

user_state = {}


def get_state(user_id: int):
    if user_id not in user_state:
        user_state[user_id] = {
            "index": 0,
            "waiting_for_answer": False,
        }
    return user_state[user_id]


def question_text(index: int) -> str:
    total = len(questions)
    question_number = questions[index]["q"]
    question = questions[index]["text"]

    return f"Question {question_number}/{total}\n\n{question}"


def nav_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("⬅ Previous", callback_data="prev"),
            InlineKeyboardButton("✅ Take", callback_data="take"),
            InlineKeyboardButton("Next ➡", callback_data="next"),
        ]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_state(user_id)

    state["index"] = 0
    state["waiting_for_answer"] = False

    await update.message.reply_text(
        question_text(state["index"]),
        reply_markup=nav_keyboard()
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    state = get_state(user_id)

    data = query.data

    if data == "next":
        state["index"] = (state["index"] + 1) % len(questions)
        state["waiting_for_answer"] = False

        await query.edit_message_text(
            question_text(state["index"]),
            reply_markup=nav_keyboard()
        )

    elif data == "prev":
        state["index"] = (state["index"] - 1) % len(questions)
        state["waiting_for_answer"] = False

        await query.edit_message_text(
            question_text(state["index"]),
            reply_markup=nav_keyboard()
        )

    elif data == "take":
        state["waiting_for_answer"] = True

        await query.edit_message_text(
            question_text(state["index"]) +
            "\n\nWrite your answer now. Buttons are disabled until you answer.",
            reply_markup=None
        )


TELEGRAM_LIMIT = 3500


def split_long_text(text: str, limit: int = TELEGRAM_LIMIT):
    parts = []

    text = text.strip()

    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)

        if cut == -1:
            cut = text.rfind(" ", 0, limit)

        if cut == -1:
            cut = limit

        parts.append(text[:cut].strip())
        text = text[cut:].strip()

    if text:
        parts.append(text)

    return parts


async def send_long_text(update: Update, text: str, reply_markup=None):
    parts = split_long_text(text)

    for i, part in enumerate(parts):
        is_last = i == len(parts) - 1

        await update.message.reply_text(
            part,
            reply_markup=reply_markup if is_last else None
        )

async def answer_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    state = get_state(user_id)

    if not state["waiting_for_answer"]:
        await update.message.reply_text(
            "Choose a question first using /start or the buttons."
        )
        return

    user_answer = update.message.text
    index = state["index"]

    correct_answer = questions[index]["answer"]
    question_number = questions[index]["q"]
    total = len(questions)

    question = questions[index]["text"]
    processing_message = await update.message.reply_text(
        "Checking your answer with Ollama(1-2 mins)..."
    )
    try:
        result = await asyncio.to_thread(
            grade_with_ollama,
            question,
            correct_answer,
            user_answer
        )

        score = result["score"]
        missed_notes = result["missed_notes"]
        examiner_feedback = result["feedback"]

        feedback = (
            f"Result for Question {question_number}/{total}\n\n"
            f"Score: {score}/100\n\n"
            f"Missed / weak points:\n"
            f"1. {missed_notes[0]}\n"
            f"2. {missed_notes[1]}\n"
            f"3. {missed_notes[2]}\n\n"
            f"Feedback:\n{examiner_feedback}"
        )

    except Exception as e:
        feedback = (
            "Sorry, grading failed.\n\n"
            f"Error:\n{e}"
        )

    state["waiting_for_answer"] = False

    if feedback.startswith("Sorry, grading failed."):
        await processing_message.edit_text(
            feedback,
            reply_markup=nav_keyboard()
        )
    else:
        await processing_message.edit_text(feedback)

        correct_answer_text = (
            f"Correct answer for Question {question_number}/{total}:\n\n"
            f"{correct_answer}"
        )

        await send_long_text(
            update,
            correct_answer_text,
            reply_markup=nav_keyboard()
        )


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_handler))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()