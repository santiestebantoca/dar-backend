# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from functools import wraps

from applications.dar.modules import rest
from applications.dar.modules.db.dto import to_named_rows


"""
DAR Model:
territorio: PK (id[SIPREC]), FK (provincia, region)
area (not in SIPREC model): PK (id), FK (territorio)
grupo: PK (id)
smsgrupo: PK (id)
destinatario: PK (id)
destinatario_area: PK (id), FK (destinatario, area)
destinatario_grupo: PK (id), FK (destinatario, grupo)
destinatario_smsgrupo: PK (id), FK (destinatario, smsgrupo)
usuario_area: PK (id), FK (auth_user, area)
usuario_grupo: PK (id), FK (auth_user, grupo)  // user membership 'despachador'

(v) area_usuario  // select by 'user', data from area & territorio
-> usuario_area
-> area
-> territorio

(sp) grupos  // select by 'user', data from grupo
-> grupo
-> usuario_grupo

(sp) destinatarios // select by 'area' & 'user', data from destinatario & grupo
-> (v) destinatario_smsgrupo_pendientes  // destinatario(smsgrupo pendiente) & area
-> destinatario_grupo
-> grupo
-> usuario_grupo  // select by 'user', valid 'grupo' for 'destinatario'
"""

AREA_FIELDS = [
    'id',
    'nombre',
    'automatico',
    'territorio_id',
    'territorio_nombre',
    'territorio_orden',
]


@request.restful()
def area_automatico_log():

    @rest.require_membership('despachador')
    def GET(area_id):
        """
        :return: last 10 `area`.`automatico` updates
        """
        args = dict(orderby=~db.area_automatico_log_view.id, limitby=(0, 10))
        data = db(db.area_automatico_log_view.area_id == area_id).select(**args)
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def areas():

    @rest.require_membership('despachador')
    def GET(id=None):
        """
        :return: areas related to the authenticated user
        """
        if id:
            data = db(db.area_usuario.id == id).select()
        else:
            fds = [
                db.area_usuario.id,  # `area`.`id`
                db.area_usuario.nombre,
                db.area_usuario.automatico,
                db.area_usuario.territorio_id,
                db.area_usuario.territorio_nombre,
                db.area_usuario.territorio_orden,
            ]
            data = db(db.area_usuario.usuario_id == auth.user_id).select(*fds)
        return rest.list_response(data)

    @rest.require_membership('despachador')
    @Validate.area_in_scope
    def PUT(id, **vars):
        res = db(db.area.id == id).validate_and_update(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        db.area_automatico_log.insert(
            area_id=id,
            user_id=auth.user_id,
            automatico=vars.get('automatico')
        )
        return rest.updated(res.updated)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def grupos():

    @rest.require_membership('despachador')
    def GET():
        usuario = auth.user_id
        rows = db.executesql('call grupos({})'.format(usuario))
        data = to_named_rows(rows, ['nombre', 'descripcion'])
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def destinatarios():

    @rest.require_membership('despachador')
    def GET(area_id=None):
        usuario = auth.user_id
        rows = db.executesql('call destinatarios({}, {})'.format(area_id, usuario))
        data = to_named_rows(
            rows, ['id', 'nombre', 'telefono', 'activo', 'grupos'],
            bool_fields=['activo'])
        return rest.list_response(data)

    @rest.require_membership('despachador')
    @Validate.destinatario_in_scope
    def PUT(id, **vars):
        res = db(db.destinatario.id == id).validate_and_update(**vars)
        if res.errors:
            return rest.validation_error(res.errors)
        return rest.updated(res.updated)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def sms():

    @rest.require_membership('despachador')
    def POST(*args, **vars):
        """
        $number = $_POST['number'];
        $text = $_POST['text'];
        $sender = $_POST['sender'];
        API
        return:: (String) number of affected rows {0, 1}
        """
        from urllib.request import urlopen
        from urllib.parse import urlencode
        url = myconf.get('api_sms.enviar')
        data = dict(number=vars['telefono'], text=vars['message'], sender='DAR-INFORMA')
        data = urlencode(data).encode()  # to binary
        res = urlopen(url, data).read().decode()  # to str
        return response.json(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


class Validate:

    @staticmethod
    def area_in_scope(fn):
        @wraps(fn)
        def run(*k, **kw):
            area_id = k[0] if k else kw.get('id')
            q = db.usuario_area.usuario_id == auth.user_id
            q &= db.usuario_area.area_id == area_id
            if db(q).isempty():
                return rest.json_error(403, 'Forbidden.')
            return fn(*k, **kw)

        return run

    @staticmethod
    def destinatario_in_scope(fn):
        @wraps(fn)
        def run(*k, **kw):
            q = db.usuario_area.usuario_id == auth.user_id
            auth_user_areas = db(q)._select(db.usuario_area.area_id)
            destinatario_id = k[0] if k else kw.get('id')
            q = db.destinatario_area.destinatario_id == destinatario_id
            q &= db.destinatario_area.area_id.belongs(auth_user_areas)
            if db(q).isempty():
                return rest.json_error(403, 'Forbidden.')
            return fn(*k, **kw)

        return run
