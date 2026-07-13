"""Доменные ошибки.

Домен бросает ``ValidationError`` с кодом сообщения (не с готовым текстом),
чтобы оставаться независимым от языка; перевод происходит на границе API.
"""

from __future__ import annotations


class ValidationError(ValueError):
    """Нарушение бизнес-правила; ``code`` разрешается в текст через i18n."""

    def __init__(self, code: str, **params: object) -> None:
        self.code = code
        self.params = params
        super().__init__(code)
