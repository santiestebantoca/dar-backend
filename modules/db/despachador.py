# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'


RA_SEARCH_FIELDS = {
    'categcli': 'categcli',
    'tiposerv': 'tiposerv',
    'folio': 'folio',
    'planta': 'nombpta',
    'nombpta': 'nombpta',
    'zona': 'zona',
    'telefono': 'telefono',
    'problema': 'problema',
    'prueba': 'prueba',
    'grupo': 'grupo',
    'demorat': 'demorat',
    'nombre': 'nombre',
    'direccion': 'direccion',
    'cl': 'cl',
    'cableP': 'cableP',
    'parP': 'parP',
    'terminalP': 'terminalP',
    'direcciontP': 'direcciontP',
    'cableS': 'cableS',
    'parS': 'parS',
    'terminalS': 'terminalS',
    'direcciontS': 'direcciontS',
    'telf_localiz': 'telfloca',
    'telfloca': 'telfloca',
    'observacion': 'observacion',
}

RA_ORDER_FIELDS = {
    'folio': 'folio',
    'planta': 'nombpta',
    'nombpta': 'nombpta',
    'zona': 'zona',
    'problema': 'problema',
    'grupo': 'grupo',
}

RA_DEMORAT_SQL = (
    "CAST(ROUND(TIMESTAMPDIFF(SECOND, w.fechar_horar, CURRENT_TIMESTAMP()) / 3600, 0) "
    "AS CHAR CHARSET utf8mb4)"
)

RA_REPORTE_FIELDS = (
    ('folio', 'CAST(w.folio AS SIGNED)'),
    ('id', 'CAST(w.folio AS SIGNED)'),
    ('telefono', 'CONCAT(w.centro, w.telefono)'),
    ('nombre', 'w.nombre'),
    ('direccion', 'w.direccion'),
    ('cl', 'w.cl'),
    ('cableP', 'w.cableP'),
    ('parP', 'w.parP'),
    ('terminalP', 'w.terminalP'),
    ('direcciontP', 'w.direcciontP'),
    ('cableS', 'w.cableS'),
    ('parS', 'w.parS'),
    ('terminalS', 'w.terminalS'),
    ('direcciontS', 'w.direcciontS'),
    ('inicio', 'w.inicio'),
    ('fin', 'w.fin'),
    ('problema', 'w.problema'),
    ('prueba', 'w.prueba'),
    ('grupo', 'w.grupo'),
    ('demorat', RA_DEMORAT_SQL),
    ('observacion', 'w.observacion'),
    ('telfloca', 'w.telfloca'),
    ('nombpta', 'c.nombre'),
    ('iddt', 'w.iddt'),
    ('zona', 'w.zona'),
    ('clave', 'w.clave'),
    ('tiposerv', 'w.tiposerv'),
    ('despachado', 'COUNT(d.id)'),
    ('equipo', 'w.equipo'),
    ('categcli', 'w.categcli'),
)

RA_SEARCH_EXPRESSIONS = {
    'categcli': 'w.categcli',
    'tiposerv': 'w.tiposerv',
    'folio': 'w.folio',
    'nombpta': 'c.nombre',
    'zona': 'w.zona',
    'telefono': 'CONCAT(w.centro, w.telefono)',
    'problema': 'w.problema',
    'prueba': 'w.prueba',
    'grupo': 'w.grupo',
    'demorat': RA_DEMORAT_SQL,
    'nombre': 'w.nombre',
    'direccion': 'w.direccion',
    'cl': 'w.cl',
    'cableP': 'w.cableP',
    'parP': 'w.parP',
    'terminalP': 'w.terminalP',
    'direcciontP': 'w.direcciontP',
    'cableS': 'w.cableS',
    'parS': 'w.parS',
    'terminalS': 'w.terminalS',
    'direcciontS': 'w.direcciontS',
    'telfloca': 'w.telfloca',
    'observacion': 'w.observacion',
}

RA_ORDER_EXPRESSIONS = {
    'folio': 'w.folio',
    'nombpta': 'c.nombre',
    'zona': 'w.zona',
    'problema': 'w.problema',
    'grupo': 'w.grupo',
    'iddt': 'w.iddt',
}

OS_SEARCH_FIELDS = {
    'categcli': 'categcli',
    'tiposerv': 'tiposerv',
    'servicio': 'servicio',
    'orden': 'orden',
    'oficina': 'oficina',
    'movimiento': 'clavemov',
    'estado': 'estado',
}

OS_ORDER_FIELDS = {
    'fechaor': 'fechaor',
    'orden': 'orden',
    'oficina': 'oficina',
    'servicio': 'servicio',
    'clavemov': 'clavemov',
    'estado': 'estado',
}

TP_SEARCH_FIELDS = {
    'numero': 'numero_telefonico',
    'numero_telefonico': 'numero_telefonico',
    'identificativo': 'identificativo',
    'zona': 'zona',
    'modelo': 'modelo',
    'alarma': 'codigos_de_alarma',
    'codigos_de_alarma': 'codigos_de_alarma',
    'pendientes': 'estados_pendientes',
    'estados_pendientes': 'estados_pendientes',
    'piezas': 'piezas',
    'direccion': 'direccion',
    'cerradura': 'cerradura',
    'categoria': 'categoria',
    'soporte': 'soporte',
    'fecha_averia': 'fecha_averia_sigetp',
    'fecha_averia_sigetp': 'fecha_averia_sigetp',
    'tiempo': 'tiempo',
}

TP_ORDER_FIELDS = {
    'id': 'id',
    'numero_telefonico': 'numero_telefonico',
    'zona': 'zona',
    'identificativo': 'identificativo',
    'modelo': 'modelo',
    'alarma': 'codigos_de_alarma',
    'codigos_de_alarma': 'codigos_de_alarma',
    'estados_pendientes': 'estados_pendientes',
    'categoria': 'categoria',
    'soporte': 'soporte',
}


def pending_query(table):
    return (table.despachado == None) | (table.despachado <= 0)


def contains_query(field, value):
    if field.type in ('string', 'text', 'json', 'jsonb', 'upload'):
        return field.contains(value)
    return field.cast('text').contains(value)


def numeric_query(field, op, value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    numeric = field.cast('double')
    if op == '==':
        return numeric == number
    if op == '>=':
        return numeric >= number
    if op == '<=':
        return numeric <= number
    return None


def apply_search(q, table, search_map, vars):
    field_name = vars.get('search_field')
    op = vars.get('search_op')
    value = vars.get('search_value')
    if field_name:
        for suffix in ('==', '>=', '<='):
            if field_name.endswith(suffix):
                field_name = field_name[:-2]
                if not op:
                    op = suffix
                break
    if not field_name or value is None or str(value) == '':
        return q
    attr = search_map.get(field_name)
    if not attr:
        return q
    field = table[attr]
    if attr == 'demorat' and op in ('==', '>=', '<='):
        cond = numeric_query(field, op, value)
        if cond is None:
            return q
        return q & cond
    return q & contains_query(field, str(value).lower())


def apply_dispatched(q, table, vars):
    dispatched = vars.get('dispatched')
    if dispatched is not None and str(dispatched).lower() in ('0', 'false'):
        return q & pending_query(table)
    return q


def orderby_query(
    table, order_map, default, vars, tiebreakers, default_direction='asc'
):
    order = vars.get('order')
    direction = vars.get('direction')
    if order in order_map:
        key = order
        direction = direction or 'asc'
    else:
        key = default
        direction = default_direction
    attr = order_map[key]
    field = table[attr]
    desc = str(direction).lower() == 'desc'
    exprs = [~field if desc else field]
    used = set([attr])
    for name in tiebreakers:
        if name not in used:
            exprs.append(table[name])
            used.add(name)
    return exprs


def _ra_like_pattern(value):
    escaped = str(value).lower()
    for char in ('!', '%', '_'):
        escaped = escaped.replace(char, '!' + char)
    return '%' + escaped + '%'


def _ra_search_condition(field_name, op, value):
    attr = RA_SEARCH_FIELDS.get(field_name)
    expr = RA_SEARCH_EXPRESSIONS.get(attr) if attr else None
    if not expr:
        return None, None
    if attr == 'demorat' and op in ('==', '>=', '<='):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None, None
        operator = {'==': '=', '>=': '>=', '<=': '<='}[op]
        return 'CAST({} AS DOUBLE) {} %s'.format(expr, operator), number
    return "LOWER({}) LIKE %s ESCAPE '!'".format(expr), _ra_like_pattern(value)


def _ra_pending_dispatched(vars):
    dispatched = (vars or {}).get('dispatched')
    return dispatched is not None and str(dispatched).lower() in ('0', 'false')


def _ra_from_sql():
    return (
        ' FROM wspendiente w'
        ' JOIN central c ON c.id = w.idplantas AND c.region_id = w.region'
        ' LEFT JOIN despachado d ON d.folio = w.folio'
        ' AND d.iddt = w.iddt AND d.grupo = w.grupo'
    )


def ra_base_where(area_id, vars):
    """Condiciones WHERE sobre las tablas base RA (área y búsqueda)."""
    vars = vars or {}
    clauses = []
    params = []
    if area_id is None:
        clauses.append('c.area_id IS NULL')
    else:
        clauses.append('c.area_id = %s')
        params.append(area_id)

    field_name = vars.get('search_field')
    op = vars.get('search_op')
    value = vars.get('search_value')
    if field_name:
        for suffix in ('==', '>=', '<='):
            if field_name.endswith(suffix):
                field_name = field_name[:-2]
                if not op:
                    op = suffix
                break
    if field_name and value is not None and str(value) != '':
        condition, param = _ra_search_condition(field_name, op, value)
        if condition:
            clauses.append(condition)
            params.append(param)
    return ' AND '.join(clauses), params


def ra_orderby_sql(vars):
    vars = vars or {}
    order = vars.get('order')
    direction = vars.get('direction')
    if order in RA_ORDER_FIELDS:
        key = order
        direction = direction or 'asc'
    else:
        key = 'folio'
        direction = 'desc'
    attr = RA_ORDER_FIELDS[key]
    expr = RA_ORDER_EXPRESSIONS[attr]
    desc = str(direction).lower() == 'desc'
    parts = ['{} {}'.format(expr, 'DESC' if desc else 'ASC')]
    used = set([attr])
    for name in ('folio', 'iddt'):
        if name not in used:
            parts.append('{} ASC'.format(RA_ORDER_EXPRESSIONS[name]))
            used.add(name)
    return ', '.join(parts)


def ra_reportes_query(area_id, vars, limit=None, offset=None):
    """Consulta paginada de reportes RA sobre tablas base con área primero."""
    where_sql, params = ra_base_where(area_id, vars)
    fields_sql = ', '.join(
        '{} AS `{}`'.format(expr, alias)
        for alias, expr in RA_REPORTE_FIELDS
    )
    sql = (
        'SELECT ' + fields_sql +
        _ra_from_sql() +
        ' WHERE ' + where_sql +
        ' GROUP BY w.folio, w.iddt'
    )
    if _ra_pending_dispatched(vars):
        sql += ' HAVING COUNT(d.id) = 0'
    sql += ' ORDER BY ' + ra_orderby_sql(vars)
    if limit is not None:
        sql += ' LIMIT %s OFFSET %s'
        params.extend([limit, offset or 0])
    return sql, params


def ra_reportes_total_query(area_id, vars):
    """Consulta de total de reportes RA sobre tablas base (sin la vista)."""
    where_sql, params = ra_base_where(area_id, vars)
    if _ra_pending_dispatched(vars):
        sql = (
            'SELECT COUNT(*) AS `total` FROM ('
            'SELECT w.folio, w.iddt' +
            _ra_from_sql() +
            ' WHERE ' + where_sql +
            ' GROUP BY w.folio, w.iddt'
            ' HAVING COUNT(d.id) = 0'
            ') AS filtered'
        )
    else:
        sql = (
            'SELECT COUNT(*) AS `total`'
            ' FROM wspendiente w'
            ' JOIN central c ON c.id = w.idplantas AND c.region_id = w.region'
            ' WHERE ' + where_sql
        )
    return sql, params
