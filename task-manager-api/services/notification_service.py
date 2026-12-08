"""Envio de notificações por e-mail. As credenciais SMTP vêm do ambiente (config.load_smtp_settings)."""
import logging
import smtplib

from config import load_smtp_settings
from utils.helpers import utc_now

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, smtp_settings=None):
        settings = smtp_settings or load_smtp_settings()
        self.notifications = []
        self.email_host = settings['SMTP_HOST']
        self.email_port = settings['SMTP_PORT']
        self.email_user = settings['SMTP_USER']
        self.email_password = settings['SMTP_PASSWORD']

    def send_email(self, to, subject, body):
        try:
            server = smtplib.SMTP(self.email_host, self.email_port)
            server.starttls()
            server.login(self.email_user, self.email_password)
            message = f"Subject: {subject}\n\n{body}"
            server.sendmail(self.email_user, to, message)
            server.quit()
            logger.info("Email de notificação enviado")
            return True
        except (smtplib.SMTPException, OSError) as error:
            logger.warning("Erro ao enviar email: %s", type(error).__name__)
            return False

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\nPrioridade: {task.priority}\nStatus: {task.status}"
        self.send_email(user.email, subject, body)
        self.notifications.append({
            'type': 'task_assigned',
            'user_id': user.id,
            'task_id': task.id,
            'timestamp': utc_now(),
        })

    def notify_task_overdue(self, user, task):
        subject = f"Task atrasada: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id):
        return [notification for notification in self.notifications if notification['user_id'] == user_id]
