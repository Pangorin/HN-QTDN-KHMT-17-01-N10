from odoo import models, fields, api


class PhongHop(models.Model):
    _name = 'phong_hop'
    _description = 'Quản lý phòng họp'
    _rec_name = 'ten_phong'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'ma_phong asc'

    ma_phong = fields.Char(
        string='Mã phòng',
        required=True,
        copy=False
    )

    ten_phong = fields.Char(
        string='Tên phòng',
        required=True,
        tracking=True
    )

    hinh_anh = fields.Image(
        string='Hình ảnh',
        max_width=1024,
        max_height=1024
    )

    vi_tri = fields.Char(
        string='Vị trí',
        required=True
    )

    suc_chua = fields.Integer(
        string='Sức chứa',
        required=True,
        tracking=True
    )

    trang_thai = fields.Selection([
        ('hoat_dong', 'Hoạt động'),
        ('bao_tri', 'Bảo trì'),
        ('ngung_hoat_dong', 'Ngừng hoạt động')
    ], string='Trạng thái',
       default='hoat_dong',
       required=True,
       tracking=True)

    tai_san_ids = fields.Many2many(
        'tai_san',
        string='Trang thiết bị cố định'
    )

    lich_dat_ids = fields.One2many(
        'dat_phong',
        'phong_hop_id',
        string='Lịch đặt phòng'
    )

    so_luot_dat = fields.Integer(
        string='Số lượt đặt',
        compute='_compute_so_luot_dat'
    )

    mo_ta = fields.Text(string='Mô tả')

    active = fields.Boolean(default=True)

    _unique_ma_phong = models.Constraint(
        'UNIQUE(ma_phong)',
        'Mã phòng đã tồn tại!'
    )

    _check_suc_chua = models.Constraint(
        'CHECK(suc_chua > 0)',
        'Sức chứa phải lớn hơn 0!'
    )

    @api.depends('lich_dat_ids')
    def _compute_so_luot_dat(self):
        for record in self:
            record.so_luot_dat = len(record.lich_dat_ids)