# -*- coding: utf-8 -*-
import json
from odoo import models, fields, api
from odoo.exceptions import UserError

class WizardResultados(models.TransientModel):
    _name = 'natacion_sge.wizard_resultados'
    _description = 'Asistente para gestionar resultados (JSON)'

    serie_id = fields.Many2one('natacion_sge.serie', string='Serie', required=True)
    datos_json = fields.Text(string='Contenido JSON', required=True)

    @api.model
    def default_get(self, fields):
        res = super(WizardResultados, self).default_get(fields)
        if self._context.get('active_model') == 'natacion_sge.serie':
            serie = self.env['natacion_sge.serie'].browse(self._context.get('active_id'))
            res['serie_id'] = serie.id
            res['datos_json'] = serie.datos_json or '[]'
        return res

    def action_procesar_json(self):
        self.ensure_one()
        try:
            data = json.loads(self.datos_json)
        except Exception:
            raise UserError("El formato JSON no es válido.")

        if not isinstance(data, list):
            raise UserError("El JSON debe ser una lista de resultados.")

        self.serie_id.resultado_ids.unlink()

        for item in data:
            self.env['natacion_sge.resultado'].create({
                'serie_id': self.serie_id.id,
                'nadador_id': item.get('nadador_id'),
                'tiempo': item.get('tiempo'),
                'posicion': item.get('posicion'),
            })
        
        self.serie_id.datos_json = self.datos_json
        return {'type': 'ir.actions.act_window_close'}
