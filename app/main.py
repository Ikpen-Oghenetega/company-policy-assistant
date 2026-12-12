
import traceback
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.generator import generate_answer

app = FastAPI(
    title="Kestrel Nova Company Policy Assistant",
    description="A RAG-powered assistant for answering company policy questions.",
    version="1.0.0"
)


class AskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="The employee's policy question."
    )


class Citation(BaseModel):
    doc_id: str
    section: str
    quote: str


class AskResponse(BaseModel):
    question: str
    answered: bool
    answer: str
    citations: list[Citation]


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty or contain only spaces."
        )

    try:
        result = generate_answer(question)

        return {
            "question": question,
            "answered": result["answered"],
            "answer": result["answer"],
            "citations": result["citations"]
        }

    except Exception as error:
        print(f"Error processing question: {error}")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your question."
        )
