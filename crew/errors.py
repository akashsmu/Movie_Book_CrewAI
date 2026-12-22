"""User-facing errors for the recommendation pipeline."""


class RecommendationError(Exception):
    """Raised when recommendations could not be produced; message is safe to show."""

    def __init__(self, user_message: str, detail: str = ""):
        super().__init__(user_message)
        self.user_message = user_message
        self.detail = detail


def explain_llm_error(exc: Exception) -> RecommendationError:
    """Turn a provider/SDK exception into a short, actionable message."""
    text = str(exc)
    low = text.lower()
    if "insufficient_quota" in low or "no credits" in low or "credit balance" in low or "billing" in low:
        msg = "Your AI provider account is out of credits. Add credits or use a different API key."
    elif any(k in low for k in ("401", "invalid api key", "incorrect api key", "invalid x-api-key", "api key not valid", "authentication")):
        msg = "The AI provider rejected your API key. Check the key and provider selected."
    elif "429" in low or "rate limit" in low or "resource_exhausted" in low:
        msg = "The AI provider is rate-limiting requests. Wait a moment and try again."
    elif "timeout" in low or "timed out" in low:
        msg = "The AI provider took too long to respond. Please try again."
    else:
        msg = "Something went wrong while generating recommendations."
    return RecommendationError(msg, detail=text[:500])
