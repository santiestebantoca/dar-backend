# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest


@request.restful()
def reportes():
    """
    Like in tp/reportes but filtering by 'atelefono'
    """
    @rest.require_login_destinatario
    def GET(
        atelefono=None,
        **vars
    ):
        _atelefono = atelefono or auth.user.telefono
        fds = [
            db.tppendiente_area_despachado.id,
            db.tppendiente_area_despachado.identificativo,
            db.tppendiente_area_despachado.numero_telefonico,
            db.tppendiente_area_despachado.modelo,
            db.tppendiente_area_despachado.categoria,
            db.tppendiente_area_despachado.cerradura,
            db.tppendiente_area_despachado.codigos_de_alarma,
            db.tppendiente_area_despachado.estados_pendientes,
            db.tppendiente_area_despachado.tiempo,
            db.tppendiente_area_despachado.direccion,
            db.tppendiente_area_despachado.soporte,
            db.tppendiente_area_despachado.fecha_averia_sigetp,
        ]
        args = dict(distinct=True, orderby=~db.tppendiente_area_despachado.id)
        q = db.tppendiente_area_despachado.atelefono == _atelefono
        # q &= db.tppendiente_area_despachado.buzon_deshabilitado != True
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
def reporte():
    @rest.require_login_destinatario
    def GET(id=None, **vars):
        """
        If `id` doesn't exist it returns:: HTTP 400 Bad Request
        """
        from urllib.request import urlopen
        import ssl
        from json import load
        context = ssl._create_unverified_context()
        url = myconf.get('api_tp.operaciones') + '/' + id + '/'
        try:
            with urlopen(url, context=context) as res:
                data = load(res)
        except: 
            data = {}
        return response.json(data)
    
    @rest.require_login_destinatario
    def PUT(id=None, **vars):
        from urllib.request import urlopen, Request
        import ssl
        from json import load
        context = ssl._create_unverified_context()
        url = myconf.get('api_tp.operaciones') + '/' + id + '/'
        req = Request(url, method='PUT')
        with urlopen(req, context=context) as res:
            data = load(res)
        return response.json(data)
    
    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def options():
    @rest.require_login_destinatario
    def GET(id=None, **vars):
        """
        Remote API returns (json)::
        {
            name, description, parses,
            actions: {
                PUT: {
                    ...,
                    estados: {..., type, label, choices: [...]}, // Show in `Pendiente` UI
                    mantenimiento: {..., type, label, choices: [...]}, // Show in `Mantenimiento` UI
                    clave_trabajador: {..., type, label, choices: [
                        {display_name: 'AH0001', value: '1529' },
                        ...
                        ]
                    }, // Backend logic from login user
                    cierre: {..., type: boolean}, // Frontend logic from `averia`.`borrado_de_alarma` 
                    piezas_pendientes: {..., type, label, choices: [...]} // Show in `Pendiente` UI
                    piezas_cierre: {..., type, label, choices: [...]} // Show in `Cierre` UI
                    piezas_mtto: {..., type, label, choices: [...]} // Show in `Mtto` UI
                }
            }
        }
        """
        from urllib.request import urlopen, Request
        import ssl
        from json import load
        context = ssl._create_unverified_context()
        url = myconf.get('api_tp.operaciones') + '/' + id +'/'
        req = Request(url, method='OPTIONS')
        with urlopen(req, context=context) as res:
            data = load(res)
        res = {}
        if ('actions' in data):
            res = dict(
                estados=data['actions']['PUT']['estados']['choices'],
                mantenimiento=data['actions']['PUT']['mantenimiento']['choices'],
                piezas_pendientes=data['actions']['PUT']['piezas_pendientes']['choices'],
                piezas_cierre=data['actions']['PUT']['piezas_cierre']['choices'],
                piezas_mtto=data['actions']['PUT']['piezas_mtto']['choices'],
            )
        return response.json(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
