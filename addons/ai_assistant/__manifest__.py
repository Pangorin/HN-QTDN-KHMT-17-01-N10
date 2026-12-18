{
    'name': 'AI Assistant',
    'version': '20.0.1.0.0',
    'summary': 'Trợ lý AI quản lý tài sản và phòng họp',
    'author': 'Nhóm 10 - KHMT 16-01',
    'category': 'Productivity',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'web',
        'mail',
        'nhan_su',
        'quan_ly_tai_san',
        'quan_ly_phong_hop',
    ],

    'data': [
        'security/ir.access.csv',
        'views/ai_chat_views.xml',
        'views/menu.xml',
    ],

    'assets': {
    'web.assets_backend': [
        'ai_assistant/static/src/js/chatbot.js',
        'ai_assistant/static/src/xml/chatbot.xml',
        'ai_assistant/static/src/scss/chatbot.scss',
        ],
    },
    'application': True,
    'installable': True,
    'auto_install': False,
}