# -*- coding: utf-8 -*-
from odoo import models, fields, api

class WizardCrearCampeonato(models.TransientModel):
    _name = 'natacion_sge.wizard_crear_campeonato'
    _description = 'Asistente para creación asistida de campeonatos'

    name = fields.Char(string='Nombre del campeonato', required=True)
    fecha_inicio = fields.Date(string='Fecha Inicio', required=True)
    fecha_fin = fields.Date(string='Fecha Fin', required=True)
    club_ids = fields.Many2many('natacion_sge.club', string='Clubes invitados')

    crear_sesion = fields.Boolean(string='Crear estructura inicial?', default=True)
    sesion_fecha = fields.Datetime(string='Fecha/Hora Sesión 1')
    estilo_id = fields.Many2one('natacion_sge.estilo', string='Estilo para pruebas iniciales')

    def action_crear(self):
        self.ensure_one()
        campeonato = self.env['natacion_sge.campeonato'].create({
            'name': self.name,
            'fecha_inicio': self.fecha_inicio,
            'fecha_fin': self.fecha_fin,
            'club_ids': [(6, 0, self.club_ids.ids)],
        })

        if self.crear_sesion and self.sesion_fecha:
            sesion = self.env['natacion_sge.sesion'].create({
                'name': f'Sesión de Apertura - {self.name}',
                'campeonato_id': campeonato.id,
                'fecha': self.sesion_fecha,
            })
            if self.estilo_id:
                categorias = self.env['natacion_sge.categoria'].search([])
                for cat in categorias:
                    self.env['natacion_sge.prueba'].create({
                        'name': f'{self.estilo_id.name} - {cat.name}',
                        'sesion_id': sesion.id,
                        'estilo_id': self.estilo_id.id,
                        'categoria_id': cat.id,
                    })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'natacion_sge.campeonato',
            'res_id': campeonato.id,
            'view_mode': 'form',
            'target': 'current',
        }
