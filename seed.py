from app import db, app
from models import User, Word
from werkzeug.security import generate_password_hash

WORDS = [
    "APPLE", "MANGO", "WATER", "STONE", "CHAIR",
    "PLANT", "CLOUD", "RIVER", "HOUSE", "TRAIN",
    "MONEY", "SUGAR", "BRAIN", "LIGHT", "MUSIC",
    "PIZZA", "DRINK", "PAPER", "SHINE", "HONEY"
]

with app.app_context():
    db.drop_all()
    db.create_all()

    admin = User(username="admin", password=generate_password_hash("Admin@123"), is_admin=True)
    db.session.add(admin)

    for w in WORDS:
        db.session.add(Word(text=w))

    db.session.commit()
    print("✅ Database seeded successfully!")
    print("Admin Username: admin")
    print("Admin Password: Admin@123")
