# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'


def limitby(vars):
    min, max = vars.limit.split(',')
    return (int(min), int(max))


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
    field_name = vars.search_field
    op = vars.search_op
    value = vars.search_value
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
    dispatched = vars.dispatched
    if dispatched is not None and str(dispatched).lower() in ('0', 'false'):
        return q & pending_query(table)
    return q


def orderby_query(
    table, order_map, default, vars, tiebreakers, default_direction='asc'
):
    if vars.order in order_map:
        key = vars.order
        direction = vars.direction or 'asc'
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


def where_sql(db, q, table):
    sql = db(q)._select(table._id if table._id else table[table._primarykey[0]])
    where = sql.split(' WHERE ', 1)[1].rstrip(';')
    return where


def report_counts(db, table, area_q, filtered_q, pending_q, pk):
    t = db[table]
    area_where = where_sql(db, area_q, t)
    filter_where = where_sql(db, filtered_q, t)
    pending_where = where_sql(db, pending_q, t)

    def key_expr(where):
        return ', '.join(
            'CASE WHEN %s THEN %s.%s END' % (where, table, attr)
            for attr in pk
        )

    def plain_expr():
        return ', '.join('%s.%s' % (table, attr) for attr in pk)

    sql = (
        'SELECT COUNT(DISTINCT %s), COUNT(DISTINCT %s), COUNT(DISTINCT %s) '
        'FROM %s WHERE %s'
    ) % (
        key_expr(filter_where),
        plain_expr(),
        key_expr(pending_where),
        table,
        area_where,
    )
    row = db.executesql(sql)[0]
    return dict(total=row[0], counts=dict(all=row[1], notDispatched=row[2]))


def reportes_ra(db, auth, vars):
    """
    returns::
    """
    left = False
    t = db.wspendiente_central
    fds = [
        t.folio,
        t.telefono,
        t.nombre,
        t.direccion,
        t.cl,
        t.cableP,
        t.parP,
        t.terminalP,
        t.direcciontP,
        t.cableS,
        t.parS,
        t.terminalS,
        t.direcciontS,
        t.inicio,
        t.fin,
        t.problema,
        t.prueba,
        t.grupo,
        t.demorat,
        t.observacion,
        t.telfloca,
        t.nombpta,
        t.iddt,
        t.zona,
        t.clave,
        t.tiposerv,
        t.despachado,
        t.equipo,
        t.categcli,  # Para filtro LIMITADOS (LM)
    ]
    area_q = t.folio == 0
    if vars.area_id:
        area_q = t.area_id == vars.area_id
    q = apply_search(area_q, t, RA_SEARCH_FIELDS, vars)
    q = apply_dispatched(q, t, vars)
    args = dict(
        distinct=True,
        orderby=orderby_query(
            t, RA_ORDER_FIELDS, 'folio', vars, ['folio', 'iddt'], 'desc'
        )
    )
    vars.limit and args.update(limitby=limitby(vars))
    # return::
    sql = db(q)._select(*fds, left=left, **args)
    rows = db.executesql(sql)
    summary = report_counts(
        db, 'wspendiente_central', area_q, q, area_q & pending_query(t),
        ['folio', 'iddt']
    )
    return dict(data=rows, total=summary['total'], counts=summary['counts'])


def reportes_tp(db, auth, vars):
    """
    returns::
    """
    left = False
    t = db.tppendiente_area
    fds = [
        t.id,
        t.identificativo,
        t.numero_telefonico,
        t.modelo,
        t.categoria,
        t.cerradura,
        t.codigos_de_alarma,
        t.estados_pendientes,
        t.tiempo,
        t.direccion,
        t.soporte,
        t.fecha_averia_sigetp,
        t.zona,
        t.piezas,
        t.despachado,
    ]
    area_q = t.id == 0
    if vars.area_id:
        area_q = t.area_id == vars.area_id
    q = apply_search(area_q, t, TP_SEARCH_FIELDS, vars)
    q = apply_dispatched(q, t, vars)
    args = dict(
        distinct=True,
        orderby=orderby_query(
            t, TP_ORDER_FIELDS, 'id', vars, ['id']
        )
    )
    vars.limit and args.update(limitby=limitby(vars))
    # return::
    sql = db(q)._select(*fds, left=left, **args)
    rows = db.executesql(sql)
    summary = report_counts(
        db, 'tppendiente_area', area_q, q, area_q & pending_query(t), ['id']
    )
    return dict(data=rows, total=summary['total'], counts=summary['counts'])
