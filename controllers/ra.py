# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest
from applications.dar.modules.db.dto import to_named_rows


"""
DAR Model:
provincia (not in SIPREC model): PK (id)  // What is that for?
region: PK (id[SIPREC])
territorio: PK (id[SIPREC]), FK (provincia_id, region_id)
area (not in SIPREC model): PK (id), FK (territorio_id)
central: PK (id[SIPREC], region_id), FK (area_id, region_id)
zona: PK (id), FK (area_id)
// there are some other important entities 
grupo: PK (id)
smsgrupo: PK (id)
destinatario: PK (id)
destinatario_area: PK (id), FK (destinatario_id, area_id)
destinatario_grupo: PK (id), FK (destinatario_id, grupo_id)
destinatario_smsgrupo: PK (id), FK (destinatario_id, smsgrupo_id)
//
asignacion: PK (id), FK (destinatario_id, zona_id, [central_id, region_id])
despachado: PK (id), Index (telefono, folio, iddt, grupo)
"""

"""
Webservice::Pendientes (data fields):
folio: report identifier
grupo: corresponds to `grupo`.`nombre`
centro + telefono: reported service (E.g. 33 + 200531)
idplantas: correspond to `central`.`id`
idcentel: (we don't use it at all, so it is not in DAR model)
iddt: correspond to `territorio`.`id` /* iddt comes in a two digits format, e.g. 04 */
zona: corresponds to `zona`.`nombre`
region: correspond to `region`.`id`

Important: (folio, iddt, grupo) is the dispatch case identifier

Cuando creo una asignación, inserto en asignacion...
x central/
  destinatario_id = destinatario.id (I)
  central_id = central.id (S)
  region_id = central.region_id (S)
  
x zona/
  destinatario_id = destinatario.id (I)
  zona_id = zona.id (I)
  

| zona |- id (I)
       |- nombre (S)
       |- area_id (I) <-> | area |- id (I)
                                 |- territorio_id (S) <-> | territorio |- id (S)
                                                                       |- region_id (S)
                                                                       |- provincia_id (S) [no se usa]
| central |- id (S)
          |- region_id (S)
          |- area_id (S)
"""


@request.restful()
def zonas():
    @rest.require_membership('despachador')
    def GET(area_id=None):
        data = db(db.zona.area_id == area_id).select(db.zona.id, db.zona.nombre, db.zona.descripcion, db.zona.area_id)
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def centrales():
    @rest.require_membership('despachador')
    def GET(area_id=None):
        rows = db(db.central.area_id ==area_id).select()
        data = to_named_rows(rows)
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def asignaciones():

    @rest.require_membership('despachador')
    def GET(area_id=None):
        usuario = auth.user_id
        rows = db.executesql('call asignaciones({}, {})'.format(area_id, usuario))
        data = to_named_rows(rows, [
            'id', 'destinatario_id', 'zona_id', 'central_id', 'region_id',
            'comienza', 'created_by'])
        return rest.list_response(data)

    @rest.require_membership('despachador')
    def POST(destinatario_id=None, zona_id='NULL', central_id='NULL', region_id='NULL'):
        if not destinatario_id:
            return rest.validation_error(dict(destinatario_id='No puede estar vacío.'))
        create_by = auth.user_id
        res = db.executesql('call asignar({}, {}, {}, {}, {})'.format(
            destinatario_id, zona_id, central_id, region_id, create_by))[0][0]
        return rest.created(res)

    @rest.require_membership('despachador')
    def DELETE(id):
        db.executesql(
            'call terminar_asignacion({},{})'.format(id, auth.user_id))
        return rest.updated(1)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def reportes():
    @rest.require_membership('despachador')
    def GET(area_id=None, **vars):
        from applications.dar.modules.db.despachador import (
            ra_reportes_query,
            ra_reportes_total_query,
        )

        page, limit, is_paginated = rest.parse_pagination(vars)
        limit_by = limit if is_paginated else None
        offset = (page - 1) * limit if is_paginated else None
        sql, params = ra_reportes_query(area_id, vars, limit=limit_by, offset=offset)
        data = db.executesql(sql, params, as_dict=True)
        if is_paginated:
            total_sql, total_params = ra_reportes_total_query(area_id, vars)
            total = int(db.executesql(total_sql, total_params)[0][0])
        else:
            total = len(data)
        return rest.list_response(data, total=total, page=page, limit=limit)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def reportes_contadores():
    @rest.require_membership('despachador')
    def GET(area_id=None):
        from applications.dar.modules.db.despachador import ra_reportes_total_query

        total_sql, total_params = ra_reportes_total_query(area_id, {})
        total = int(db.executesql(total_sql, total_params)[0][0])
        pending_sql, pending_params = ra_reportes_total_query(
            area_id, dict(dispatched=0))
        no_despachados = int(db.executesql(pending_sql, pending_params)[0][0])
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
    def GET(folio=None, iddt=None, grupo=None):
        """
        (folio, iddt, grupo)
        returns:: telefono, anombre, despachador, enfecha, buzon_desahabilitado
        """
        rows = db(
            (db.despachado.folio == folio)
            & (db.despachado.iddt == iddt)
            & (db.despachado.grupo == grupo)
        ).select(
            db.despachado.telefono,
            db.despachado.anombre,
            db.despachado.enfecha,
            db.despachado.despachador,
            db.despachado.buzon_deshabilitado,
            db.despachado.confirmacion_entrega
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
    def PUT(folio=None, iddt=None, telefono=None):
        res = db(
            (db.despachado.folio == folio)
            & (db.despachado.iddt == iddt)
            & (db.despachado.telefono == telefono)
        ).update(buzon_deshabilitado=True)
        return rest.updated(res)

    @rest.require_membership('despachador')
    def POST(**vars):
        """
        This function uses the API "http://10.30.12.8/api/despachar.php"
        (API url configuration in appconfig.ini)
        API:
        ::does:
        1. Gets the report data from dar.wspendientes_central (<=> SIPREC Webservice Pendientes)
        2. Generates message (text) and sends SMS to 'telefono'
        3. Updates dar.despachado
        ::params:
        folio, grupo, iddt,          // reporte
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
        url = myconf.get('api_ra_reportes.despachar')
        data_encode = urlencode(vars).encode()  # to binary
        with urlopen(url, data_encode) as res:  # using POST method
            binary = res.read()
            return response.json(binary.decode())  # to str
    

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def ordenes():
    @rest.require_membership('despachador')
    def GET(area_id=None, **vars):
        from applications.dar.modules.db.despachador import (
            apply_search,
            apply_dispatched,
            orderby_query,
            OS_SEARCH_FIELDS,
            OS_ORDER_FIELDS
        )

        fds = [db.wsordeneserv_central.ALL]
        area_q = db.wsordeneserv_central.area_id == area_id
        q = apply_search(area_q, db.wsordeneserv_central, OS_SEARCH_FIELDS, vars)
        q = apply_dispatched(q, db.wsordeneserv_central, vars)
        args = dict(
            distinct=True,
            orderby=orderby_query(
                db.wsordeneserv_central, OS_ORDER_FIELDS, 'orden', vars, ['orden'], 'desc'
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
def despachado_os():

    @rest.require_membership('despachador')
    def GET(idorden=None, idregion=None):
        """
        (idorden, idregion)
        returns:: telefono, anombre, despachador, enfecha, buzon_desahabilitado
        """
        rows = db(
            (db.despachado_os.idorden == idorden)
            & (db.despachado_os.idregion == idregion)
        ).select(
            db.despachado_os.telefono,
            db.despachado_os.anombre,
            db.despachado_os.enfecha,
            db.despachado_os.despachador,
            db.despachado_os.buzon_deshabilitado,
            db.despachado_os.confirmacion_entrega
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
    def PUT(idorden=None, idregion=None, telefono=None):
        res = db(
            (db.despachado_os.idorden == idorden)
            & (db.despachado_os.idregion == idregion)
            & (db.despachado_os.telefono == telefono)
        ).update(buzon_deshabilitado=True)
        return rest.updated(res)

    @rest.require_membership('despachador')
    def POST(**vars):
        """
        This function uses the API "http://10.30.12.8/api/despachar_os.php"
        (API url configuration in appconfig.ini)
        API:
        ::does:
        1. Gets the report data from dar.wsordeneserv_central (<=> SIPREC Webservice OrdeneServ)
        2. Generates message (text) and sends SMS to 'telefono'
        3. Updates dar.despachado_os
        ::params:
        idorden, idregion,           // orden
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
        url = myconf.get('api_ra_ordenes.despachar')
        data_encode = urlencode(vars).encode()  # to binary
        with urlopen(url, data_encode) as res:  # using POST method
            binary = res.read()
            return response.json(binary.decode())  # to str

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
