# -*- coding: utf-8 -*-

from applications.dar.modules import rest


@request.restful()
def index():

    def GET(*args, **vars):
        data = db(db.info.id > 0).select(db.info.html)
        return rest.list_response(data)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
