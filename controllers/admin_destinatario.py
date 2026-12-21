# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from functools import wraps

from applications.dar.modules import rest

@request.restful()
def destinatarios():

    @rest.require_admin
    def GET(
        id=None,
        nombre=None,
        clave=None,
        pin=None,
        telefono=None,
        no_activo=None,
        no_area=None,
        area=None,
        territorio=None,
        smsgrupo=None,
        grupo=None,
        **vars
    ):
        def deletable(clave_reparador):
            if not clave_reparador:
                return True
            q = db.os.clave_reparador == clave_reparador
            q2 = db.reparada_ra.clave_reparador == clave_reparador
            return not (db(q).count() + db(q2).count())

        def grupos():
            res = db(db.destinatario_grupo.destinatario_id == id)._select(
                db.destinatario_grupo.grupo_id)
            return db(db.grupo.id.belongs(res)).select().as_list()

        def areas():
            res = db(db.destinatario_area.destinatario_id == id)._select(
                db.destinatario_area.area_id)
            return db(db.area.id.belongs(res)).select().as_list()

        def smsgrupos():
            res = db(db.destinatario_smsgrupo.destinatario_id == id)._select(
                db.destinatario_smsgrupo.smsgrupo_id)
            return db(db.smsgrupo.id.belongs(res)).select().as_list()

        if id:
            fds = [
                db.destinatario.id,
                db.destinatario.nombre,
                db.destinatario.apellidos,
                db.destinatario.telefono,
                db.destinatario.correo,
                db.destinatario.pin,
                db.destinatario.activo,
                db.destinatario.clave_reparador,
                db.destinatario.modified_on,
                db.destinatario.modified_by,
            ]
            destinatario = db(db.destinatario.id == id).select(*fds).first()
            if not destinatario:
                return rest.json_error(404, 'No encontrado.')
            destinatario.smsgrupos = smsgrupos()
            destinatario.grupos = grupos()
            destinatario.areas = areas()
            destinatario.deletable = deletable(destinatario.clave_reparador)
            destinatario.modified_by = destinatario.modified_by and db.usuario(destinatario.modified_by).name
            return response.json(destinatario)

        fds = [
            db.destinatarios.id,
            db.destinatarios.nombre,
            db.destinatarios.activo
        ]
        args = dict(distinct=True, orderby=~db.destinatarios.id)
        q = db.destinatarios.id > 0
        if auth.has_membership('administrador_territorial'):
            auth_user_areas = db(db.usuario_area.usuario_id == auth.user_id)._select(db.usuario_area.area_id)
            ids = db(db.destinatario_area.area_id.belongs(auth_user_areas))._select(db.destinatario_area.destinatario_id, distinct=True)
            q &= db.destinatarios.id.belongs(ids) | db.destinatarios.created_by == auth.user_id
        if nombre:
            q &= db.destinatarios.nombre.contains(nombre)
        if clave:
            q &= db.destinatarios.clave.contains(clave)
        if pin:
            q &= db.destinatarios.pin.contains(pin)
        if telefono:
            q &= db.destinatarios.telefono.contains(telefono)            
        if no_activo:
            q &= db.destinatarios.activo == False
        if no_area:
            ids = db(db.destinatario_area)._select(db.destinatario_area.destinatario_id, distinct=True)
            q &= ~db.destinatarios.id.belongs(ids)
        elif area:
            ids = db(db.destinatario_area.area_id == area)._select(db.destinatario_area.destinatario_id)
            q &= db.destinatarios.id.belongs(ids)
        elif territorio:
            area_ids = db(db.area.territorio_id == territorio)._select(db.area.id)
            ids = db(db.destinatario_area.area_id.belongs(area_ids))._select(db.destinatario_area.destinatario_id, distinct=True)
            q &= db.destinatarios.id.belongs(ids)
        if smsgrupo:
            ids = db(db.destinatario_smsgrupo.smsgrupo_id == smsgrupo)._select(db.destinatario_smsgrupo.destinatario_id)
            q &= db.destinatarios.id.belongs(ids)
        if grupo:
            ids = db(db.destinatario_grupo.grupo_id == grupo)._select(db.destinatario_grupo.destinatario_id)
            q &= db.destinatarios.id.belongs(ids)
        page, limit, is_paginated = rest.parse_pagination(vars)
        if is_paginated:
            args.update(limitby=((page - 1) * limit, page * limit))
        # return::
        data = db(q).select(*fds, **args).as_list()        
        total = db(q).count() if is_paginated else len(data)
        return rest.list_response(data, total=total, page=page, limit=limit)

    @rest.require_admin
    @Validate.destinatario_in_scope
    @Validate.destinatario_not_referenced
    def DELETE(id):
        res = db(db.destinatario.id == id).delete()
        return rest.deleted(res)

    @rest.require_admin
    @Validate.destinatario_in_scope
    def PUT(id, **vars):
        otros_destinatarios = db(db.destinatario.id != id)
        db.destinatario.correo.requires = [
            IS_EMPTY_OR(IS_EMAIL()),
            IS_NOT_IN_DB(otros_destinatarios, "destinatario.correo")
        ]
        db.destinatario.telefono.requires = IS_NOT_IN_DB(otros_destinatarios, "destinatario.telefono")
        db.destinatario.pin.requires = IS_NOT_IN_DB(otros_destinatarios, "destinatario.pin")
        db.destinatario.clave_reparador.requires = IS_NOT_IN_DB(otros_destinatarios, "destinatario.clave_reparador")

        res = db(db.destinatario.id == id).validate_and_update(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.updated(res.updated)

    @rest.require_admin
    def POST(*args, **vars):
        db.destinatario.correo.requires = IS_EMPTY_OR(IS_EMAIL())
        res = db.destinatario.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.created(res.id)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def areas():

    @rest.require_admin
    def POST(*args, **vars):
        res = db.destinatario_area.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.created(res.id)

    @rest.require_admin
    def DELETE(*args, **vars):
        def end_asignacion(destinatario_id, area_id):
            left = [
                db.central.on((db.asignacion.central_id == db.central.id) &
                              (db.asignacion.region_id == db.central.region_id)),
                db.zona.on(db.asignacion.zona_id == db.zona.id)
            ]
            q = db.asignacion.destinatario_id == destinatario_id
            q &= db.asignacion.termina == None
            q &= ((db.central.area_id == area_id) |
                  (db.zona.area_id == area_id))
            ids = [r.id for r in db(q).select(db.asignacion.id, left=left)]
            db(db.asignacion.id.belongs(ids)).update(termina=request.now)

        def end_asignacion_tp(destinatario_id, area_id):
            q = db.asignacion_tp.zona_id == db.zona_tp.id
            q &= db.zona_tp.area_id == area_id
            q &= db.asignacion_tp.termina == None
            q &= db.asignacion_tp.destinatario_id == destinatario_id
            ids = [r.id for r in db(q).select(db.asignacion_tp.id)]
            db(db.asignacion_tp.id.belongs(ids)).update(termina=request.now)

        q = db.destinatario_area.destinatario_id == vars['destinatario_id']
        q &= db.destinatario_area.area_id == vars['area_id']
        res = db(q).delete()
        if res:
            end_asignacion(vars['destinatario_id'], vars['area_id'])
            end_asignacion_tp(vars['destinatario_id'], vars['area_id'])
        return rest.deleted(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def smsgrupos():

    @rest.require_admin
    def POST(*args, **vars):
        res = db.destinatario_smsgrupo.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.created(res.id)

    @rest.require_admin
    def DELETE(*args, **vars):
        q = db.destinatario_smsgrupo.destinatario_id == vars['destinatario_id']
        q &= db.destinatario_smsgrupo.smsgrupo_id == vars['smsgrupo_id']
        res = db(q).delete()
        return rest.deleted(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def grupos():

    @rest.require_admin
    def POST(*args, **vars):
        res = db.destinatario_grupo.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.created(res.id)

    @rest.require_admin
    def DELETE(*args, **vars):
        q = db.destinatario_grupo.destinatario_id == vars['destinatario_id']
        q &= db.destinatario_grupo.grupo_id == vars['grupo_id']
        res = db(q).delete()
        return rest.deleted(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


class Validate:

    @staticmethod
    def admin(fn):
        return rest.require_admin(fn)

    @staticmethod
    def destinatario_not_referenced(fn):
        @wraps(fn)
        def run(*k, **kw):
            id = k[0] if k else kw.get('id')
            clave_reparador, destinatario = False, db.destinatario(id)
            if destinatario:
                clave_reparador = destinatario.clave_reparador
            else:
                return rest.json_error(404, 'No encontrado.')
            if clave_reparador:
                q = db.os.clave_reparador == clave_reparador
                q2 = db.reparada_ra.clave_reparador == clave_reparador
                if db(q).count() + db(q2).count():
                    return rest.json_error(
                        405, 'Una regla de integridad impidió realizar esta acción.')
            return fn(*k, **kw)

        return run

    @staticmethod
    def destinatario_in_scope(fn):
        @wraps(fn)
        def run(*k, **kw):
            if auth.has_membership('administrador_territorial'):
                id = k[0] if k else kw.get('id')
                auth_user_areas = db(db.usuario_area.usuario_id == auth.user_id)._select(
                    db.usuario_area.area_id)
                q = db.destinatario_area.area_id.belongs(auth_user_areas)
                q &= db.destinatario_area.destinatario_id == id
                c = db(q).count()
                if not c:
                    has_area = db(db.destinatario_area.destinatario_id == id).count() > 0
                    target = db.destinatario(id)
                    if (target is None or has_area or
                            target.created_by != auth.user_id):
                        return rest.json_error(403, 'Forbidden.')
            return fn(*k, **kw)

        return run
