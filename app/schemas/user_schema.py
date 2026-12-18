from marshmallow import Schema, fields, validate, validates, ValidationError
from app.extensions import ma
from app.models.user import User


class UserSchema(ma.SQLAlchemyAutoSchema):
    """用户序列化模式"""
    roles = fields.List(fields.String(), dump_only=True)
    
    class Meta:
        model = User
        exclude = ('password_hash',)
        load_instance = True


class UserCreateSchema(Schema):
    """创建用户的验证模式"""
    username = fields.String(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=6))
    is_active = fields.Boolean(default=True)
    is_admin = fields.Boolean(default=False)
    roles = fields.List(fields.String(), default=['user'])
    
    @validates('username')
    def validate_username(self, value):
        if not value.isalnum():
            raise ValidationError('用户名只能包含字母和数字')


class UserUpdateSchema(Schema):
    """更新用户的验证模式"""
    username = fields.String(validate=validate.Length(min=3, max=80))
    email = fields.Email()
    password = fields.String(validate=validate.Length(min=6))
    is_active = fields.Boolean()
    is_admin = fields.Boolean()
    roles = fields.List(fields.String())
    
    @validates('username')
    def validate_username(self, value):
        if not value.isalnum():
            raise ValidationError('用户名只能包含字母和数字')


class UserRegisterSchema(Schema):
    """用户注册的验证模式"""
    username = fields.String(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=6))
    confirm_password = fields.String(required=True)
    
    @validates('username')
    def validate_username(self, value):
        if not value.isalnum():
            raise ValidationError('用户名只能包含字母和数字')
    
    @validates('confirm_password')
    def validate_confirm_password(self, value, **kwargs):
        if 'data' in kwargs and 'password' in kwargs['data']:
            if value != kwargs['data']['password']:
                raise ValidationError('两次输入的密码不匹配')
        else:
            # 获取当前正在验证的数据
            data = self.context.get('data', {})
            if data and 'password' in data and value != data['password']:
                raise ValidationError('两次输入的密码不匹配')