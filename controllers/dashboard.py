# -*- coding: utf-8 -*-
__author__ = 'jorge.santiesteban'

from applications.dar.modules import rest
from applications.dar.modules.db.dto import to_named_rows


@request.restful()
def database():
    @rest.require_membership('administrador')
    def GET(t=['asignacion', 'pendiente', 'profile']):
        d = {}
        if 'asignacion' in t:
            d.update(
                asignacion=dict(
                    registros=db(db.asignacion.id > 0).count(),
                    inactivos=db(db.asignacion.termina != None).count()
                ))
        if 'pendiente' in t:
            d.update(
                pendiente=dict(
                    registros=db(db.pendiente.id > 0).count(),
                    repetidos=db(db.repetidos_en_pendiente.folio > 0).count()
                ))
        if 'profile' in t:
            def min_fecha():
                min_ = db.profile.ejecutado.min()
                rows = db(db.profile.id > 0).select(min_)
                return rows.first()[min_] if rows else ''

            d.update(
                profile=dict(
                    registros=db(db.profile.id > 0).count(),
                    minfecha=min_fecha()
                ))
        return response.json(d)

    @rest.require_membership('administrador')
    def DELETE(table, **vars):
        res = 0
        if table == 'asignacion':
            res = db(db.asignacion.termina != None).delete()
        if table == 'pendiente':
            creado = request.now.strftime('%Y-%m-%d')
            res = db(db.pendiente.creado != creado).delete()
        if table == 'profile':
            from datetime import timedelta
            cero = dict(hour=0, minute=0, second=0, microsecond=0)
            semana = (request.now - timedelta(days=7)).replace(**cero)
            res = db(db.profile.ejecutado < semana).delete()
        return rest.deleted(res)

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def scripts():
    @rest.require_membership('administrador')
    def GET(periodo=1):
        from datetime import timedelta
        cero = dict(hour=0, minute=0, second=0, microsecond=0)

        # Whitelist: periodo viene del query string
        periodo = str(periodo)
        if periodo not in ('1', '2', '3'):
            periodo = '1'

        # --- agregados: una sola fila, se queda en DAL ---
        query = db.profile.proceso.startswith('pendientes')
        if periodo == '1':
            query &= db.profile.ejecutado >= request.now.replace(**cero)
        elif periodo == '2':
            query &= db.profile.ejecutado >= (
                request.now - timedelta(days=1)).replace(**cero)
            query &= db.profile.ejecutado < request.now.replace(**cero)
        elif periodo == '3':
            query &= db.profile.ejecutado >= (
                request.now - timedelta(days=7)).replace(**cero)

        promedio, maximo = db.profile.tiempo.avg(), db.profile.tiempo.max()
        first_row = db(query).select(promedio, maximo).first()

        # --- serie: SP ---
        rows = db.executesql(
            "CALL dashboard_pendientes_series(%s)" % int(periodo)
        )
        serie = [
            {"time": r[0], "promedio": int(r[1]) if r[1] is not None else 0}
            for r in rows
        ]

        return response.json({
            "promedio": first_row(promedio),
            "maximo":   first_row(maximo),
            "serie":    serie,
        })

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()


@request.restful()
def sms():
    @rest.require_membership('administrador')
    def GET(periodo=1):
        if periodo not in ('1', '2', '3'):
            periodo = '1'

        smsgw = DAL(myconf.get('db.smsgw_uri'))
        rows = smsgw.executesql('call dashboard_outbox_series(%s)' % periodo)

        serie = []
        total = 0
        for time_str, cantidad in rows:
            cantidad = int(cantidad)
            serie.append({"time": time_str, "cantidad": cantidad})
            total += cantidad

        return response.json({
            "total": total,
            "serie": serie,
        })

    def OPTIONS(*args, **vars):
        raise HTTP(200, **headers)

    return locals()
