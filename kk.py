import json

with open("questions.json", "r", encoding="utf-8") as f:
    questions = json.load(f)

with open("additional_theory.json", "r", encoding="utf-8") as f:
    additional = json.load(f)

# Convert additional questions to the same structure
for item in additional:
    questions.append({
        "q": len(questions) + 1,
        "text": item["question"],
        "answer": item["answer"],
        "topic": "Ethics and additional theory",
        "author": "AS"
    })

# Renumber all questions safely
for number, item in enumerate(questions, start=1):
    item["q"] = number

with open("questions.json", "w", encoding="utf-8") as f:
    json.dump(questions, f, ensure_ascii=False, indent=2)

print(f"Done: {len(questions)} questions saved.")