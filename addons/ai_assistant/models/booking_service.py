import json

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from odoo import models, fields, api
from odoo.exceptions import UserError


VN_TZ = ZoneInfo('Asia/Ho_Chi_Minh')


class BookingService(models.AbstractModel):
    _name = 'ai.booking.service'
    _description = 'AI hỗ trợ đặt phòng họp'

    @api.model
    def _parse_prompt(self, message, history=''):

        now = datetime.now(VN_TZ)

        schema = {
            'type': 'object',
            'properties': {
                'intent': {
                    'type': 'string',
                    'enum': [
                        'booking',
                        'rooms',
                        'assets',
                        'chat'
                    ]
                },
                'title': {'type': 'string'},
                'date': {'type': 'string'},
                'time': {'type': 'string'},
                'duration': {'type': 'integer'},
                'people': {'type': 'integer'},
                'room': {'type': 'string'},
                'projectors': {'type': 'integer'},
                'microphones': {'type': 'integer'},
                'answer': {'type': 'string'}
            },
            'required': [
                'intent', 'title', 'date', 'time',
                'duration', 'people', 'room',
                'projectors', 'microphones', 'answer'
            ]
        }

        system_prompt = f"""
        Bạn là trợ lý ERP tiếng Việt.

        Thời gian hiện tại tại Việt Nam:
        {now.strftime('%Y-%m-%d %H:%M %A')}

        Phân loại yêu cầu:

        booking: đặt phòng hoặc tìm phòng trống theo thời gian.
        rooms: xem danh sách phòng họp.
        assets: xem danh sách tài sản.
        chat: câu hỏi thông thường.

        Quy tắc:
        - date: YYYY-MM-DD.
        - time: HH:MM theo giờ Việt Nam.
        - duration: số phút.
        - people: tổng số người tham dự.
        - room: mã phòng nếu có, ví dụ A201.
        - projectors: số máy chiếu cần mượn.
        - microphones: số micro cần mượn.
        - title: tiêu đề cuộc họp.
        - Nếu thiếu dữ liệu trả chuỗi rỗng hoặc số 0.
        - Không tự suy đoán ngày, giờ, số người.
        - Chuyển đổi hôm nay, ngày mai, thứ hai tới
          thành ngày cụ thể.
        - Nếu thiếu tiêu đề dùng 'Cuộc họp nội bộ'.
        - Nếu intent là chat, trả lời bằng trường answer.
        - Không tuyên bố đã đặt phòng.
        - Không tự tạo dữ liệu doanh nghiệp.
        """

        prompt = f"""
        Ngữ cảnh trước đó:
        {history}

        Yêu cầu hiện tại:
        {message}
        """

        result = self.env['gemini.service']._generate(
            prompt,
            system_prompt,
            schema
        )

        try:
            data = json.loads(result)
        except (ValueError, TypeError):
            raise UserError('Không phân tích được phản hồi Gemini.')

        if not isinstance(data, dict):
            raise UserError('Dữ liệu Gemini không hợp lệ.')

        return data

    @api.model
    def _get_rooms(self):

        rooms = self.env['phong_hop'].search(
            [], order='suc_chua asc', limit=50
        )

        states = dict(
            self.env['phong_hop']._fields['trang_thai'].selection
        )

        result = ['Danh sách phòng họp:\n']

        for room in rooms:
            result.append(
                f'• {room.ten_phong}\n'
                f'  Sức chứa: {room.suc_chua} người\n'
                f'  Vị trí: {room.vi_tri}\n'
                f'  Trạng thái: {states.get(room.trang_thai)}\n'
            )

        return '\n'.join(result)

    @api.model
    def _get_assets(self):

        assets = self.env['tai_san'].search([], limit=50)

        states = dict(
            self.env['tai_san']._fields['trang_thai'].selection
        )

        result = ['Danh sách tài sản:\n']

        for asset in assets:
            result.append(
                f'• {asset.ma_tai_san} - {asset.ten_tai_san}\n'
                f'  Trạng thái: {states.get(asset.trang_thai)}\n'
                f'  Vị trí: {asset.vi_tri or "Chưa xác định"}\n'
            )

        return '\n'.join(result)

    @api.model
    def _prepare_booking(self, data):

        people = data.get('people', 0)
        duration = data.get('duration', 0)

        missing = []

        if not data.get('date'):
            missing.append('ngày họp')

        if not data.get('time'):
            missing.append('giờ bắt đầu')

        if not duration:
            missing.append('thời lượng')

        if not people:
            missing.append('số người')

        if missing:
            return (
                'Bạn vui lòng bổ sung: ' + ', '.join(missing),
                False
            )

        if not 1 <= people <= 1000:
            raise UserError('Số người không hợp lệ.')

        if not 1 <= duration <= 1440:
            raise UserError('Thời lượng phải từ 1 đến 1440 phút.')

        try:
            local_start = datetime.strptime(
                f"{data['date']} {data['time']}",
                '%Y-%m-%d %H:%M'
            ).replace(tzinfo=VN_TZ)
        except (ValueError, TypeError):
            raise UserError('Ngày giờ không hợp lệ.')

        if local_start <= datetime.now(VN_TZ):
            return 'Bạn cần chọn thời gian trong tương lai.', False

        local_end = local_start + timedelta(minutes=duration)

        # Odoo lưu Datetime theo UTC
        start = local_start.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

        end = local_end.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

        Booking = self.env['dat_phong']

        domain = [
            ('trang_thai', 'in', ['cho_duyet', 'da_duyet']),
            ('thoi_gian_bat_dau', '<', end),
            ('thoi_gian_ket_thuc', '>', start)
        ]

        busy = Booking.sudo().search(domain)

        room_domain = [
            ('trang_thai', '=', 'hoat_dong'),
            ('suc_chua', '>=', people),
            ('id', 'not in', busy.mapped('phong_hop_id').ids)
        ]

        rooms = self.env['phong_hop'].search(
            room_domain,
            order='suc_chua asc, id asc'
        )

        if not rooms:
            return (
                'Không còn phòng phù hợp trong khung giờ này. '
                'Bạn vui lòng chọn khung giờ khác.',
                False
            )

        room_code = (data.get('room') or '').strip().upper()

        room = rooms[:1]

        if room_code:
            preferred = rooms.filtered(
                lambda r: r.ma_phong.upper() == room_code
            )

            if not preferred:
                alternatives = ', '.join(rooms.mapped('ma_phong'))

                return (
                    f'Phòng {room_code} không khả dụng. '
                    f'Các phòng phù hợp: {alternatives}.',
                    False
                )

            room = preferred[:1]

        busy_assets = busy.mapped('tai_san_ids')

        selected_assets = self.env['tai_san']

        requirements = [
            ('PRO', 'Máy chiếu', data.get('projectors', 0)),
            ('AUD', 'Micro', data.get('microphones', 0))
        ]

        for category, name, quantity in requirements:

            if not 0 <= quantity <= 100:
                raise UserError('Số lượng thiết bị không hợp lệ.')

            if not quantity:
                continue

            asset_domain = [
                ('trang_thai', '=', 'san_sang'),
                ('loai_tai_san_id.ma_loai', '=', category),
                ('id', 'not in', busy_assets.ids)
            ]

            if category == 'AUD':
                asset_domain.append(
                    ('ten_tai_san', 'ilike', 'micro')
                )

            equipment = self.env['tai_san'].search(
                asset_domain,
                limit=quantity
            )

            if len(equipment) < quantity:
                return (
                    f'Không đủ {name}. '
                    f'Hiện có {len(equipment)}/{quantity} thiết bị.',
                    False
                )

            selected_assets |= equipment

        organizer_code = self.env[
            'ir.config_parameter'
        ].sudo().get_str(
            'ai_assistant.organizer_code', ''
        )

        organizer = self.env['nhan_vien'].search([
            ('ma_dinh_danh', '=', organizer_code)
        ], limit=1)

        if not organizer:
            raise UserError(
                'Chưa cấu hình mã nhân viên tổ chức cuộc họp.'
            )

        asset_names = ', '.join(
            selected_assets.mapped('ten_tai_san')
        ) or 'Không yêu cầu'

        title = data.get('title') or 'Cuộc họp nội bộ'

        proposal = {
            'tieu_de': title,
            'phong_hop_id': room.id,
            'nguoi_to_chuc_id': organizer.id,
            'so_nguoi_du_kien': people,
            'thoi_gian_bat_dau': fields.Datetime.to_string(start),
            'thoi_gian_ket_thuc': fields.Datetime.to_string(end),
            'tai_san_ids': selected_assets.ids,
        }

        answer = (
            'Tôi đã tìm được phương án phù hợp.\n\n'
            f'Cuộc họp: {title}\n'
            f'Phòng: {room.ten_phong}\n'
            f'Vị trí: {room.vi_tri}\n'
            f'Sức chứa: {room.suc_chua} người\n'
            f'Người tổ chức: {organizer.ho_va_ten}\n'
            f'Số người dự kiến: {people}\n'
            f'Bắt đầu: {local_start:%d/%m/%Y %H:%M}\n'
            f'Kết thúc: {local_end:%d/%m/%Y %H:%M}\n'
            f'Thiết bị: {asset_names}\n\n'
            'Nhập "Xác nhận" để gửi yêu cầu đặt phòng '
            'hoặc "Hủy" để bỏ phương án.'
        )

        return answer, proposal