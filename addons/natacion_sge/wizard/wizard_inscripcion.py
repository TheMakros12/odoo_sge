# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError

class WizardInscripcion(models.TransientModel):
    _name = 'natacion_sge.wizard_inscripcion'
    _description = 'Asistente de inscripción de nadadores'

    campeonato_id = fields.Many2one('natacion_sge.campeonato', string='Campeonato', required=True)
    club_ids = fields.Many2many('natacion_sge.club', string='Clubes participantes', related='campeonato_id.club_ids')
    
    linea_ids = fields.One2many('natacion_sge.wizard_inscripcion_linea', 'wizard_id', string='Nadadores a inscribir')

    @api.model
    def default_get(self, fields):
        res = super(WizardInscripcion, self).default_get(fields)
        if self._context.get('active_model') == 'natacion_sge.campeonato':
            res['campeonato_id'] = self._context.get('active_id')
        return res

    def action_inscribir(self):
        self.ensure_one()
        unpaid = self.linea_ids.filtered(lambda l: not l.nadador_id.cuota_vigente)
        if unpaid:
            nombres = ", ".join(unpaid.mapped('nadador_id.name'))
            raise UserError(f"No se pueden inscribir nadadores con cuota vencida: {nombres}")
        
        nadadores_actuales = self.campeonato_id.nadador_ids.ids
        nuevos_nadadores = self.linea_ids.mapped('nadador_id').ids
        self.campeonato_id.write({
            'nadador_ids': [(6, 0, list(set(nadadores_actuales + nuevos_nadadores)))]
        })
        return {'type': 'ir.actions.act_window_close'}

class WizardInscripcionLinea(models.TransientModel):
    _name = 'natacion_sge.wizard_inscripcion_linea'
    _description = 'Línea de inscripción'

    wizard_id = fields.Many2one('natacion_sge.wizard_inscripcion')
    nadador_id = fields.Many2one('res.partner', string='Nadador', required=True, domain="[('es_nadador','=',True), ('club_sge_id', 'in', parent.club_ids)]")
    club_id = fields.Many2one('natacion_sge.club', string='Club', related='nadador_id.club_sge_id', readonly=True)
    cuota_vigente = fields.Boolean(string='Cuota OK', related='nadador_id.cuota_vigente', readonly=True)
