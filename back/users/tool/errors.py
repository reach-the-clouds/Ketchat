def format_serializer_error(errors: dict) -> str:
    if not errors:
        return '请求参数错误'
    if 'non_field_errors' in errors:
        v = errors['non_field_errors']
        return (v[0] if isinstance(v, list) and v else str(v))
    field_names = {
        'username': '用户名',
        'password': '密码',
        'password_confirm': '确认密码',
        'email': '邮箱',
        'phone': '手机号',
        'nickname': '昵称'
    }
    for field, messages in errors.items():
        msg = messages[0] if isinstance(messages, list) and messages else str(messages)
        return msg
    return '请求参数错误'

def make_error(message: str, **extra) -> dict:
    data = {'error': str(message)}
    if extra:
        data.update(extra)
    return data

def make_success(message: str | None = None, **data) -> dict:
    resp = {}
    if message:
        resp['message'] = message
    if data:
        resp.update(data)
    return resp
