import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.constants import DEFAULT_ROLE, ROLE_ADMIN
from utils.helpers import utc_now

LEGACY_MD5_HASH = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        """Campos públicos do usuário; o hash da senha nunca sai daqui."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, plain_password):
        self.password = generate_password_hash(plain_password)

    def has_legacy_password_hash(self):
        """Hash MD5 sem salt gravado pela versão anterior; é convertido no próximo login."""
        return bool(self.password) and bool(LEGACY_MD5_HASH.match(self.password))

    def check_password(self, plain_password):
        if self.has_legacy_password_hash():
            legacy_hash = hashlib.md5(plain_password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_hash)
        return check_password_hash(self.password, plain_password)

    def is_admin(self):
        return self.role == ROLE_ADMIN
