# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from functools import wraps

from applications.dar.modules import rest


@request.restful()
def zonas():

    @rest.require_admin
    def GET(
        id=None,
        nombre=None,
        descripcion=None,
        area=None,
        territorio=None,
        **vars
    ):
        if id:
            zona = db.zona(id)
            if not zona:
                return rest.json_error(404, 'No encontrado.')
            zona.area = db.area(zona.area_id)
            if zona.area:
                territorio = db.territorio(zona.area.territorio_id)
                zona.area.territorio = territorio.nombre if territorio else ''
            zona.modified_by = zona.modified_by and db.usuario(zona.modified_by).name
            return response.json(zona)
        
        fds = [
            db.zona.id,
            db.zona.nombre,
            db.zona.descripcion
        ]
        args = dict(distinct=True, orderby=~db.zona.id)
        q = db.zona.id > 0
        if auth.has_membership('administrador_territorial'):
            auth_user_areas = db(db.usuario_area.usuario_id == auth.user_id)._select(db.usuario_area.area_id)
            q &= db.zona.area_id.belongs(auth_user_areas)
        if nombre:
            q &= db.zona.nombre.contains(nombre)
        if descripcion:
            q &= db.zona.descripcion.contains(descripcion)
        if area:
            q &= db.zona.area_id == area
        elif territorio:
            q &= db.zona.area_id == db.area.id
            q &= db.area.territorio_id == territorio
        page, limit, is_paginated = rest.parse_pagination(vars)
        if is_paginated:
            args.update(limitby=((page - 1) * limit, page * limit))
        # return::
        data = db(q).select(*fds, **args).as_list()        
        total = db(q).count() if is_paginated else len(data)
        return rest.list_response(data, total=total, page=page, limit=limit)       

    @rest.require_admin
    @Validate.zona_in_scope
    def DELETE(id):
        res = db(db.zona.id == id).delete()
        return rest.deleted(res)

    @rest.require_admin
    @Validate.zona_in_scope
    def PUT(id, **vars):
        res = db(db.zona.id == id).validate_and_update(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.updated(res.updated)

    @rest.require_admin
    @Validate.area_in_scope
    def POST(**vars):
        res = db.zona.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.created(res.id)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


class Validate:

    @staticmethod
    def admin(fn):
        return rest.require_admin(fn)

    @staticmethod
    def area_in_scope(fn):
        @wraps(fn)
        def run(*k, **kw):
            if auth.has_membership('administrador_territorial'):
                area_id = kw.get('area_id')
                if area_id is not None:
                    q = db.usuario_area.area_id == area_id
                    q &= db.usuario_area.usuario_id == auth.user_id
                    if not db(q).count():
                        return rest.json_error(403, 'Forbidden.')
            return fn(*k, **kw)

        return run

    @staticmethod
    def zona_in_scope(fn):
        @wraps(fn)
        def run(*k, **kw):
            if auth.has_membership('administrador_territorial'):
                id = k[0] if k else kw.get('id')
                q = db.usuario_area.area_id == db.zona.area_id
                q &= db.zona.id == id
                q &= db.usuario_area.usuario_id == auth.user_id
                if not db(q).count():
                    return rest.json_error(403, 'Forbidden.')
            return fn(*k, **kw)

        return run
