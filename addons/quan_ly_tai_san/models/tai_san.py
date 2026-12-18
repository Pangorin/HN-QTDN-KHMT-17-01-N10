from odoo import models, fields, api
from odoo.exceptions import ValidationError


class TaiSan(models.Model):
    _name = 'tai_san'
    _description = 'Quản lý tài sản'
    _rec_name = 'ten_tai_san'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'ma_tai_san asc'

    ma_tai_san = fields.Char(
        string='Mã tài sản',
        required=True,
        copy=False,
        tracking=True
    )

    ten_tai_san = fields.Char(
        string='Tên tài sản',
        required=True,
        tracking=True
    )

    loai_tai_san_id = fields.Many2one(
        'loai_tai_san',
        string='Loại tài sản',
        required=True,
        ondelete='restrict',
        tracking=True
    )

    hinh_anh = fields.Image(
        string='Hình ảnh',
        max_width=1024,
        max_height=1024
    )

    so_serial = fields.Char(
        string='Số serial',
        copy=False
    )

    thuong_hieu = fields.Char(string='Thương hiệu')

    ngay_mua = fields.Date(
        string='Ngày mua',
        default=fields.Date.context_today
    )

    nguyen_gia = fields.Float(
        string='Nguyên giá (VNĐ)',
        digits=(16, 0),
        tracking=True
    )

    han_bao_hanh = fields.Date(
        string='Hạn bảo hành'
    )

    vi_tri = fields.Char(
        string='Vị trí',
        tracking=True
    )

    nhan_vien_id = fields.Many2one(
        'nhan_vien',
        string='Nhân viên sử dụng',
        ondelete='restrict',
        tracking=True
    )

    trang_thai = fields.Selection([
        ('san_sang', 'Sẵn sàng'),
        ('dang_su_dung', 'Đang sử dụng'),
        ('dang_muon', 'Đang cho mượn'),
        ('bao_tri', 'Đang bảo trì'),
        ('hong', 'Hư hỏng'),
        ('thanh_ly', 'Đã thanh lý')
    ], string='Trạng thái',
       default='san_sang',
       required=True,
       tracking=True)

    ghi_chu = fields.Text(string='Ghi chú')

    active = fields.Boolean(
        string='Hoạt động',
        default=True
    )

    _unique_ma_tai_san = models.Constraint(
        'UNIQUE(ma_tai_san)',
        'Mã tài sản đã tồn tại!'
    )

    _check_nguyen_gia = models.Constraint(
        'CHECK(nguyen_gia >= 0)',
        'Nguyên giá không được âm!'
    )

    @api.constrains('ngay_mua', 'han_bao_hanh')
    def _check_bao_hanh(self):
        for record in self:
            if record.ngay_mua and record.han_bao_hanh:
                if record.han_bao_hanh < record.ngay_mua:
                    raise ValidationError(
                        'Hạn bảo hành phải sau hoặc bằng ngày mua!'
                    )