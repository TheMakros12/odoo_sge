# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
from datetime import date
import logging
_logger = logging.getLogger(__name__)


class Categoria(models.Model):
    _name = 'natacion_sge.categoria'
    _description = 'categoria'
    _order = 'edad_minima asc'

    name = fields.Char(string='Nombre', required=True)
    edad_minima = fields.Integer(string='Edad mínima', required=True)
    edad_maxima = fields.Integer(string='Edad máxima', required=True)

    @api.depends('name', 'edad_minima', 'edad_maxima')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.name} ({rec.edad_minima}-{rec.edad_maxima} años)"

    @api.constrains('edad_minima', 'edad_maxima')
    def _validar_rango_edades(self):
        for rec in self:
            if rec.edad_minima >= rec.edad_maxima:
                raise ValidationError("La edad mínima debe ser menor que la edad máxima.")
            solapadas = self.search([
                ('id', '!=', rec.id),
                ('edad_minima', '<=', rec.edad_maxima),
                ('edad_maxima', '>=', rec.edad_minima),
            ])
            if solapadas:
                nombres = ', '.join(solapadas.mapped('name'))
                raise ValidationError(f"El rango de edades se solapa con: {nombres}")



class Estilo(models.Model):
    _name = 'natacion_sge.estilo'
    _description = 'estilo'

    name = fields.Char(string='Nombre', required=True)
    mejores_nadadores_ids = fields.Many2many(
        comodel_name='res.partner',
        compute='_compute_mejores_por_categoria',
        string='Mejores nadadores (por cat)',
    )

    @api.depends('name', 'mejores_nadadores_ids')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = rec.name

    @api.depends('name')
    def _compute_mejores_por_categoria(self):
        for estilo in self:

            categorias = self.env['natacion_sge.categoria'].search([])
            mejores = self.env['res.partner']
            for cat in categorias:
                mejor_tiempo = self.env['natacion_sge.mejortiempo'].search([
                    ('estilo_id', '=', estilo.id),
                    ('nadador_id.categoria_id', '=', cat.id)
                ], order='tiempo asc', limit=1)
                if mejor_tiempo:
                    mejores |= mejor_tiempo.nadador_id
            estilo.mejores_nadadores_ids = mejores



class Club(models.Model):
    _name = 'natacion_sge.club'
    _description = 'club'
    _order = 'puntos desc'

    name = fields.Char(string='Nombre', required=True)
    localidad = fields.Char(string='Localidad')
    imagen = fields.Image(string='Logo')
    puntos = fields.Integer(string='Puntos', default=0)
    socio_ids = fields.One2many('res.partner', 'club_sge_id', string='Socios/Nadadores')


    posicion = fields.Integer(string='Posición', compute='_calc_posicion', store=False)
    medalla = fields.Char(string='Medalla', compute='_calc_medalla', store=False)
    color_posicion = fields.Char(string='Color', compute='_calc_color', store=False)
    ribbon_html = fields.Html(string='Ribbon', compute='_calc_ribbon', store=False)
    mejor_tiempo_ids_calc = fields.Many2many(
        'natacion_sge.mejortiempo',
        string='Mejores Tiempos del Club',
        compute='_calc_mejores_tiempos',
    )

    @api.depends('puntos')
    def _calc_posicion(self):
        todos = self.search([])
        ordenados = sorted(todos, key=lambda c: c.puntos, reverse=True)
        mapa = {c.id: i + 1 for i, c in enumerate(ordenados)}
        for rec in self:
            rec.posicion = mapa.get(rec.id, 0)

    @api.depends('posicion')
    def _calc_medalla(self):
        iconos = {1: '🥇', 2: '🥈', 3: '🥉'}
        for rec in self:
            rec.medalla = iconos.get(rec.posicion, '')

    @api.depends('posicion')
    def _calc_color(self):
        colores = {1: '#FFD700', 2: '#C0C0C0', 3: '#CD7F32'}
        for rec in self:
            rec.color_posicion = colores.get(rec.posicion, '#FFFFFF')

    @api.depends('color_posicion')
    def _calc_ribbon(self):
        for rec in self:
            rec.ribbon_html = (
                f'<div style="width:100%;height:8px;background:{rec.color_posicion};'
                f'border-radius:4px 4px 0 0;"></div>'
            )

    def _calc_mejores_tiempos(self):
        for rec in self:
            rec.mejor_tiempo_ids_calc = rec.socio_ids.mapped('mejortiempo_ids')

    @api.depends('name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = rec.name



class MejorTiempo(models.Model):
    _name = 'natacion_sge.mejortiempo'
    _description = 'mejortiempo'

    nadador_id = fields.Many2one('res.partner', string='Nadador', required=True)
    estilo_id = fields.Many2one('natacion_sge.estilo', string='Estilo', required=True)
    tiempo = fields.Integer(string='Tiempo (segundos)', required=True)
    tiempo_formateado = fields.Char(string='Tiempo', compute='_calc_tiempo_formato', store=False)

    @api.depends('tiempo')
    def _calc_tiempo_formato(self):
        for rec in self:
            minutos = rec.tiempo // 60
            segundos = rec.tiempo % 60
            rec.tiempo_formateado = f"{minutos}:{segundos:02d}"



class Nadador(models.Model):
    _inherit = 'res.partner'

    es_nadador = fields.Boolean(string='Es nadador federado', default=False)
    anio_nacimiento = fields.Integer(string='Año de nacimiento')
    edad = fields.Integer(string='Edad', compute='_calc_edad', store=False)
    categoria_id = fields.Many2one('natacion_sge.categoria', string='Categoría')
    club_sge_id = fields.Many2one('natacion_sge.club', string='Club')
    mejortiempo_ids = fields.One2many('natacion_sge.mejortiempo', 'nadador_id', string='Mejores tiempos')
    fin_cuota = fields.Date(string='Fin de cuota', readonly=True)
    progreso_cuota = fields.Float(string='% cuota restante', compute='_calc_progreso_cuota', store=False)
    cuota_vigente = fields.Boolean(string='Cuota vigente', compute='_calc_cuota_vigente', store=True)
    inscripcion_ids = fields.Many2many(
        'natacion_sge.prueba',
        'sge_prueba_nadador_rel',
        'partner_id',
        'prueba_id',
        string='Pruebas inscritas',
        readonly=True,
    )
    num_inscripciones = fields.Integer(string='Nº inscripciones', compute='_calc_num_inscripciones', store=False)
    foto = fields.Image(string='Foto')

    @api.model_create_multi
    def create(self, vals_list):
        return super().create(vals_list)

    @api.depends('anio_nacimiento')
    def _calc_edad(self):
        anio_actual = date.today().year
        for rec in self:
            rec.edad = anio_actual - rec.anio_nacimiento if rec.anio_nacimiento else 0

    @api.depends('fin_cuota')
    def _calc_progreso_cuota(self):
        hoy = date.today()
        for rec in self:
            if not rec.fin_cuota or rec.fin_cuota <= hoy:
                rec.progreso_cuota = 0.0
                continue
            inicio = rec.fin_cuota.replace(year=rec.fin_cuota.year - 1)
            if hoy < inicio:
                rec.progreso_cuota = 100.0
                continue
            total = (rec.fin_cuota - inicio).days
            restante = (rec.fin_cuota - hoy).days
            rec.progreso_cuota = round((restante / total) * 100, 2) if total > 0 else 0.0

    @api.depends('fin_cuota')
    def _calc_cuota_vigente(self):
        hoy = date.today()
        for rec in self:
            rec.cuota_vigente = bool(rec.fin_cuota and rec.fin_cuota >= hoy)

    @api.depends('inscripcion_ids')
    def _calc_num_inscripciones(self):
        for rec in self:
            rec.num_inscripciones = len(rec.inscripcion_ids)

    def abrir_ficha_completa(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Ficha completa',
            'view_mode': 'form',
            'res_model': 'res.partner',
            'res_id': self.id,
            'target': 'current',
        }

    def registrar_pago_cuota(self):
        producto = self.env.ref('natacion_sge.producto_cuota_sge')
        hoy = fields.Date.today()
        nuevo_fin = hoy.replace(year=hoy.year + 1)
        pedido = self.env['sale.order'].create({
            'partner_id': self.id,
            'validity_date': nuevo_fin,
        })
        self.env['sale.order.line'].create({
            'order_id': pedido.id,
            'product_id': producto.id,
        })
        self.fin_cuota = nuevo_fin
        return pedido.get_formview_action()



class Campeonato(models.Model):
    _name = 'natacion_sge.campeonato'
    _description = 'campeonato'
    _order = 'fecha_inicio desc'

    name = fields.Char(string='Nombre', required=True)
    fecha_inicio = fields.Date(string='Fecha de inicio', required=True)
    fecha_fin = fields.Date(string='Fecha de fin')
    club_ids = fields.Many2many(
        comodel_name='natacion_sge.club',
        relation='sge_campeonato_club_rel',
        column1='campeonato_id',
        column2='club_id',
        string='Clubes participantes',
    )
    nadador_ids = fields.Many2many(
        comodel_name='res.partner',
        relation='sge_campeonato_nadador_rel',
        column1='campeonato_id',
        column2='partner_id',
        string='Nadadores inscritos',
    )
    sesion_ids = fields.One2many('natacion_sge.sesion', 'campeonato_id', string='Sesiones')
    best_results_ids = fields.Many2many(
        'natacion_sge.resultado',
        string='Podios (Top 3)',
        compute='_compute_best_results',
    )
    clasificacion_html = fields.Html(string='Clasificación general', compute='_compute_clasificacion', readonly=True)

    def _compute_best_results(self):
        for rec in self:
            res = self.env['natacion_sge.resultado'].search([
                ('serie_id.prueba_id.sesion_id.campeonato_id', '=', rec.id),
                ('posicion', 'in', [1, 2, 3])
            ])
            rec.best_results_ids = res

    @api.depends('nadador_ids', 'sesion_ids.prueba_ids.serie_ids.resultado_ids')
    def _compute_clasificacion(self):
        for rec in self:
            html = "<table class='table table-sm'><thead><tr><th>Nadador</th><th>Club</th><th>Categoría</th><th>Puntos</th></tr></thead><tbody>"

            resultados = self.env['natacion_sge.resultado'].search([
                ('serie_id.prueba_id.sesion_id.campeonato_id', '=', rec.id)
            ])

            rank = {}
            for r in resultados:
                swimmer = r.nadador_id
                pts = TABLA_PUNTOS.get(r.posicion, 0)
                if swimmer not in rank:
                    rank[swimmer] = 0
                rank[swimmer] += pts
            

            sorted_rank = sorted(rank.items(), key=lambda x: x[1], reverse=True)
            for swimmer, pts in sorted_rank:
                html += f"<tr><td>{swimmer.name}</td><td>{swimmer.club_sge_id.name or '-'}</td><td>{swimmer.categoria_id.name or '-'}</td><td>{pts}</td></tr>"
            
            html += "</tbody></table>"
            rec.clasificacion_html = html

    @api.constrains('fecha_inicio', 'fecha_fin')
    def _check_fechas(self):
        for rec in self:
            if rec.fecha_fin and rec.fecha_fin < rec.fecha_inicio:
                raise ValidationError("La fecha de fin debe ser posterior a la de inicio.")



class Sesion(models.Model):
    _name = 'natacion_sge.sesion'
    _description = 'sesion'
    _order = 'fecha asc'

    name = fields.Char(string='Nombre')
    fecha = fields.Datetime(string='Fecha y hora', required=True)
    campeonato_id = fields.Many2one('natacion_sge.campeonato', string='Campeonato', required=True)
    prueba_ids = fields.One2many('natacion_sge.prueba', 'sesion_id', string='Pruebas')
    duracion_minutos = fields.Integer(
        string='Duración total (min)',
        compute='_calc_duracion',
        store=True,
    )

    @api.constrains('fecha', 'campeonato_id')
    def _check_fecha_sesion(self):
        for rec in self:
            if rec.campeonato_id and rec.fecha.date() < rec.campeonato_id.fecha_inicio:
                raise ValidationError("La sesión debe celebrarse después del inicio del campeonato.")

    @api.constrains('fecha')
    def _check_no_solapamiento(self):
        for rec in self:
            conflictos = self.search([('id', '!=', rec.id), ('fecha', '=', rec.fecha)])
            if conflictos:
                raise ValidationError("Ya existe otra sesión programada en esa misma fecha y hora.")

    @api.depends('prueba_ids.nadador_ids')
    def _calc_duracion(self):
        for rec in self:
            total = 0
            for prueba in rec.prueba_ids:
                num_nadadores = len(prueba.nadador_ids)
                num_series = max(1, -(-num_nadadores // 8)) if num_nadadores > 0 else 0
                total += num_series * 10
            rec.duracion_minutos = total



class Prueba(models.Model):
    _name = 'natacion_sge.prueba'
    _description = 'Prueba dentro de una sesión de campeonato'

    name = fields.Char(string='Descripción', required=True)
    estilo_id = fields.Many2one('natacion_sge.estilo', string='Estilo', required=True)
    categoria_id = fields.Many2one('natacion_sge.categoria', string='Categoría', required=True)
    sesion_id = fields.Many2one('natacion_sge.sesion', string='Sesión')
    nadador_ids = fields.Many2many(
        'res.partner',
        'sge_prueba_nadador_rel',
        'prueba_id',
        'partner_id',
        string='Nadadores inscritos',
    )
    serie_ids = fields.One2many('natacion_sge.serie', 'prueba_id', string='Series')


    primero_id = fields.Many2one('res.partner', string='1º', compute='_calc_top3', store=False)
    segundo_id = fields.Many2one('res.partner', string='2º', compute='_calc_top3', store=False)
    tercero_id = fields.Many2one('res.partner', string='3º', compute='_calc_top3', store=False)

    @api.constrains('nadador_ids')
    def _check_cuota_nadadores(self):
        for prueba in self:
            for nadador in prueba.nadador_ids:
                if not getattr(nadador, 'cuota_vigente', False):
                    raise UserError(
                        f"El nadador {nadador.name} no tiene la cuota al día y no puede inscribirse."
                    )

    @api.depends('serie_ids.resultado_ids.posicion')
    def _calc_top3(self):
        for prueba in self:
            resultados = self.env['natacion_sge.resultado'].search(
                [('serie_id', 'in', prueba.serie_ids.ids), ('posicion', '>', 0)],
                order='posicion asc',
            )
            prueba.primero_id = resultados[0].nadador_id if len(resultados) > 0 else False
            prueba.segundo_id = resultados[1].nadador_id if len(resultados) > 1 else False
            prueba.tercero_id = resultados[2].nadador_id if len(resultados) > 2 else False



class Serie(models.Model):
    _name = 'natacion_sge.serie'
    _description = 'serie'

    name = fields.Char(string='Nombre')
    prueba_id = fields.Many2one('natacion_sge.prueba', string='Prueba', required=True)
    resultado_ids = fields.One2many('natacion_sge.resultado', 'serie_id', string='Resultados')
    datos_json = fields.Text(string='Datos JSON (Árbitros)')
    ganador_id = fields.Many2one(
        'res.partner',
        string='Ganador',
        compute='_calc_ganador',
        store=True,
        readonly=True,
    )

    @api.depends('resultado_ids.posicion', 'resultado_ids.nadador_id')
    def _calc_ganador(self):
        for rec in self:
            primero = rec.resultado_ids.filtered(lambda r: r.posicion == 1)
            rec.ganador_id = primero[0].nadador_id if primero else False



TABLA_PUNTOS = {1: 7, 2: 5, 3: 3, 4: 2, 5: 1}


class Resultado(models.Model):
    _name = 'natacion_sge.resultado'
    _description = 'Resultado de un nadador en una serie'

    nadador_id = fields.Many2one('res.partner', string='Nadador', required=True)
    serie_id = fields.Many2one('natacion_sge.serie', string='Serie', required=True)
    tiempo = fields.Integer(string='Tiempo (segundos)')
    posicion = fields.Integer(string='Posición en la serie')

    def _actualizar_puntos_club(self, pos_antigua, pos_nueva):
        club = self.nadador_id.club_sge_id
        if not club:
            return
        pts_antiguos = TABLA_PUNTOS.get(pos_antigua, 0) if pos_antigua else 0
        pts_nuevos = TABLA_PUNTOS.get(pos_nueva, 0) if pos_nueva else 0
        club.puntos = max(0, club.puntos - pts_antiguos + pts_nuevos)

    @api.model_create_multi
    def create(self, vals_list):
        registros = super().create(vals_list)
        for reg in registros:
            if reg.posicion:
                reg._actualizar_puntos_club(None, reg.posicion)
        return registros

    def write(self, vals):
        posiciones_anteriores = {r.id: r.posicion for r in self}
        res = super().write(vals)
        if 'posicion' in vals:
            for rec in self:
                rec._actualizar_puntos_club(posiciones_anteriores[rec.id], rec.posicion)
        return res
