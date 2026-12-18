from odoo import models, fields, api


class LoaiTaiSan(models.Model):
    _name = 'loai_tai_san'
    _description = 'Loại tài sản'
    _rec_name = 'ten_loai'

    ma_loai = fields.Char(
        string='Mã loại',
        required=True
    )

    ten_loai = fields.Char(
        string='Tên loại tài sản',
        required=True
    )

    mo_ta = fields.Text(string='Mô tả')

    tai_san_ids = fields.One2many(
        'tai_san',
        'loai_tai_san_id',
        string='Danh sách tài sản'
    )

    so_luong = fields.Integer(
        string='Số lượng tài sản',
        compute='_compute_so_luong',
        store=True
    )

    _unique_ma_loai = models.Constraint(
        'UNIQUE(ma_loai)',
        'Mã loại tài sản đã tồn tại!'
    )

    @api.depends('tai_san_ids')
    def _compute_so_luong(self):
        for record in self:
            record.so_luong = len(record.tai_san_ids)