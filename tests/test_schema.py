from app import create_app
from app.schemas.user_schema import UserRegisterSchema
from marshmallow import ValidationError
import traceback

app = create_app()

with app.app_context():
    # 测试数据
    test_data = {
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123',
        'confirm_password': 'password123'
    }
    
    # 创建schema实例，并设置context
    schema = UserRegisterSchema()
    schema.context['data'] = test_data
    
    try:
        # 尝试验证数据
        print("尝试验证数据...")
        result = schema.load(test_data)
        print('数据验证成功:')
        print(result)
    except ValidationError as e:
        print('数据验证失败 (ValidationError):')
        print(e.messages)
    except Exception as e:
        print(f'发生其他错误: {str(e)}')
        print("错误类型:", type(e))
        print("错误详情:")
        traceback.print_exc()