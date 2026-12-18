import requests
from odoo import models, api
from odoo.exceptions import UserError


class GeminiService(models.AbstractModel):
    _name = 'gemini.service'
    _description = 'Dịch vụ kết nối Gemini AI'

    @api.model
    def _get_config(self):
        config = self.env['ir.config_parameter'].sudo()

        api_key = config.get_str(
            'ai_assistant.gemini_api_key', ''
        ).strip()

        model = config.get_str(
            'ai_assistant.gemini_model',
            'gemini-3.1-flash-lite'
        ).strip()

        if not api_key:
            raise UserError('Chưa cấu hình Gemini API Key!')

        if model != 'gemini-3.1-flash-lite':
            raise UserError('Model chưa được hỗ trợ!')

        return api_key, model

    @api.model
    def _generate(self, prompt, system_prompt=None, schema=None):
        api_key, model = self._get_config()

        url = (
            'https://generativelanguage.googleapis.com/'
            f'v1beta/models/{model}:generateContent'
        )

        headers = {
            'Content-Type': 'application/json',
            'x-goog-api-key': api_key
        }

        payload = {
            'contents': [
                {
                    'role': 'user',
                    'parts': [{'text': prompt}]
                }
            ],
            'generationConfig': {
                'temperature': 0.2,
                'maxOutputTokens': 2048
            }
        }

        if schema:
            payload['generationConfig'].update({
                'responseMimeType': 'application/json',
                'responseJsonSchema': schema,
                'temperature': 0.1
            })

        if system_prompt:
            payload['systemInstruction'] = {
                'parts': [{'text': system_prompt}]
            }

        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=30,
                allow_redirects=False
            )

            if response.status_code == 429:
                raise UserError(
                    'Đã vượt hạn mức Gemini API. Vui lòng thử lại sau.'
                )

            if response.status_code in (401, 403):
                raise UserError(
                    'API Key không hợp lệ hoặc không có quyền truy cập.'
                )

            if response.status_code != 200:
                raise UserError(
                    f'Gemini API trả về lỗi HTTP {response.status_code}.'
                )

            data = response.json()

            parts = data['candidates'][0]['content']['parts']

            result = ''.join(
                part.get('text', '')
                for part in parts
                if not part.get('thought')
            )

            if not result.strip():
                raise UserError('Gemini không trả về nội dung.')

            return result.strip()

        except requests.exceptions.Timeout:
            raise UserError('Gemini phản hồi quá thời gian chờ.')

        except requests.exceptions.RequestException:
            raise UserError('Không thể kết nối tới Gemini API.')

        except (KeyError, IndexError, TypeError, ValueError):
            raise UserError('Không đọc được phản hồi từ Gemini.')