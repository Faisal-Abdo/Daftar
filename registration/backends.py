from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if not username:
            return None
        # Older accounts may share an email, so try the password against each match
        for user in UserModel.objects.filter(email__iexact=username):
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        return None
