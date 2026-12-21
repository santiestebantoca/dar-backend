# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest


@request.restful()
def areas_administradas():

    @rest.require_admin
    def GET():
        if auth.has_membership('administrador'):
            data = db(db.area).select(
                db.area.id,
                db.area.nombre,
                db.area.territorio_id
            )
        elif auth.has_membership('administrador_territorial'):
            data = db(db.area_usuario.usuario_id == auth.user_id).select(
                db.area_usuario.id,
                db.area_usuario.nombre,
                db.area_usuario.territorio_id
            )
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def territorios_administrados():

    @rest.require_admin
    def GET():
        if auth.has_membership('administrador'):
            data = db(db.territorio).select(
                db.territorio.id,
                db.territorio.nombre,
            )
        elif auth.has_membership('administrador_territorial'):
            _areas = db(db.area_usuario.usuario_id == auth.user_id)._select(
                db.area_usuario.territorio_id)
            data = db(db.territorio.id.belongs(_areas)).select(
                db.territorio.id,
                db.territorio.nombre,
            )
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def grupos():

    @rest.require_admin
    def GET():
        data = db(db.grupo).select()
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def smsgrupos():

    @rest.require_admin
    def GET():
        data = db(db.smsgrupo).select()
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def authgroup():

    @rest.require_admin
    def GET():
        data = db(db.auth_group).select()
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
