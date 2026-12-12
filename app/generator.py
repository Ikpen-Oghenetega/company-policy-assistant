
import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.prompts import SYSTEM_PROMPT
from app.retrieval import retrieve_documents

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Add it to your .env file."
    )

client = genai.Client(api_key=API_KEY)


def generate_answer(question: str) -> dict:
    """
    Retrieve relevant policy excerpts and ask Gemini to answer
    using only those excerpts.
    """

    # 1. Retrieve relevant policy sections.
    retrieved_docs = retrieve_documents(question, top_k=5)

    if not retrieved_docs:
        return {
            "answered": False,
            "answer": (
                "I could not find information about this in the "
                "supplied company policies."
            ),
            "citations": []
        }

    # 2. Format retrieved sections as context for Gemini.
    context_parts = []

    for doc in retrieved_docs:
        context_parts.append(
            f"""
Document: {doc['doc_id']}
Section: {doc['section']}
Heading: {doc['heading']}

Policy text:
{doc['text']}
"""
        )

    context = "\n\n--------------------\n\n".join(context_parts)

    # 3. Construct the prompt.
    user_prompt = f"""
Answer the following employee question using only the policy
excerpts below.

EMPLOYEE QUESTION:
{question}

RETRIEVED POLICY EXCERPTS:
{context}

Return the required JSON structure.
"""

    # 4. Send the request to Gemini.
    response = None

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.1
                )
            )
            break

        except Exception as error:
            if attempt == 2:
                raise RuntimeError(
                    f"Gemini API failed after 3 attempts: {error}"
                ) from error

            wait_time = 2 ** (attempt + 1)

            print(
                f"Gemini request failed. "
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)

    # 5. Parse Gemini's JSON response.
    try:
        result = json.loads(response.text)
    except (json.JSONDecodeError, TypeError):
        raise RuntimeError("Gemini returned an invalid JSON response.")

    # 6. Check that the response has the required fields.
    if not isinstance(result, dict):
        raise RuntimeError("Gemini returned an unexpected response format.")

    if not all(key in result for key in ("answered", "answer", "citations")):
        raise RuntimeError("Gemini's response is missing required fields.")

    if not isinstance(result["answered"], bool):
        raise RuntimeError("The answered field must be a boolean.")

    if not isinstance(result["answer"], str):
        raise RuntimeError("The answer field must be a string.")

    if not isinstance(result["citations"], list):
        raise RuntimeError("The citations field must be a list.")

    # 7. Validate citations against the retrieved policy text.
    if result["answered"]:
        for citation in result["citations"]:
            if not isinstance(citation, dict):
                raise RuntimeError("A citation has an invalid format.")

            required_fields = ("doc_id", "section", "quote")

            if not all(field in citation for field in required_fields):
                raise RuntimeError("A citation is missing required fields.")

            matching_source = any(
                doc["doc_id"] == citation["doc_id"]
                and str(doc["section"]) == str(citation["section"])
                and citation["quote"] in doc["text"]
                for doc in retrieved_docs
            )

            if not matching_source:
                raise RuntimeError(
                    "Gemini returned a citation that does not match "
                    "the retrieved policy text."
                )

    else:
        # Refusals must not contain citations.
        result["citations"] = []

    return result


if __name__ == "__main__":
    test_questions = [
        "How many days of annual leave do full-time employees receive?",
        "What happens if I resign with unused annual leave?",
        "Does the company provide pension contributions?"
    ]

    for question in test_questions:
        print("\n" + "=" * 70)
        print(f"QUESTION: {question}")
        print("=" * 70)

        answer = generate_answer(question)

        print(json.dumps(answer, indent=4, ensure_ascii=False))
