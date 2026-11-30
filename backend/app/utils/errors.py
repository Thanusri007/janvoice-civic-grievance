"""Structured error definitions for JanVoice."""

from typing import Optional


class JanVoiceError(Exception):
    """Domain exception carrying a structured error code and HTTP status."""

    def __init__(
        self,
        error_code: str,
        message: str,
        status_code: int = 400,
        recoverable: bool = True,
        action: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.recoverable = recoverable
        self.action = action

    def to_dict(self) -> dict:
        return {
            "error_code": self.error_code,
            "message": self.message,
            "recoverable": self.recoverable,
            "action": self.action,
        }
