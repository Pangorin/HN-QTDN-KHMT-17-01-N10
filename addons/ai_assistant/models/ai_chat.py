from datetime import timedelta

from odoo import models, fields, api
from odoo.exceptions import UserError


class AIChat(models.Model):
    _name = 'ai.chat'
    _description = 'Lịch sử tương tác AI'
    _rec_name = 'cau_hoi'
    _order = 'create_date desc, id desc'

    cau_hoi = fields.Text(
        string='Yêu cầu của bạn',
        required=True
    )

    cau_tra_loi = fields.Text(
        string='Phản hồi từ Gemini',
        readonly=True,
        copy=False
    )

    nguoi_dung_id = fields.Many2one(
        'res.users',
        string='Người dùng',
        default=lambda self: self.env.user,
        readonly=True,
        required=True
    )

    thoi_gian = fields.Datetime(
        string='Thời gian',
        default=fields.Datetime.now,
        readonly=True
    )

    trang_thai = fields.Selection([
        ('nhap', 'Chưa gửi'),
        ('hoan_thanh', 'Đã phản hồi')
    ], string='Trạng thái',
       default='nhap',
       readonly=True,
       copy=False)

    booking_data = fields.Json(
        string='Phương án đặt phòng',
        readonly=True,
        copy=False
    )

    booking_id = fields.Many2one(
        'dat_phong',
        string='Lịch họp đã tạo',
        readonly=True,
        copy=False
    )

    cho_xac_nhan = fields.Boolean(
        default=False,
        readonly=True,
        copy=False
    )

    @api.model
    def _check_ai_access(self):
        if not self.env.user.has_group('base.group_system'):
            raise UserError('Bạn không có quyền sử dụng AI.')

    @api.model
    def _get_conversation_context(self):
        records = self.search([
            ('nguoi_dung_id', '=', self.env.uid),
            ('trang_thai', '=', 'hoan_thanh')
        ], order='id desc', limit=5)

        # Chỉ gửi các câu hỏi trước đó, hạn chế gửi dữ liệu ERP
        return '\n'.join(
            record.cau_hoi
            for record in reversed(records)
        )

    @api.model
    def _get_pending_booking(self):
        return self.search([
            ('nguoi_dung_id', '=', self.env.uid),
            ('cho_xac_nhan', '=', True)
        ], order='id desc', limit=1)

    @api.model
    def _confirm_booking(self):

        pending = self._get_pending_booking()

        if not pending:
            return 'Bạn chưa có phương án đặt phòng đang chờ xác nhận.'

        pending.lock_for_update()
        pending.invalidate_recordset()

        if not pending.cho_xac_nhan or pending.booking_id:
            return 'Phương án này đã được xử lý.'

        if fields.Datetime.now() > (
            pending.create_date + timedelta(minutes=15)
        ):
            pending.cho_xac_nhan = False
            return 'Phương án đã hết hạn. Vui lòng đặt lại.'

        data = pending.booking_data

        if not data:
            raise UserError('Không tìm thấy dữ liệu đặt phòng.')

        start = fields.Datetime.to_datetime(
            data['thoi_gian_bat_dau']
        )

        if start <= fields.Datetime.now():
            pending.cho_xac_nhan = False
            return 'Thời gian cuộc họp đã qua.'

        room = self.env['phong_hop'].browse(
            data['phong_hop_id']
        ).exists()

        if not room or not room.active:
            raise UserError('Phòng không còn khả dụng.')

        assets = self.env['tai_san'].browse(
            data['tai_san_ids']
        ).exists()

        if len(assets) != len(data['tai_san_ids']):
            raise UserError('Danh sách thiết bị đã thay đổi.')

        if any(not asset.active for asset in assets):
            raise UserError('Có thiết bị đã ngừng sử dụng.')

        room.lock_for_update()

        if assets:
            assets.sorted('id').lock_for_update()

        booking = self.env['dat_phong'].create({
            'tieu_de': data['tieu_de'],
            'phong_hop_id': room.id,
            'nguoi_to_chuc_id': data['nguoi_to_chuc_id'],
            'so_nguoi_du_kien': data['so_nguoi_du_kien'],
            'thoi_gian_bat_dau': data['thoi_gian_bat_dau'],
            'thoi_gian_ket_thuc': data['thoi_gian_ket_thuc'],
            'tai_san_ids': [(6, 0, assets.ids)],
            'tao_boi_ai': True,
            'trang_thai': 'nhap'
        })

        # Dùng lại quy trình kiểm tra và gửi duyệt hiện có
        booking.action_gui_duyet()

        pending.write({
            'cho_xac_nhan': False,
            'booking_id': booking.id
        })

        return (
            'Đã tạo yêu cầu đặt phòng thành công!\n\n'
            f'Mã yêu cầu: #{booking.id}\n'
            f'Cuộc họp: {booking.tieu_de}\n'
            f'Phòng: {booking.phong_hop_id.ten_phong}\n'
            f'Số người: {booking.so_nguoi}\n'
            'Trạng thái: Chờ phê duyệt.'
        )

    def action_gui(self):
        self.ensure_one()
        self._check_ai_access()

        if self.trang_thai == 'hoan_thanh':
            raise UserError('Yêu cầu đã được xử lý.')

        message = (self.cau_hoi or '').strip()

        if not message or len(message) > 4000:
            raise UserError('Tin nhắn không hợp lệ.')

        service = self.env['ai.booking.service']

        command = message.lower().strip(' .!')

        proposal = False

        if command in ('xác nhận', 'xac nhan'):

            answer = self._confirm_booking()

        elif command in ('hủy', 'huỷ', 'huy'):

            pending = self._get_pending_booking()

            if pending:
                pending.cho_xac_nhan = False
                answer = 'Đã bỏ phương án đặt phòng.'
            else:
                answer = 'Không có phương án đang chờ xác nhận.'

        else:

            data = service._parse_prompt(
                message,
                self._get_conversation_context()
            )

            intent = data.get('intent')

            if intent == 'booking':

                old = self.search([
                    ('nguoi_dung_id', '=', self.env.uid),
                    ('cho_xac_nhan', '=', True)
                ])

                old.write({'cho_xac_nhan': False})

                answer, proposal = service._prepare_booking(data)

            elif intent == 'rooms':
                answer = service._get_rooms()

            elif intent == 'assets':
                answer = service._get_assets()

            else:
                answer = data.get('answer') or (
                    'Bạn vui lòng mô tả yêu cầu cụ thể hơn.'
                )

        self.write({
            'cau_tra_loi': answer,
            'trang_thai': 'hoan_thanh',
            'booking_data': proposal,
            'cho_xac_nhan': bool(proposal)
        })

        return True

    @api.model
    def send_message(self, message):
        self._check_ai_access()

        if not isinstance(message, str) or not message.strip():
            raise UserError('Tin nhắn không được để trống.')

        record = self.create({
            'cau_hoi': message.strip(),
            'nguoi_dung_id': self.env.uid
        })

        record.action_gui()

        return {
            'id': record.id,
            'answer': record.cau_tra_loi
        }

    @api.model
    def get_chat_history(self):
        self._check_ai_access()

        records = self.search([
            ('nguoi_dung_id', '=', self.env.uid),
            ('trang_thai', '=', 'hoan_thanh')
        ], order='id desc', limit=30)

        return [
            {
                'id': record.id,
                'question': record.cau_hoi,
                'answer': record.cau_tra_loi
            }
            for record in reversed(records)
        ]