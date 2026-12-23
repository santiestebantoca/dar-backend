# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest


@request.restful()
def pending():

    @rest.require_login_destinatario
    def GET(atelefono=None):
        _atelefono = atelefono or auth.user.telefono
        ra = db(
            (db.wspendiente_central_despachado.atelefono == _atelefono) &
            (db.wspendiente_central_despachado.buzon_deshabilitado != True)
        ).count(distinct=db.wspendiente_central_despachado.folio)
        tp = db(
            (db.tppendiente_area_despachado.atelefono == _atelefono) &
            (db.tppendiente_area_despachado.buzon_deshabilitado != True)
        ).count(distinct=db.tppendiente_area_despachado.id)
        return response.json(dict(ra=ra, tp=tp))

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def asignaciones():

    @rest.require_login_destinatario
    def GET(destinatario_id=None):
        _destinatario_id = destinatario_id or auth.user.id
        ra = db(db.asignacion_destinatario.destinatario_id == _destinatario_id).select(
            db.asignacion_destinatario.territorio,
            db.asignacion_destinatario.area,
            db.asignacion_destinatario.zona,
            db.asignacion_destinatario.central,
        )
        tp = db(db.asignacion_tp_destinatario.destinatario_id == _destinatario_id).select(
            db.asignacion_tp_destinatario.territorio,
            db.asignacion_tp_destinatario.area,
            db.asignacion_tp_destinatario.zona,
        )
        return response.json(dict(ra=ra, tp=tp))

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def claves():

    @rest.require_login_destinatario
    def GET():
        data = db(db.clave_cierre).select(
            db.clave_cierre.id,
            db.clave_cierre.clave,
            db.clave_cierre.tipo_clave,
            db.clave_cierre.descripcion,
        )
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def materiales():

    @rest.require_login_destinatario
    def GET():
        data = db(db.material).select()
        return response.json(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
