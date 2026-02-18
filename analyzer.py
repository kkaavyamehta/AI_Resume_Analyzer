import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

import requests
from huggingface_hub import configure_http_backend
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint


DEFAULT_REPO_ID = "HuggingFaceH4/zephyr-7b-beta"

# ============================================================================
# HUGGING FACE API TOKEN
# ============================================================================
# Paste your Hugging Face access token here (optional).
# If set, this will be used instead of environment variables.
# Leave as None to use environment variables instead.
# Get your token from: https://huggingface.co/settings/tokens
HF_ACCESS_TOKEN: Optional[str] = None  # Paste your token here (optional), e.g. "hf_xxx"
# ============================================================================

# Configure HTTP backend to handle proxy issues
# This creates a session factory that bypasses broken proxies
def _create_no_proxy_backend():
    """Create a requests session that bypasses system proxies."""
    session = requests.Session()
    # Explicitly disable proxies to bypass system proxy settings
    # Empty dict means no proxies will be used
    session.proxies = {}
    # Also disable proxy from environment variables (HTTP_PROXY, HTTPS_PROXY, etc.)
    session.trust_env = False
    return session

# Configure the HTTP backend once at module import
# This ensures all Hugging Face API calls use our proxy configuration
configure_http_backend(backend_factory=_create_no_proxy_backend)

_PROMPT = PromptTemplate.from_template(
    """
You are an expert ATS resume evaluator.

Analyze this resume:

{resume_text}

Provide:
1. ATS Score (0-100)
2. Strengths
3. Weaknesses
4. Missing Skills
5. Suggestions
6. Improved Summary
""".strip()
)


def _resolve_hf_token(explicit_token: Optional[str]) -> Optional[str]:
    # Priority order:
    # 1. Explicit token passed to function
    # 2. Token hardcoded in HF_ACCESS_TOKEN constant
    # 3. Environment variables
    if explicit_token:
        return explicit_token
    if HF_ACCESS_TOKEN:
        return HF_ACCESS_TOKEN
    return (
        os.getenv("HUGGINGFACEHUB_API_TOKEN")
        or os.getenv("HF_TOKEN")
        or os.getenv("HUGGINGFACE_API_TOKEN")
    )


def _truncate(text: str, *, max_chars: int = 8000) -> str:
    text = text or ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n[...truncated...]"


def _build_chat(
    *,
    hf_token: Optional[str] = None,
    repo_id: str = DEFAULT_REPO_ID,
    temperature: float = 0.5,
    max_new_tokens: int = 512,
) -> ChatHuggingFace:
    token = _resolve_hf_token(hf_token)
    if not token:
        raise RuntimeError(
            "Missing Hugging Face API token. Set HF_ACCESS_TOKEN in analyzer.py "
            "or set env var HUGGINGFACEHUB_API_TOKEN (or HF_TOKEN)."
        )

    # Use conversational task so providers (e.g. featherless-ai) that only
    # support chat for this model work correctly.
    endpoint = HuggingFaceEndpoint(
        repo_id=repo_id,
        task="conversational",
        huggingfacehub_api_token=token,
        temperature=temperature,
        max_new_tokens=max_new_tokens,
    )
    return ChatHuggingFace(llm=endpoint)


def analyze_resume(
    text: str,
    *,
    hf_token: Optional[str] = None,
    repo_id: str = DEFAULT_REPO_ID,
    temperature: float = 0.5,
    max_new_tokens: int = 512,
) -> str:
    try:
        chat = _build_chat(
            hf_token=hf_token,
            repo_id=repo_id,
            temperature=temperature,
            max_new_tokens=max_new_tokens,
        )
        prompt_text = _PROMPT.format(resume_text=_truncate(text))
        messages = [HumanMessage(content=prompt_text)]
        response = chat.invoke(messages)
        return response.content if hasattr(response, "content") else str(response)
    except Exception as e:
        error_msg = str(e)
        # Provide helpful error messages for common issues
        if "proxy" in error_msg.lower() or "connection" in error_msg.lower():
            raise RuntimeError(
                f"Network connection error: {error_msg}\n\n"
                "This might be due to:\n"
                "- Proxy configuration issues (the app tries to bypass broken proxies)\n"
                "- Firewall blocking connections to huggingface.co\n"
                "- No internet connection\n\n"
                "Try checking your network settings or firewall."
            ) from e
        raise


def interview_difficulty_for_index(index: int) -> str:
    if index <= 1:
        return "basic"
    if index <= 3:
        return "intermediate"
    return "advanced"


def generate_interview_question(
    *,
    resume_text: str,
    position: str,
    index: int,
    history: list[dict[str, str]] | None = None,
    hf_token: Optional[str] = None,
    repo_id: str = DEFAULT_REPO_ID,
) -> str:
    chat = _build_chat(hf_token=hf_token, repo_id=repo_id, temperature=0.4, max_new_tokens=256)
    difficulty = interview_difficulty_for_index(index)
    resume_text = _truncate(resume_text, max_chars=9000)
    position = (position or "").strip()
    history = history or []

    recent = history[-3:]
    history_text = "\n".join(
        f"Q: {h.get('question','')}\nA: {h.get('answer','')}\nFeedback: {h.get('feedback','')}".strip()
        for h in recent
        if h
    ).strip()

    user_prompt = f"""
You are an interviewer. The candidate is applying for: {position}.

Using ONLY the resume content below, ask exactly ONE interview question about the candidate's PROJECTS.
The question difficulty should be: {difficulty}.

Rules:
- Ask one clear question only (no bullet lists, no multiple questions).
- Start basic then go deeper as difficulty increases (design choices, trade-offs, scalability, testing, edge cases).
- If resume has multiple projects, pick the most relevant to the position.
- Avoid repeating questions already asked.

Resume:
{resume_text}
""".strip()

    if history_text:
        user_prompt += "\n\nRecent context (avoid repeating):\n" + history_text

    response = chat.invoke([HumanMessage(content=user_prompt)])
    content = response.content if hasattr(response, "content") else str(response)
    return content.strip().strip('"')


def evaluate_interview_answer(
    *,
    resume_text: str,
    position: str,
    question: str,
    answer: str,
    hf_token: Optional[str] = None,
    repo_id: str = DEFAULT_REPO_ID,
) -> str:
    chat = _build_chat(hf_token=hf_token, repo_id=repo_id, temperature=0.3, max_new_tokens=384)
    resume_text = _truncate(resume_text, max_chars=7000)
    position = (position or "").strip()
    question = (question or "").strip()
    answer = (answer or "").strip()

    user_prompt = f"""
You are an interviewer for the role: {position}.

Given the resume and the candidate's answer, provide concise coaching:
1) What was good (1-3 bullets)
2) What was missing / unclear (1-3 bullets)
3) A stronger sample answer (short, 6-10 lines max)
4) One follow-up question (single sentence)

Resume:
{resume_text}

Interview question:
{question}

Candidate answer:
{answer}
""".strip()

    response = chat.invoke([HumanMessage(content=user_prompt)])
    content = response.content if hasattr(response, "content") else str(response)
    return content.strip()