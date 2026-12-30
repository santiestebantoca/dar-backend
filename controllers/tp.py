# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest
from applications.dar.modules.db.dto import to_named_rows


"""
DAR Model:
territorio: PK (id[SIPREC]), FK (provincia_id, ...)
area (not in SIPREC nither SIGETP model): PK (id), FK (territorio, sigetp_ct_di)
zona_tp: PK (id[SIGETP]), FK (area)
// there are some other important entities 
grupo: PK (id)
smsgrupo: PK (id)
destinatario: PK (id)
destinatario_area: PK (id), FK (destinatario_id, area_id)
destinatario_grupo: PK (id), FK (destinatario_id, grupo_id)
destinatario_smsgrupo: PK (id), FK (destinatario_id, smsgrupo_id)
//
asignacion_tp: PK (id), FK (destinatario, zona_tp)
despachado_tp: PK (id), Index (telefono, averia_id)
"""

"""
pgsql://10.230.255.15:5432/sigetp/sch_dar.v_dar_averias_pendientes (relevant data fields):
id: report identifier, corresponds to `tpprocesado`.`id`, `despachado_tp`.`averia_id`
estados_pendientes: report status
id_ct: corresponds to `area`.`sigetp_ct_id`       (1)
id_zona: corresponds to `asignacion_tp`.`zona_id` (2)

Important: (averia_id, telefono) is the dispatch case identifier

(1) to asociate a report with an area
(2) this field is not store in `tppendiente`, it is only for php scripts use
"""


@request.restful()
def zonas():
    @rest.require_membership('despachador')
    def GET(area_id=None):
        data = db(db.zona_tp.area_id == area_id).select()
        return rest.list_response(data)
    
    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def asignaciones():  # TODO: Check all this API. It is in the old pattern
    @rest.require_membership('despachador')
    def GET(area_id=None):
        usuario = auth.user_id
        rows = db.executesql(
            'call asignaciones_tp({}, {})'.format(area_id, usuario))
        data = to_named_rows(rows, [
            'id', 'destinatario_id', 'zona_id', 'comienza', 'created_by'])
        return rest.list_response(data)

    @rest.require_membership('despachador')
    def POST(destinatario_id=None, zona_id=None):
        create_by = auth.user_id
        res = db.executesql('call asignar_tp({}, {}, {})'.format(
            destinatario_id, zona_id, create_by))[0][0]
        return rest.created(res)

    @rest.require_membership('despachador')
    def DELETE(id):
        db.executesql(
            'call terminar_asignacion_tp({},{})'.format(id, auth.user_id))
        return rest.updated(1)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def reportes():
    @rest.require_membership('despachador')
    def GET(area_id=None, **vars):
        from applications.dar.modules.db.despachador import (
            apply_search,
            apply_dispatched,
            orderby_query,
            TP_SEARCH_FIELDS,
            TP_ORDER_FIELDS
        )

        fds = [
            db.tppendiente_area.id,
            db.tppendiente_area.identificativo,
            db.tppendiente_area.numero_telefonico,
            db.tppendiente_area.modelo,
            db.tppendiente_area.categoria,
            db.tppendiente_area.cerradura,
            db.tppendiente_area.codigos_de_alarma,
            db.tppendiente_area.estados_pendientes,
            db.tppendiente_area.tiempo,
            db.tppendiente_area.direccion,
            db.tppendiente_area.soporte,
            db.tppendiente_area.fecha_averia_sigetp,
            db.tppendiente_area.zona,
            db.tppendiente_area.piezas,
            db.tppendiente_area.despachado,
        ]
        area_q = db.tppendiente_area.area_id == area_id
        q = apply_search(area_q, db.tppendiente_area, TP_SEARCH_FIELDS, vars)
        q = apply_dispatched(q, db.tppendiente_area, vars)
        args = dict(
            distinct=True,
            orderby=orderby_query(
                db.tppendiente_area, TP_ORDER_FIELDS, 'id', vars, ['id'], 'desc'
            )
        )
        page, limit, is_paginated = rest.parse_pagination(vars)
        if is_paginated:
            args.update(limitby=((page - 1) * limit, page * limit))
        # return::
        data = db(q).select(*fds, **args).as_list()        
        total = db(q).count() if is_paginated else len(data)
        return rest.list_response(data, total=total, page=page, limit=limit)
        
    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def reportes_contadores():
    @rest.require_membership('despachador')
    def GET(area_id=None):
        from applications.dar.modules.db.despachador import pending_query

        area_q = db.tppendiente_area.area_id == area_id
        total = db(area_q).count()
        no_despachados = db(area_q & pending_query(db.tppendiente_area)).count()
        return response.json(dict(
            total=total,
            dispatched=total - no_despachados,
            notDispatched=no_despachados,
        ))

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def despachado():
    @rest.require_membership('despachador')
    def GET(averia_id=None):
        """
        (averia_id)
        returns:: telefono, anombre, despachador, enfecha, buzon_desahabilitado
        """
        rows = db(
            db.despachado_tp.averia_id == averia_id
        ).select(
            db.despachado_tp.telefono,
            db.despachado_tp.anombre,
            db.despachado_tp.enfecha,
            db.despachado_tp.despachador,
            db.despachado_tp.buzon_deshabilitado,
            db.despachado_tp.confirmacion_entrega
        )
        res = {}
        for row in rows:
            fecha = dict(
                enfecha=row.enfecha,
                despachador=row.despachador,
                buzon_deshabilitado=row.buzon_deshabilitado,
                recibo=row.confirmacion_entrega
            )
            if not row.telefono in res:
                res[row.telefono] = dict(
                    anombre=row.anombre,
                    days=row.days,
                    telefono=row.telefono,
                    fechas=[fecha]
                )
            else:
                res[row.telefono]['fechas'] += [fecha]
                if row.days < res[row.telefono]['days']:
                    res[row.telefono]['days'] = row.days
        return response.json(list(res.values()))

    @rest.require_membership('despachador')
    def PUT(averia_id=None, telefono=None):
        res = db(
            (db.despachado_tp.averia_id == averia_id) &
            (db.despachado_tp.telefono == telefono)
        ).update(buzon_deshabilitado=True)
        return rest.updated(res)

    @rest.require_membership('despachador')
    def POST(**vars):
        """
        This function uses the API "http://10.30.12.8/api/despachar_tp.php"
        (API url_tp configuration in appconfig.ini)
        API:
        ::does:
        1. Gets the report data from SIGETP sch_dar.v_dar_averias_pendientes
        2. Generates message (text) and sends SMS to 'telefono'
        3. Updates dar.despachado_tp
        ::params:
        id,                          // reporte
        telefono, nombre             // destinatario
        despachador                  // despachador (= auth.user.username)
        ::returns:
        successful dispatch
        ? 1
        : 0
        """
        from urllib.request import urlopen
        from urllib.parse import urlencode
        vars['despachador'] = auth.user.username
        url = myconf.get('api_tp.despachar')
        data_encode = urlencode(vars).encode()  # to binary
        with urlopen(url, data_encode) as res:  # using POST method
            binary = res.read()
            return response.json(binary.decode())  # to str

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
