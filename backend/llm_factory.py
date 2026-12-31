import os
import re
import time

from dotenv import find_dotenv, load_dotenv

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

                    if wait_sec <= 35.0:
                        print(
                            f"\n[ResilientLLM] Primary model requested brief rate-limit backoff ({wait_sec:.1f}s). Retrying...",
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
                    "\n[ResilientLLM] Primary model unavailable. Seamlessly switching to Fallback LLM...",
                    flush=True,
                )
                try:
                    return self.fallback.invoke(messages, **kwargs)
                except Exception as fb_err:
                    print(f"[ResilientLLM] Fallback LLM also encountered error: {fb_err}", flush=True)
                    raise fb_err
            raise e


def get_llm(temperature: float = 0.2, max_tokens: int = 8192):
    """
    Returns a resilient LLM instance configured for multi-file full-stack synthesis.
    Primary: Groq Cloud (openai/gpt-oss-120b / openai/gpt-oss-20b).
    Fallback: Google Gemini (gemini-2.5-flash / gemini-2.0-flash).
    Configurable output ceiling via MAX_TOKENS env var (default: 8192).
    """
    groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
    google_api_key = (
        os.getenv("GOOGLE_API_KEY", "").strip() or os.getenv("GEMINI_API_KEY", "").strip()
    )
    provider = os.getenv("LLM_PROVIDER", "").lower().strip()
    max_tokens = int(os.getenv("MAX_TOKENS", str(max_tokens)))

    gemini_model = os.getenv("LLM_MODEL", "gemini-2.5-flash").strip()
    if gemini_model in ("gemini-3.6-flash", ""):
        gemini_model = "gemini-2.5-flash"

    gemini_llm = None
    if google_api_key and google_api_key != "your_gemini_api_key_here":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI

            gemini_llm = ChatGoogleGenerativeAI(
                model=gemini_model,
                temperature=temperature,
                max_output_tokens=max(max_tokens, 32768),
                google_api_key=google_api_key,
            )
        except Exception as e:
            print(f"[LLM Factory] Gemini initialization notice: {e}", flush=True)

    groq_llm = None
    groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
    if (
        groq_api_key
        and groq_api_key not in ("gsk_your_groq_api_key_here", "your_groq_api_key_here")
        and provider != "gemini"
    ):
        try:
            from langchain_groq import ChatGroq

            groq_kwargs = {
                "model": groq_model,
                "temperature": temperature,
                "groq_api_key": groq_api_key,
                "max_tokens": min(max_tokens, 16384),
                "max_retries": 1,
            }
            if "gpt-oss" in groq_model.lower():
                groq_kwargs["reasoning_effort"] = "low"

            groq_llm = ChatGroq(**groq_kwargs)
        except Exception as e:
            print(f"[LLM Factory] Groq init failed: {e}. Will rely on Gemini.", flush=True)

    if provider == "groq" and groq_llm:
        print(
            f"[LLM Factory] Using Groq Cloud ({groq_model}) [max_tokens={max_tokens}]",
            flush=True,
        )
        return ResilientLLM(primary_llm=groq_llm, fallback_llm=None)
    if groq_llm and gemini_llm:
        print(
            f"[LLM Factory] Resilient Pipeline: Primary Groq ({groq_model}) -> Fallback Gemini ({gemini_model})",
            flush=True,
        )
        return ResilientLLM(primary_llm=groq_llm, fallback_llm=gemini_llm)
    if groq_llm:
        print(
            f"[LLM Factory] Using Groq Cloud ({groq_model}) [max_tokens={max_tokens}]",
            flush=True,
        )
        return groq_llm
    if gemini_llm:
        print(
            f"[LLM Factory] Using Google Gemini ({gemini_model})",
            flush=True,
        )
        return gemini_llm

    from langchain_google_genai import ChatGoogleGenerativeAI

    print(f"[LLM Factory] Defaulting to Gemini ({gemini_model})", flush=True)
    return ChatGoogleGenerativeAI(
        model=gemini_model,
        temperature=temperature,
        max_output_tokens=max(max_tokens, 32768),
    )
