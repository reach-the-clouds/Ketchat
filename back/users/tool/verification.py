from django.core.cache import cache
from django.conf import settings
from django.core.mail import EmailMessage
import random
import string

def _key(email: str | None, phone: str | None) -> str:
    if email:
        return f'verify:email:{email}'
    if phone:
        return f'verify:phone:{phone}'
    raise ValueError('email or phone required')

def _generate_code(length: int = 6) -> str:
    return ''.join(random.choices(string.digits, k=length))

def send_code(email: str | None = None, phone: str | None = None, ttl: int = 600) -> dict:
    code = _generate_code()
    key = _key(email, phone)
    cache.set(key, code, timeout=ttl)
    resp = {'message': '验证码已发送，请在10分钟内完成验证'}
    # 发送邮件验证码（SMTP）
    if email:
        try:
            subject = 'Ketchat 验证码'
            body = f'您的验证码是：{code}，10分钟内有效。若非本人操作请忽略。'
            from_addr = getattr(settings, 'DEFAULT_FROM_EMAIL', getattr(settings, 'EMAIL_HOST_USER', None))
            if from_addr:
                sent = EmailMessage(subject, body, from_addr, [email]).send(fail_silently=True)
                if sent and sent > 0:
                    resp['message'] = '验证码已发送到邮箱'
                else:
                    resp['message'] = '验证码已生成（邮件发送失败）'
                    resp['debug_code'] = code
            else:
                resp['message'] = '验证码已生成（未配置发件邮箱）'
                resp['debug_code'] = code
        except Exception:
            resp['message'] = '验证码已生成（邮件发送失败）'
            resp['debug_code'] = code
    return resp

def verify_code(email: str | None = None, phone: str | None = None, code: str | None = None) -> tuple[bool, str | None]:
    if not code:
        return False, '请提供验证码'
    key = _key(email, phone)
    cached = cache.get(key)
    if not cached:
        return False, '验证码已过期或未发送'
    if str(cached) != str(code):
        return False, '验证码不正确'
    cache.set(f'{key}:verified', True, timeout=300)
    return True, None

def is_verified(email: str | None = None, phone: str | None = None) -> bool:
    key = _key(email, phone)
    return bool(cache.get(f'{key}:verified'))
