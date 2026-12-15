import logging

from django.db import IntegrityError
from rest_framework import status
from rest_framework.exceptions import APIException, AuthenticationFailed, NotAuthenticated
from rest_framework.response import Response


logger = logging.getLogger(__name__)


class UnprocessableEntity(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Запрос не прошёл проверку данных."
    default_code = "unprocessable_entity"


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Операция конфликтует с текущим состоянием ресурса."
    default_code = "conflict"


def _field_errors(detail, prefix=""):
    errors = []
    if isinstance(detail, dict):
        for field, value in detail.items():
            path = f"{prefix}.{field}" if prefix else str(field)
            errors.extend(_field_errors(value, path))
    elif isinstance(detail, (list, tuple)):
        for value in detail:
            errors.extend(_field_errors(value, prefix))
    else:
        errors.append({"field": prefix or "request", "message": str(detail)})
    return errors


def _integrity_problem(exc):
    cause = exc.__cause__
    sqlstate = getattr(cause, "pgcode", None)
    if sqlstate == "23505":
        return Conflict("Ресурс с такими данными уже существует.")
    if sqlstate == "23P01":
        return Conflict("Время мероприятия пересекается с другим мероприятием.")
    if sqlstate == "23503":
        return UnprocessableEntity("Указанный связанный ресурс не существует.")
    if sqlstate == "23514":
        return UnprocessableEntity("Нарушено ограничение целостности данных.")
    return None


def problem_exception_handler(exc, context):
    from rest_framework.views import exception_handler

    if isinstance(exc, IntegrityError):
        mapped = _integrity_problem(exc)
        if mapped is not None:
            exc = mapped

    response = exception_handler(exc, context)
    if response is None:
        logger.error(
            "Unhandled API exception",
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        return Response(
            {
                "type": "about:blank",
                "title": "Внутренняя ошибка сервера",
                "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "detail": "Не удалось обработать запрос.",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content_type="application/problem+json",
        )

    if isinstance(exc, (AuthenticationFailed, NotAuthenticated)):
        response.status_code = status.HTTP_401_UNAUTHORIZED
    code = response.status_code
    if code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE:
        code = status.HTTP_400_BAD_REQUEST
    titles = {
        400: "Некорректный запрос",
        401: "Требуется аутентификация",
        403: "Доступ запрещён",
        404: "Не найдено",
        405: "Метод не поддерживается",
        409: "Конфликт",
        422: "Ошибка проверки данных",
    }
    errors = _field_errors(response.data)
    detail = errors[0]["message"] if errors else "Не удалось обработать запрос."
    body = {
        "type": "about:blank",
        "title": titles.get(code, "Ошибка запроса"),
        "status": code,
        "detail": detail,
    }
    if errors and code in (400, 422):
        body["errors"] = errors
    response.data = body
    response.status_code = code
    response.content_type = "application/problem+json"
    return response
