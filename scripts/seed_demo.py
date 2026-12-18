from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo


if env.cr.dbname != 'hn_qtdn_demo':
    raise Exception('Chỉ được chạy trên hn_qtdn_demo!')

if env['nhan_vien'].search_count([
    ('ma_dinh_danh', '=', 'NV001')
]):
    raise Exception('Database này đã có dữ liệu mẫu!')


env.company.write({
    'name': 'TechNova Solutions',
    'email': 'contact@technova.example',
    'street': 'Tòa nhà TechNova, Cầu Giấy',
    'city': 'Hà Nội'
})

env.ref('base.user_admin').write({
    'tz': 'Asia/Ho_Chi_Minh'
})


# 1. PHÒNG BAN

department_names = [
    'Ban Giám đốc',
    'Công nghệ thông tin',
    'Kinh doanh',
    'Marketing',
    'Hành chính nhân sự',
    'Tài chính kế toán'
]

departments = []

for i, name in enumerate(department_names, 1):
    department = env['don_vi'].create({
        'ma_don_vi': f'DV{i:02d}',
        'ten_don_vi': name
    })

    departments.append(department)


# 2. CHỨC VỤ

positions = []

for i, name in enumerate([
    'Giám đốc',
    'Trưởng phòng',
    'Phó phòng',
    'Nhân viên'
], 1):

    position = env['chuc_vu'].create({
        'ma_chuc_vu': f'CV{i:02d}',
        'ten_chuc_vu': name
    })

    positions.append(position)


# 3. NHÂN VIÊN

names = [
    'Nguyễn Minh An',
    'Trần Quốc Bảo',
    'Lê Hoàng Nam',
    'Phạm Thu Hà',
    'Nguyễn Thanh Tùng',
    'Đỗ Minh Hùng',
    'Trần Anh Tuấn',
    'Nguyễn Đức Anh',
    'Lê Quang Huy',
    'Vũ Minh Khôi',
    'Phạm Hải Đăng',
    'Nguyễn Ngọc Lan',
    'Hoàng Anh Thư',
    'Đặng Thu Trang',
    'Lê Minh Châu',
    'Nguyễn Đức Long',
    'Trần Khánh Linh',
    'Đỗ Hoàng Sơn',
    'Phạm Quốc Việt',
    'Lê Thùy Dương',
    'Nguyễn Hà Anh',
    'Vũ Phương Thảo',
    'Trần Minh Đức',
    'Hoàng Gia Bảo',
    'Phạm Ngọc Mai',
    'Nguyễn Tuấn Kiệt',
    'Trần Bảo Ngọc',
    'Lê Thanh Bình',
    'Đỗ Hải Yến',
    'Nguyễn Hoàng Phúc'
]

employees = []

for i, full_name in enumerate(names, 1):

    last_name, first_name = full_name.rsplit(' ', 1)

    employee = env['nhan_vien'].create({
        'ma_dinh_danh': f'NV{i:03d}',
        'ho_ten_dem': last_name,
        'ten': first_name,
        'ngay_sinh': date(
            1985 + i % 18,
            i % 12 + 1,
            i % 27 + 1
        ),
        'que_quan': [
            'Hà Nội', 'Hải Phòng', 'Bắc Ninh',
            'Ninh Bình', 'Thanh Hóa'
        ][i % 5],
        'email': f'nv{i:03d}@technova.example',
        'so_dien_thoai': f'000000{i:04d}'
    })

    employees.append(employee)

    department = departments[(i - 1) // 5]

    if i == 1:
        position = positions[0]
    elif (i - 1) % 5 == 0:
        position = positions[1]
    elif (i - 1) % 5 == 1:
        position = positions[2]
    else:
        position = positions[3]

    env['lich_su_cong_tac'].create({
        'nhan_vien_id': employee.id,
        'don_vi_id': department.id,
        'chuc_vu_id': position.id,
        'loai_chuc_vu': 'Chính'
    })


# 4. LOẠI TÀI SẢN

categories = {}

for code, name in [
    ('LAP', 'Máy tính xách tay'),
    ('PRO', 'Máy chiếu'),
    ('AUD', 'Thiết bị âm thanh'),
    ('MON', 'Màn hình'),
    ('CAM', 'Camera hội nghị'),
    ('NET', 'Thiết bị mạng')
]:

    category = env['loai_tai_san'].search([
        ('ma_loai', '=', code)
    ], limit=1)

    if not category:
        category = env['loai_tai_san'].create({
            'ma_loai': code,
            'ten_loai': name
        })

    categories[code] = category


# 5. TÀI SẢN
# Đã có TS001, TS002, TS003 từ module.

asset_groups = [
    ('LAP', 'MacBook Air M4', 'Apple', 26990000, 5),
    ('LAP', 'ThinkPad T14', 'Lenovo', 24500000, 5),
    ('PRO', 'Máy chiếu EB-X51', 'Epson', 12500000, 4),
    ('AUD', 'Micro không dây', 'Shure', 3500000, 5),
    ('MON', 'Màn hình UltraSharp', 'Dell', 8500000, 3),
    ('CAM', 'Camera Rally', 'Logitech', 18000000, 3),
    ('NET', 'Router WiFi 6', 'Asus', 4200000, 2)
]

number = 4

for category, name, brand, price, quantity in asset_groups:

    for index in range(1, quantity + 1):

        state = 'san_sang'
        employee_id = False
        location = 'Kho thiết bị'

        if number <= 11:
            state = 'dang_su_dung'
            employee_id = employees[number - 4].id
            location = 'Văn phòng làm việc'

        elif number in (12, 17, 25):
            state = 'bao_tri'
            location = 'Phòng kỹ thuật'

        elif number == 30:
            state = 'hong'
            location = 'Kho chờ xử lý'

        env['tai_san'].create({
            'ma_tai_san': f'TS{number:03d}',
            'ten_tai_san': f'{name} - {index:02d}',
            'loai_tai_san_id': categories[category].id,
            'thuong_hieu': brand,
            'so_serial': f'TN2026{number:05d}',
            'ngay_mua': date(2025, number % 12 + 1, 10),
            'han_bao_hanh': date(2028, number % 12 + 1, 10),
            'nguyen_gia': price,
            'vi_tri': location,
            'trang_thai': state,
            'nhan_vien_id': employee_id
        })

        number += 1


# 6. PHÒNG HỌP
# Đã có A101, A201, A301, B101.

for code, name, capacity, location in [
    ('B201', 'Phòng họp B201', 20, 'Tầng 2 - Tòa B'),
    ('B301', 'Phòng họp B301', 40, 'Tầng 3 - Tòa B'),
    ('C101', 'Phòng họp C101', 6, 'Tầng 1 - Tòa C'),
    ('C201', 'Phòng hội thảo C201', 60, 'Tầng 2 - Tòa C')
]:

    env['phong_hop'].create({
        'ma_phong': code,
        'ten_phong': name,
        'suc_chua': capacity,
        'vi_tri': location,
        'trang_thai': 'hoat_dong'
    })


# 7. TẠO LỊCH HỌP

rooms = env['phong_hop'].search([
    ('trang_thai', '=', 'hoat_dong')
], order='ma_phong')

topics = [
    'Họp giao ban',
    'Báo cáo tiến độ dự án ERP',
    'Đánh giá hiệu suất nhân sự',
    'Lập kế hoạch Marketing',
    'Đào tạo nhân viên mới',
    'Đánh giá ngân sách',
    'Họp phát triển sản phẩm',
    'Triển khai hệ thống CNTT',
    'Kế hoạch kinh doanh',
    'Kiểm kê tài sản'
]

vn_tz = ZoneInfo('Asia/Ho_Chi_Minh')
today = datetime.now(vn_tz).date()

for i in range(20):

    room = rooms[i % len(rooms)]

    day = today + timedelta(days=(i // 2) - 4)

    hour = 8 if i % 2 == 0 else 14

    local_start = datetime(
        day.year, day.month, day.day,
        hour, 0, tzinfo=vn_tz
    )

    start = local_start.astimezone(
        timezone.utc
    ).replace(tzinfo=None)

    end = start + timedelta(hours=1)

    if day < today:
        state = 'hoan_thanh'
    elif i % 3 == 0:
        state = 'cho_duyet'
    else:
        state = 'da_duyet'

    organizer = employees[i % len(employees)]

    attendees = [
        employees[(i + j) % len(employees)].id
        for j in range(1, 5)
    ]

    env['dat_phong'].create({
        'tieu_de': topics[i % len(topics)],
        'phong_hop_id': room.id,
        'nguoi_to_chuc_id': organizer.id,
        'nguoi_tham_du_ids': [(6, 0, attendees)],
        'thoi_gian_bat_dau': start,
        'thoi_gian_ket_thuc': end,
        'so_nguoi_du_kien': min(10, room.suc_chua),
        'trang_thai': state,
        'noi_dung': '<p>Họp nội bộ TechNova Solutions.</p>'
    })


# 8. CẤU HÌNH AI

params = env['ir.config_parameter'].sudo()

params.set_str(
    'ai_assistant.organizer_code',
    'NV006'
)

params.set_str(
    'ai_assistant.gemini_model',
    'gemini-3.1-flash-lite'
)


# 9. KIỂM TRA VÀ LƯU DATABASE

expected = {
    'nhan_vien': 30,
    'don_vi': 6,
    'chuc_vu': 4,
    'tai_san': 30,
    'loai_tai_san': 6,
    'phong_hop': 8,
    'dat_phong': 20
}

for model, expected_count in expected.items():
    count = env[model].search_count([])

    print(f'{model}: {count}')

    if count < expected_count:
        raise Exception(f'Thiếu dữ liệu ở model {model}')

env.cr.commit()

print('Khởi tạo dữ liệu TechNova thành công!')