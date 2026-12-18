{
    'name': 'Quản lý phòng họp',
    'version': '20.0.1.0.0',
    'summary': 'Quản lý phòng họp và lịch đặt phòng',
    'author': 'Nhóm 10 - KHMT 17-01',
    'category': 'Administration',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'mail',
        'calendar',
        'nhan_su',
        'quan_ly_tai_san',
    ],

    'data': [
        'security/ir.access.csv',
        'views/phong_hop_views.xml',
        'views/dat_phong_views.xml',
        'views/menu.xml',
        'data/phong_hop_data.xml',
    ],

    'application': True,
    'installable': True,
    'auto_install': False,
}