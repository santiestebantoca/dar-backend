# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from functools import wraps

from applications.dar.modules import rest


@request.restful()
def user():

    @rest.require_admin
    def GET(
        id=None,
        name=None,
        no_area=None,
        area=None,
        territorio=None,
        blocked=None,
        group=None,
        **vars
    ):
        def deletable():
            q = db.asignacion.created_by == id
            q |= db.asignacion.modified_by == id
            q2 = db.asignacion_tp.created_by == id
            q2 |= db.asignacion_tp.modified_by == id
            return not (db(q).count() + db(q2).count())

        def grupos():
            res = db(db.usuario_grupo.usuario_id == id)._select(
                db.usuario_grupo.grupo_id)
            return db(db.grupo.id.belongs(res)).select().as_list()

        def areas():
            res = db(db.usuario_area.usuario_id == id)._select(
                db.usuario_area.area_id)
            return db(db.area.id.belongs(res)).select().as_list()

        if id:
            fds = [
                db.auth_user.id,
                db.auth_user.first_name,
                db.auth_user.last_name,
                db.auth_user.username,
                db.auth_user.email,
                db.auth_user.registration_key,
                db.auth_user.modified_by,
                db.auth_user.modified_on
            ]
            usuario = db(db.auth_user.id == id).select(*fds).first()
            if not usuario:
                return rest.json_error(404, 'No encontrado.')
            usuario.areas = areas()
            usuario.grupos = grupos()
            usuario.deletable = deletable()
            usuario.modified_by = usuario.modified_by and db.usuario(usuario.modified_by).name
            return response.json(usuario)
        
        fds = [
            db.usuario.id,
            db.usuario.name,
            db.usuario.registration_key,
        ]
        args = dict(distinct=True, orderby=~db.usuario.id)
        q = db.usuario.id > 0
        if auth.has_membership('administrador_territorial'):        
            auth_user_areas = db(db.usuario_area.usuario_id == auth.user_id)._select(db.usuario_area.area_id)
            ids = db(db.usuario_area.area_id.belongs(auth_user_areas))._select(db.usuario_area.usuario_id, distinct=True)
            q &= db.usuario.id.belongs(ids) | db.usuario.created_by == auth.user_id
        if name:
            q &= db.usuario.name.contains(name)
        if no_area:
            ids = db(db.usuario_area)._select(db.usuario_area.usuario_id, distinct=True)
            q &= ~db.usuario.id.belongs(ids)
        elif area:
            ids = db(db.usuario_area.area_id == area)._select(db.usuario_area.usuario_id)
            q &= db.usuario.id.belongs(ids)
        elif territorio:
            area_ids = db(db.area.territorio_id == territorio)._select(db.area.id)
            ids = db(db.usuario_area.area_id.belongs(area_ids))._select(db.usuario_area.usuario_id, distinct=True)
            q &= db.usuario.id.belongs(ids)
        if blocked:
            q &= db.usuario.registration_key == 'blocked'
        if group:
            q &= db.usuario.id == db.auth_membership.user_id
            q &= db.auth_membership.group_id == group
        page, limit, is_paginated = rest.parse_pagination(vars)
        if is_paginated:
            args.update(limitby=((page - 1) * limit, page * limit))
        # return::
        data = db(q).select(*fds, **args).as_list()        
        total = db(q).count() if is_paginated else len(data)
        return rest.list_response(data, total=total, page=page, limit=limit)

    @rest.require_admin
    @Validate.user_in_scope
    def PUT(id, **vars):
        otros_usuarios = db(db.auth_user.id != id)
        db.auth_user.email.requires = [
            IS_EMPTY_OR(IS_EMAIL()),
            IS_NOT_IN_DB(otros_usuarios, "auth_user.email")
        ]
        db.auth_user.username.requires = [
            IS_NOT_EMPTY(),
            IS_NOT_IN_DB(otros_usuarios, "auth_user.username")
        ]
        res = db(db.auth_user.id == id).validate_and_update(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.updated(res.updated)

    @rest.require_admin
    def POST(**vars):
        """
        Auth valida:
        1. `email` y `username` no vacíos y no tomados.
        2. `password` no vacío.
        Auth establece por defecto:
        1. `registration_key`, `reset_password_key`, `registration_id` en '' (vacío).
        Reglas:
        1. Se disabilita la validación de `password` (No viene en vars).
        2. Se establecen `registration_key`, `reset_password_key`, `registration_id` en None (NULL).
        3. Se crea el usuario en el grupo `despachador`.
        """
        
        db.auth_user.password.requires = None
        db.auth_user.registration_key.default = None
        db.auth_user.reset_password_key.default = None
        db.auth_user.registration_id.default = None
        res = db.auth_user.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        res.id and auth.add_membership(user_id=res.id, role='despachador')
        return rest.created(res.id)

    @rest.require_admin
    @Validate.user_in_scope
    @Validate.user_not_referenced
    def DELETE(id):
        res = db(db.auth_user.id == id).delete()
        return rest.deleted(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def grupos():

    @rest.require_admin
    def POST(*args, **vars):
        res = db.usuario_grupo.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.created(res.id)

    @rest.require_admin
    def DELETE(*args, **vars):
        q = db.usuario_grupo.usuario_id == vars['usuario_id']
        q &= db.usuario_grupo.grupo_id == vars['grupo_id']
        res = db(q).delete()
        return rest.deleted(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def areas():

    @rest.require_admin
    def POST(*args, **vars):
        res = db.usuario_area.validate_and_insert(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.created(res.id)

    @rest.require_admin
    def DELETE(*args, **vars):
        q = db.usuario_area.usuario_id == vars['usuario_id']
        q &= db.usuario_area.area_id == vars['area_id']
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
    def user_not_referenced(fn):
        @wraps(fn)
        def run(*k, **kw):
            id = k[0] if k else kw.get('id')
            q = db.asignacion.created_by == id
            q |= db.asignacion.modified_by == id
            q2 = db.asignacion_tp.created_by == id
            q2 |= db.asignacion_tp.modified_by == id
            if db(q).count() + db(q2).count():
                return rest.json_error(
                    405, 'Una regla de integridad impidió realizar esta acción.')
            return fn(*k, **kw)

        return run

    @staticmethod
    def user_in_scope(fn):
        @wraps(fn)
        def run(*k, **kw):
            if auth.has_membership('administrador_territorial'):
                id = k[0] if k else kw.get('id')
                auth_user_areas = db(db.usuario_area.usuario_id == auth.user_id)._select(
                    db.usuario_area.area_id)
                q = db.usuario_area.area_id.belongs(auth_user_areas)
                q &= db.usuario_area.usuario_id == id
                c = db(q).count()
                if not c:
                    has_area = db(db.usuario_area.usuario_id == id).count() > 0
                    target = db(db.usuario.id == id).select(
                        db.usuario.created_by).first()
                    if target is None:
                        auth_user = db.auth_user(id)
                        created_by = auth_user.created_by if auth_user else None
                    else:
                        created_by = target.created_by
                    if has_area or created_by != auth.user_id:
                        return rest.json_error(403, 'Forbidden.')
            return fn(*k, **kw)

        return run
