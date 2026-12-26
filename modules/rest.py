# -*- coding: utf-8 -*-
"""
Utilidades REST comunes para los controladores de `dar`.

Contrato unificado:
- listados: ``{ data, meta }`` con filas como objetos con nombre;
- paginación opcional con ``page`` (1-based) y ``limit``;
- mutaciones: ``201 { id }``, ``200 { updated }`` y ``200 { deleted }``;
- errores: ``{ message }`` con estado 401/403/404/405;
- validación: ``422 { errors: { campo: [mensajes] } }``.
"""
from functools import wraps

from gluon import current


def parse_pagination(vars):
    """Devuelve ``(page, limit)`` si ambos son enteros positivos."""
    if not vars:
        return None, None, None
    raw_page = vars.get('page')
    raw_limit = vars.get('limit')
    if raw_page in (None, '') or raw_limit in (None, ''):
        return None, None, None
    try:
        page = int(raw_page)
        limit = int(raw_limit)
    except (TypeError, ValueError):
        return None, None, None
    if page < 1 or limit < 1:
        return None, None, None
    return page, limit, True


def pagination_meta(total, page, limit):
    """Metadatos de paginación para un conjunto de ``total`` filas."""
    total_pages = (total + limit - 1) // limit if total else 0
    return dict(
        page=page,
        limit=limit,
        totalPages=total_pages,
        hasNext=page < total_pages,
        hasPrev=page > 1,
    )


def list_payload(data, total=None, page=None, limit=None, extra_meta=None):
    """Construye el cuerpo ``{ data, meta }`` de un listado."""
    if total is None:
        total = len(data)
    meta = dict(total=total)
    if extra_meta:
        meta.update(extra_meta)
    if page is not None and limit is not None:
        meta.update(pagination_meta(total, page, limit))
    return dict(data=data, meta=meta)


def list_response(data, total=None, page=None, limit=None, extra_meta=None):
    """Responde un listado JSON ``{ data, meta }``."""
    return current.response.json(list_payload(
        data, total=total, page=page, limit=limit, extra_meta=extra_meta))


def json_response(payload, status=200):
    """Responde JSON con un estado HTTP explícito."""
    response = current.response
    response.status = status
    return response.json(payload)


def json_error(status, message):
    """Respuesta de error JSON uniforme ``{ message }``."""
    return json_response(dict(message=message), status=status)


def created(id):
    """Respuesta de alta individual: HTTP 201 ``{ id }``."""
    return json_response(dict(id=id), status=201)


def updated(count):
    """Respuesta de actualización: HTTP 200 ``{ updated }``."""
    return json_response(dict(updated=count), status=200)


def deleted(count):
    """Respuesta de borrado: HTTP 200 ``{ deleted }``."""
    return json_response(dict(deleted=count), status=200)


def normalize_errors(errors):
    """Normaliza ``res.errors`` de web2py a ``{ campo: [mensajes] }``."""
    if not errors:
        return {}
    if hasattr(errors, 'items'):
        items = errors.items()
    elif isinstance(errors, (list, tuple)):
        return dict(_error=[str(error) for error in errors])
    else:
        return dict(_error=[str(errors)])
    normalized = {}
    for field, message in items:
        if message is None:
            continue
        if isinstance(message, (list, tuple)):
            values = [str(item) for item in message if item is not None]
        elif hasattr(message, 'as_dict'):
            values = [str(message)]
        else:
            values = [str(message)]
        if values:
            normalized[str(field)] = values
    return normalized


def validation_error(errors):
    """Respuesta de validación fallida: HTTP 422 ``{ errors }``."""
    return json_response(dict(errors=normalize_errors(errors)), status=422)


def _auth():
    return current.auth


def require_login(fn):
    """Exige sesión (usuario) y responde 401 JSON."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _auth().user
        if not user or 'username' not in user or not user.username:
            return json_error(401, 'Not authorized')
        return fn(*args, **kwargs)
    return wrapper


def require_login_destinatario(fn):
    """Exige sesión (destinatario) y responde 401 JSON."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _auth().user
        # El usuario de sesión de destinatario es un Row de `destinatario`,
        # sin campo `username`; los usuarios de `auth_user` sí lo tienen.
        if not user or 'username' in user:
            return json_error(401, 'Not authorized')
        return fn(*args, **kwargs)
    return wrapper


def require_membership(*roles):
    """Exige sesión y una de las membresías indicadas (401/403 JSON)."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth = _auth()
            if not auth.user:
                return json_error(401, 'Not authorized')
            if not any(auth.has_membership(role) for role in roles):
                return json_error(403, 'Forbidden.')
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_admin(fn):
    """
    Exige una sesión de ``auth_user`` con rol ``administrador`` o
    ``administrador_territorial``, conservando las reglas de ``Validate.admin``.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = _auth()
        if not auth.user:
            return json_error(401, 'Not authorized')
        if ('username' not in auth.user or
                not (auth.has_membership('administrador') or
                     auth.has_membership('administrador_territorial'))):
            return json_error(403, 'Forbidden.')
        return fn(*args, **kwargs)
    return wrapper
