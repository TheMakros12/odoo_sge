# -*- coding: utf-8 -*-
import json
from odoo import http
from odoo.http import request


class CampeonatoApi(http.Controller):

    @http.route('/natacion_sge/campeonatos', auth='public', type='http', methods=['GET'])
    def listar_campeonatos(self, **kwargs):
        campeonatos = request.env['natacion_sge.campeonato'].sudo().search([])
        datos = []
        for c in campeonatos:
            datos.append({
                'id': c.id,
                'name': c.name,
                'fecha_inicio': str(c.fecha_inicio),
                'fecha_fin': str(c.fecha_fin) if c.fecha_fin else None,
                'clubes': [{'id': cl.id, 'name': cl.name} for cl in c.club_ids],
                'num_nadadores': len(c.nadador_ids),
                'num_sesiones': len(c.sesion_ids),
            })
        return request.make_response(
            json.dumps(datos, ensure_ascii=False),
            headers=[('Content-Type', 'application/json; charset=utf-8')],
        )

    @http.route('/natacion_sge/campeonatos/<int:campeonato_id>', auth='public', type='http', methods=['GET'])
    def detalle_campeonato(self, campeonato_id, **kwargs):
        campeonato = request.env['natacion_sge.campeonato'].sudo().browse(campeonato_id)
        if not campeonato.exists():
            return request.make_response(
                json.dumps({'error': 'Campeonato no encontrado'}),
                headers=[('Content-Type', 'application/json')],
                status=404,
            )
        sesiones = []
        for s in campeonato.sesion_ids:
            pruebas = []
            for p in s.prueba_ids:
                pruebas.append({
                    'id': p.id,
                    'name': p.name,
                    'estilo': p.estilo_id.name if p.estilo_id else None,
                    'categoria': p.categoria_id.name if p.categoria_id else None,
                    'num_inscritos': len(p.nadador_ids),
                })
            sesiones.append({
                'id': s.id,
                'name': s.name,
                'fecha': str(s.fecha),
                'duracion_minutos': s.duracion_minutos,
                'pruebas': pruebas,
            })
        datos = {
            'id': campeonato.id,
            'name': campeonato.name,
            'fecha_inicio': str(campeonato.fecha_inicio),
            'fecha_fin': str(campeonato.fecha_fin) if campeonato.fecha_fin else None,
            'clubes': [{'id': cl.id, 'name': cl.name} for cl in campeonato.club_ids],
            'nadadores': [{'id': n.id, 'name': n.name} for n in campeonato.nadador_ids],
            'sesiones': sesiones,
        }
        return request.make_response(
            json.dumps(datos, ensure_ascii=False),
            headers=[('Content-Type', 'application/json; charset=utf-8')],
        )
