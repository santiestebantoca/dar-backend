# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest


@request.restful()
def reportes():

    @rest.require_login
    def GET(atelefono=None, **vars):
        fds = [
            db.wspendiente_central_despachado.folio,
            db.wspendiente_central_despachado.telefono,
            db.wspendiente_central_despachado.nombre,
            db.wspendiente_central_despachado.direccion,
            db.wspendiente_central_despachado.cl,
            db.wspendiente_central_despachado.cableP,
            db.wspendiente_central_despachado.parP,
            db.wspendiente_central_despachado.terminalP,
            db.wspendiente_central_despachado.direcciontP,
            db.wspendiente_central_despachado.cableS,
            db.wspendiente_central_despachado.parS,
            db.wspendiente_central_despachado.terminalS,
            db.wspendiente_central_despachado.direcciontS,
            db.wspendiente_central_despachado.inicio,
            db.wspendiente_central_despachado.fin,
            db.wspendiente_central_despachado.problema,
            db.wspendiente_central_despachado.prueba,
            db.wspendiente_central_despachado.grupo,
            db.wspendiente_central_despachado.demorat,
            db.wspendiente_central_despachado.observacion,
            db.wspendiente_central_despachado.telfloca,
        ]
        args = dict(distinct=True, orderby=~db.wspendiente_central_despachado.folio)
        if atelefono:
            q = db.wspendiente_central_despachado.atelefono == atelefono
        else:
            q = db.wspendiente_central_despachado.atelefono == auth.user.telefono
        # q &= db.wspendiente_central_despachado.buzon_deshabilitado != True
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
def cierre():
    """
    Remote API (that uses SIPREC Web Service)
    params::
        folio, clave_cierre, clave_reparador, caller
    return::
        ws                                     
        ---------------------------------------
        Clave Cierre, No Existe
        Folio No Existe o No ha sido Asignado
        Clave Operador, No Existe
        CIERRE PARCIAL
        CIERRE TOTAL

        ** On remote API error, the reponse is an large html 
    """
    @rest.require_login
    def POST(*args, **vars):
        from urllib.request import urlopen
        from urllib.parse import urlencode
        vars['clave_reparador'] = auth.user.clave_reparador
        vars['caller'] = auth.user.telefono
        try:
            url = myconf.get('api_ra_reportes.cerrar')
            data_encode = urlencode(vars).encode()  # to binary
            with urlopen(url, data_encode) as res:  # using POST method
                msg = res.read().decode()  # to str
                message = msg.strip() if len(msg) < 40 else 'Error no especificado'
                accepted = message in ['CIERRE TOTAL', 'CIERRE PARCIAL']
        except:
            message = 'Error de conexión con la API'
            accepted = False
        return response.json({'accepted':accepted, 'message':message})

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
