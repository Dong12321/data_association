from app import create_app
from app.models.user import Role
from app.extensions import db

app = create_app()

with app.app_context():
    # 检查是否已存在角色
    existing_roles = Role.query.all()
    if existing_roles:
        print('角色已存在，无需初始化')
        for role in existing_roles:
            print(f'- {role.name}: {role.description}')
    else:
        # 创建基本角色
        roles = [
            Role(name='admin', description='管理员角色'),
            Role(name='user', description='普通用户角色'),
            Role(name='guest', description='访客角色')
        ]
        
        # 添加到数据库
        try:
            db.session.add_all(roles)
            db.session.commit()
            print('角色初始化成功:')
            for role in roles:
                print(f'- {role.name}: {role.description}')
        except Exception as e:
            db.session.rollback()
            print(f'角色初始化失败: {str(e)}')