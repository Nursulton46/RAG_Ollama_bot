import json
import ollama
from rag import retrieve_context

MODEL_NAME = "qwen3:8b"


def extract_json(text: str) -> dict:
    text = text.strip()

    # Remove markdown code block if model returns ```json ... ```
    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()

    # Remove thinking block if model returns <think>...</think>
    if "</think>" in text:
        text = text.split("</think>", 1)[1].strip()

    # Extract JSON from first { to last }
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError(f"No JSON object found in model output:\n{text}")

    json_text = text[start:end + 1]
    return json.loads(json_text)


def grade_with_ollama(question: str, correct_answer: str, user_answer: str) -> dict:
    schema = {
        "type": "object",
        "properties": {
            "score": {
                "type": "integer",
                "minimum": 0,
                "maximum": 100
            },
            "missed_notes": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 3,
                "maxItems": 3
            },
            "feedback": {
                "type": "string"
            }
        },
        "required": ["score", "missed_notes", "feedback"]
    }
    theory_context = retrieve_context(question, top_k=2)

    prompt = f"""
/no_think

You are an examiner grading an open question.

Grade the student's answer semantically, not by exact wording.

Rules:
- Score from 0 to 100.
- Accept equivalent explanations.
- Accept correct LaTeX formulas.
- Penalize missing important concepts.
- Give exactly 3 missed or weak points.
- Be fair but strict.
- Return only valid JSON.
- Do not use markdown.
- Do not write text outside JSON.
- Do not write <think>.
- Use the PDF theory context only if it is relevant.
- If the PDF context is irrelevant or empty, rely on the reference answer.

Question:
{question}

Reference answer:
{correct_answer}

Additional theory context from PDF:
{theory_context}

Student answer:
{user_answer}
Return exactly this JSON structure:
{{
  "score": 0,
  "missed_notes": [
    "note 1",
    "note 2",
    "note 3"
  ],
  "feedback": "short feedback"
}}
"""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "You are a strict but fair university examiner. /no_think Return only JSON."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        format=schema,
        think=False,
        options={
            "temperature": 0,
            "num_predict": 350,
            "num_ctx": 4096
        }
    )

    content = response["message"]["content"]

    return extract_json(content)