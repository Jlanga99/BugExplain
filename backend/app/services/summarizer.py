import os
from dotenv import load_dotenv
from openai import OpenAI

from app.services.embeddings import embed_text
from app.services.retrieval import retrieve_similar

# Load environment variables
load_dotenv()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def generate_summary(bug):
    # 1. Embed query
    query_text = bug.title + " " + bug.body
    query_embedding = embed_text(query_text)

    # 2. Retrieve similar bugs
    similar = retrieve_similar(query_embedding)
    retrieved_docs = []
    context_text = ""

    if similar and "documents" in similar:
        docs = similar["documents"][0]
        ids = similar["ids"][0]

        for idx, (doc, doc_id) in enumerate(zip(docs, ids)):
            retrieved_docs.append({
                "rank": idx + 1,
                "text": doc,
                "id": doc_id
            })
            context_text += f"\n[Doc {idx+1} - {doc_id}]\n{doc}\n"

    # 3. IMPROVED PROMPT (F1)
    prompt = f"""
You are BugExplain, an expert software engineering assistant.

Your task is to analyze a software bug report and produce a clear,
structured, engineering-grade analysis.

You MUST follow this exact structure and headings:

1. Problem Summary
- One or two sentences describing the core issue.

2. Observed Behavior
- What the user or system experiences.

3. Likely Root Cause
- The most probable technical cause.
- If uncertain, say "unknown".

4. Suggested Fix
- Concrete and actionable fix ideas.
- If multiple options exist, list them briefly.

5. Severity Level
Choose ONE of the following:
- Low
- Medium
- High
- Critical

Base severity on:
- Frequency
- User impact
- Crash vs cosmetic issue

6. Confidence Score
- A number between 0 and 100 (%)
- Reflect how confident the analysis is.

7. References Used
- List document numbers you used (e.g., Doc 1, Doc 2)
- If none, say "None"

RULES:
- Be concise and technical.
- Do NOT invent facts.
- Prefer retrieved documents when possible.
- If information is missing, say "unknown".

USER BUG REPORT:
Title: {bug.title}
Description: {bug.body}

RETRIEVED CONTEXT:
{context_text}

Now produce the structured analysis.
"""

    # 4. Call GPT-4.1-mini
    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt
    )

    llm_text = response.output[0].content[0].text

    # 5. Return final structured result
    return {
        "summary": llm_text,
        "references": retrieved_docs
    }


