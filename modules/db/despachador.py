# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest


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

OS_SEARCH_FIELDS = {
    'categcli': 'categcli',
    'tiposerv': 'tiposerv',
    'servicio': 'servicio',
    'orden': 'orden',
    'oficina': 'oficina',
    'movimiento': 'movimiento',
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
