{
    'name': 'Quản lý tài sản',
    'version': '20.0.1.0.0',
    'summary': 'Quản lý tài sản và trang thiết bị doanh nghiệp',
    'author': 'Nhóm 10 - KHMT 17-01',
    'category': 'Administration',
    'license': 'LGPL-3',

    'depends': ['base', 'nhan_su', 'mail'],

    'data': [
        'security/ir.access.csv',
        'views/loai_tai_san_views.xml',
        'views/tai_san_views.xml',
        'views/menu.xml',
        'data/tai_san_data.xml',
    ],

    'application': True,
    'installable': True,
    'auto_install': False,
}