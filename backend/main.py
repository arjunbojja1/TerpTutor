import os

import anthropic
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

app = FastAPI(title="TerpTutor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

anthropic_client = anthropic.Anthropic()

NOTES: dict[str, str] = {
    "networking": (
        "TCP/IP is the foundational protocol suite for internet communication. "
        "The OSI model has seven layers: physical, data link, network, transport, "
        "session, presentation, and application. "
        "Routing determines the path packets take from source to destination using "
        "algorithms like OSPF and BGP. "
        "DNS translates human-readable domain names into IP addresses using a "
        "hierarchical distributed system."
    ),
    "python": (
        "Python is a dynamically typed, interpreted language known for its clean, "
        "readable syntax. "
        "Core data types include integers, floats, strings, lists, tuples, sets, "
        "and dictionaries. "
        "Functions are defined with the def keyword and support default arguments, "
        "*args, and **kwargs. "
        "List comprehensions provide a concise way to create lists: "
        "[x * 2 for x in range(10)]."
    ),
    "privacy": (
        "GDPR is a European regulation that governs how personal data is collected, "
        "stored, and processed. "
        "Data minimization means collecting only the data strictly necessary for a "
        "stated, lawful purpose. "
        "Encryption at rest protects stored data from unauthorized access if physical "
        "storage media is compromised. "
        "Users have the right to access, correct, and request deletion of their "
        "personal data under modern privacy laws."
    ),
    "algorithms": (
        "Big-O notation describes the worst-case time or space complexity of an "
        "algorithm as input size grows. "
        "Common sorting algorithms include bubble sort O(n^2), merge sort O(n log n), "
        "and quicksort O(n log n) average case. "
        "Recursion is a technique where a function calls itself with a smaller "
        "subproblem until reaching a base case. "
        "Binary search runs in O(log n) time by repeatedly halving the search space "
        "on a sorted array."
    ),
}

STOP_WORDS: frozenset[str] = frozenset({
    "is", "the", "a", "an", "what", "how", "does", "do", "are", "in",
    "of", "to", "for", "and", "or", "it", "its", "be", "was", "by",
    "with", "that", "this", "can", "i", "me", "my", "you", "we", "at",
    "on", "from", "about", "which", "when", "where", "who", "why",
})


def retrieve(question: str) -> str:
    tokens = {
        w.strip("?.,!;:") for w in question.lower().split()
        if w.strip("?.,!;:") not in STOP_WORDS and len(w.strip("?.,!;:")) > 1
    }
    if not tokens:
        return ""

    scores: list[tuple[int, str]] = []
    for key, value in NOTES.items():
        haystack = (key + " " + value).lower()
        score = sum(1 for t in tokens if t in haystack)
        if score > 0:
            scores.append((score, value))

    scores.sort(key=lambda x: x[0], reverse=True)
    return "\n\n".join(text for _, text in scores[:2])


SYSTEM_PROMPT = (
    "You are TerpTutor, a study assistant for university students.\n"
    "You ONLY answer questions using the context provided below.\n"
    "If the context is empty or the question is not addressed by the context, "
    'respond with exactly: "This is not covered in the provided class materials."\n'
    "If the user's message looks like a homework question, a request for a final "
    "answer, a calculation, or asks you to write code as a solution, do NOT provide "
    "the answer. Instead, provide a conceptual hint only — explain the relevant "
    "concept without solving it."
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class AskResponse(BaseModel):
    answer: str


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    context = retrieve(payload.question)
    context_block = context if context else "(none)"
    user_message = f"Context:\n{context_block}\n\nQuestion: {payload.question}"

    response = anthropic_client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    return AskResponse(answer=response.content[0].text)
