from fastapi import FastAPI
from app.models.bug_models import BugReport
from app.services.summarizer import generate_summary

app = FastAPI(title="BugExplain API")

@app.get("/")
def root():
    return {"status": "running", "service": "BugExplain"}

@app.post("/summarize")
def summarize(bug: BugReport):
    return generate_summary(bug)