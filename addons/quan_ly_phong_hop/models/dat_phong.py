from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class DatPhong(models.Model):
    _name = 'dat_phong'
    _description = 'Quản lý lịch đặt phòng'
    _rec_name = 'tieu_de'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'thoi_gian_bat_dau desc'

    tieu_de = fields.Char(
        string='Tiêu đề cuộc họp',
        required=True,
        tracking=True
    )

    phong_hop_id = fields.Many2one(
        'phong_hop',
        string='Phòng họp',
        required=True,
        ondelete='restrict',
        domain=[('trang_thai', '=', 'hoat_dong')],
        tracking=True
    )

    nguoi_to_chuc_id = fields.Many2one(
        'nhan_vien',
        string='Người tổ chức',
        required=True,
        ondelete='restrict',
        tracking=True
    )

    nguoi_tham_du_ids = fields.Many2many(
        'nhan_vien',
        string='Người tham dự'
    )

    tai_san_ids = fields.Many2many(
        'tai_san',
        string='Thiết bị mượn thêm',
        domain=[('trang_thai', '=', 'san_sang')]
    )

    thoi_gian_bat_dau = fields.Datetime(
        string='Thời gian bắt đầu',
        required=True,
        tracking=True
    )

    thoi_gian_ket_thuc = fields.Datetime(
        string='Thời gian kết thúc',
        required=True,
        tracking=True
    )

    thoi_luong = fields.Float(
        string='Thời lượng (giờ)',
        compute='_compute_thoi_luong',
        store=True
    )

    so_nguoi_du_kien = fields.Integer(
        string='Số người dự kiến',
        default=1,
        required=True,
        tracking=True
    )

    so_nguoi = fields.Integer(
        string='Số người cần bố trí',
        compute='_compute_so_nguoi',
        store=True
    )

    noi_dung = fields.Html(
        string='Nội dung cuộc họp'
    )

    tao_boi_ai = fields.Boolean(
        string='Đặt qua AI',
        default=False,
        readonly=True,
        copy=False
    )

    trang_thai = fields.Selection([
        ('nhap', 'Bản nháp'),
        ('cho_duyet', 'Chờ duyệt'),
        ('da_duyet', 'Đã duyệt'),
        ('hoan_thanh', 'Hoàn thành'),
        ('huy', 'Đã hủy')
    ], string='Trạng thái',
       default='nhap',
       required=True,
       readonly=True,
       copy=False,
       tracking=True)

    _check_so_nguoi = models.Constraint(
        'CHECK(so_nguoi_du_kien > 0)',
        'Số người dự kiến phải lớn hơn 0!'
    )

    @api.depends(
        'thoi_gian_bat_dau',
        'thoi_gian_ket_thuc'
    )
    def _compute_thoi_luong(self):
        for record in self:
            if record.thoi_gian_bat_dau and record.thoi_gian_ket_thuc:
                delta = (
                    record.thoi_gian_ket_thuc
                    - record.thoi_gian_bat_dau
                )
                record.thoi_luong = delta.total_seconds() / 3600
            else:
                record.thoi_luong = 0

    @api.depends(
        'nguoi_tham_du_ids',
        'nguoi_to_chuc_id',
        'so_nguoi_du_kien'
    )
    def _compute_so_nguoi(self):
        for record in self:
            so_nguoi_thuc_te = len(
                record.nguoi_tham_du_ids
                | record.nguoi_to_chuc_id
            )

            record.so_nguoi = max(
                record.so_nguoi_du_kien,
                so_nguoi_thuc_te
            )

    @api.constrains(
        'thoi_gian_bat_dau',
        'thoi_gian_ket_thuc',
        'phong_hop_id',
        'nguoi_tham_du_ids',
        'nguoi_to_chuc_id',
        'so_nguoi_du_kien',
        'tai_san_ids',
        'trang_thai'
    )
    def _check_dat_phong(self):
        for record in self:

            if record.thoi_gian_ket_thuc <= record.thoi_gian_bat_dau:
                raise ValidationError(
                    'Thời gian kết thúc phải sau thời gian bắt đầu!'
                )

            if record.trang_thai in ('huy', 'hoan_thanh'):
                continue

            if record.phong_hop_id.trang_thai != 'hoat_dong':
                raise ValidationError(
                    'Phòng họp không hoạt động!'
                )

            if record.so_nguoi > record.phong_hop_id.suc_chua:
                raise ValidationError(
                    'Số người vượt quá sức chứa của phòng!'
                )

            if record.trang_thai == 'nhap':
                continue

            domain = [
                ('id', '!=', record.id),
                ('trang_thai', 'in', ['cho_duyet', 'da_duyet']),
                ('thoi_gian_bat_dau', '<', record.thoi_gian_ket_thuc),
                ('thoi_gian_ket_thuc', '>', record.thoi_gian_bat_dau)
            ]

            if self.sudo().search_count(domain + [
                ('phong_hop_id', '=', record.phong_hop_id.id)
            ]):
                raise ValidationError(
                    'Phòng đã được đặt trong thời gian này!'
                )

            for tai_san in record.tai_san_ids:

                if tai_san.trang_thai != 'san_sang':
                    raise ValidationError(
                        f'{tai_san.ten_tai_san} không khả dụng!'
                    )

                if self.sudo().search_count(domain + [
                    ('tai_san_ids', 'in', [tai_san.id])
                ]):
                    raise ValidationError(
                        f'{tai_san.ten_tai_san} đã được đặt!'
                    )

    def action_gui_duyet(self):
        for record in self:
            if record.trang_thai != 'nhap':
                raise UserError('Chỉ được gửi duyệt bản nháp.')

            record.trang_thai = 'cho_duyet'

    def action_phe_duyet(self):
        if not self.env.user.has_group('base.group_system'):
            raise UserError('Bạn không có quyền phê duyệt.')

        for record in self:
            if record.trang_thai != 'cho_duyet':
                raise UserError('Lịch chưa được gửi duyệt.')

            record.trang_thai = 'da_duyet'

    def action_hoan_thanh(self):
        for record in self:
            if record.trang_thai != 'da_duyet':
                raise UserError('Lịch chưa được duyệt.')

            if fields.Datetime.now() < record.thoi_gian_ket_thuc:
                raise UserError('Cuộc họp chưa kết thúc.')

            record.trang_thai = 'hoan_thanh'

    def action_huy(self):
        for record in self:
            if record.trang_thai == 'hoan_thanh':
                raise UserError('Cuộc họp đã hoàn thành.')

            record.trang_thai = 'huy'