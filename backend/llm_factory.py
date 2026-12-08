import os
import re
import time
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())


class ResilientLLM:
    """
    A multi-provider resilient LLM wrapper that tries the primary LLM first.
    Handles short-window rate limits with brief backoff and automatically falls back
    to the secondary high-capacity LLM on errors or empty outputs.
    """

    def __init__(self, primary_llm, fallback_llm=None):
        self.primary = primary_llm
        self.fallback = fallback_llm

    @staticmethod
    def _has_text(response) -> bool:
        content = getattr(response, "content", "")
        if isinstance(content, list):
            text = "".join(
                c if isinstance(c, str) else c.get("text", "") for c in content
            ).strip()
        else:
            text = str(content or "").strip()
        if text:
            return True
        additional = getattr(response, "additional_kwargs", {}) or {}
        return bool(additional.get("reasoning_content", "").strip())

    def invoke(self, messages, **kwargs):
        try:
            response = self.primary.invoke(messages, **kwargs)
            if self._has_text(response):
                return response
            raise ValueError("Primary LLM returned empty response.")
        except Exception as e:
            err_msg = str(e).lower()
            if "rate limit" in err_msg or "429" in err_msg:
                try:
                    wait_sec = 2.0
                    match_s = re.search(r"try again in ([\d\.]+)s", err_msg)
                    if match_s:
                        wait_sec = float(match_s.group(1)) + 0.5
                    match_ms = re.search(r"try again in (\d+)ms", err_msg)
                    if match_ms:
                        wait_sec = (int(match_ms.group(1)) / 1000.0) + 0.5

                    if wait_sec <= 4.0:
                        print(
                            f"\n[ResilientLLM] Primary model requested brief backoff ({wait_sec:.1f}s). Retrying...",
                            flush=True,
                        )
                        time.sleep(wait_sec)
                        retry_resp = self.primary.invoke(messages, **kwargs)
                        if self._has_text(retry_resp):
                            return retry_resp
                except Exception as retry_err:
                    print(f"[ResilientLLM] Primary retry encountered: {retry_err}", flush=True)

            if self.fallback:
                print(
                    "\n[ResilientLLM] Primary model unavailable/insufficient. Switching to Fallback LLM...",
                    flush=True,
                )
                return self.fallback.invoke(messages, **kwargs)
            raise e


def get_llm(temperature: float = 0.2, max_tokens: int = 8192):
    """
    Returns a resilient LLM instance configured for multi-file full-stack synthesis.
    Primary: Groq Cloud (openai/gpt-oss-120b or configured GROQ_MODEL).
    Fallback: Google Gemini (gemini-2.5-flash with high output capacity).
    """
    groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
    provider = os.getenv("LLM_PROVIDER", "").lower().strip()

    from langchain_google_genai import ChatGoogleGenerativeAI

    gemini_model = os.getenv("LLM_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    gemini_llm = ChatGoogleGenerativeAI(
        model=gemini_model,
        temperature=temperature,
        max_output_tokens=max(max_tokens, 32768),
    )

    if groq_api_key and groq_api_key != "your_groq_api_key_here" and provider != "gemini":
        try:
            from langchain_groq import ChatGroq

            groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
            print(
                f"[LLM Factory] Primary: Groq ({groq_model}) | Fallback: Gemini ({gemini_model})",
                flush=True,
            )
            groq_kwargs = {
                "model": groq_model,
                "temperature": temperature,
                "groq_api_key": groq_api_key,
                "max_tokens": min(max_tokens, 5500),
                "max_retries": 1,
            }
            if "gpt-oss" in groq_model.lower():
                groq_kwargs["reasoning_effort"] = "low"

            groq_llm = ChatGroq(**groq_kwargs)
            return ResilientLLM(primary_llm=groq_llm, fallback_llm=gemini_llm)
        except Exception as e:
            print(f"[LLM Factory] Groq init failed: {e}. Defaulting to Gemini.", flush=True)

    print(f"[LLM Factory] Using Google Gemini ({gemini_model})", flush=True)
    return gemini_llm
