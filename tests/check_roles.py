from app import create_app
from app.models.user import Role

app = create_app()

with app.app_context():
    roles = Role.query.all()
    print('Available roles:')
    if roles:
        for role in roles:
            print(f'- {role.name}: {role.description}')
    else:
        print('No roles found in database')