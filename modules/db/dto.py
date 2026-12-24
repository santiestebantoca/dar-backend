# -*- coding: utf-8 -*-
"""
Conversores y DTO con nombre compartidos por los módulos de ``dar``.

Los endpoints modernizados devuelven siempre objetos con nombre (nunca
tuplas posicionales) y normalizan los booleanos de base de datos
(``'T'``/``'F'``, ``1``/``0``) a booleanos JSON.
"""

TRUE_VALUES = ('t', 'true', '1', 'yes', 'y', 'si', 'sí')
FALSE_VALUES = ('f', 'false', '0', 'no', 'n')


def to_bool(value):
    """Normaliza un valor booleano de base de datos a ``bool`` de JSON."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)):
        return value != 0
    text = str(value).strip().lower()
    if text in TRUE_VALUES:
        return True
    if text in FALSE_VALUES:
        return False
    return bool(value)


def _as_mapping(row):
    if isinstance(row, dict):
        return row
    if hasattr(row, 'as_dict'):
        return row.as_dict()
    if hasattr(row, 'keys'):
        return {key: row[key] for key in row.keys()}
    return None


def to_named_rows(rows, fields=None, bool_fields=()):
    """
    Convierte filas DAL o tuplas SQL en una lista de diccionarios con nombre.

    Si ``fields`` es ``None`` se usan las claves de la fila (solo válido para
    filas DAL/dict); para resultado de ``executesql`` se debe indicar la lista
    de columnas en el mismo orden del ``SELECT``.
    ``bool_fields`` normaliza los campos booleanos indicados.
    """
    bools = set(bool_fields or ())
    result = []
    for row in rows or []:
        mapping = _as_mapping(row)
        if mapping is None:
            if fields is None:
                raise TypeError('fields es obligatorio para filas posicionales')
            mapping = dict(zip(fields, row))
        keys = list(fields) if fields is not None else list(mapping.keys())
        item = {}
        for key in keys:
            value = mapping.get(key)
            if key in bools:
                value = to_bool(value)
            item[key] = value
        result.append(item)
    return result


def to_named_row(row, fields=None, bool_fields=()):
    """Convierte una sola fila DAL/tupla en un diccionario con nombre."""
    if row is None:
        return None
    rows = to_named_rows([row], fields=fields, bool_fields=bool_fields)
    return rows[0] if rows else None
