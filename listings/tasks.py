from celery import shared_task
from django.core.mail import send_mail

@shared_task
def send_payment_confirmation(email, booking_id, tx_ref):
    subject = "Payment Successful"
    message = f"Your payment (tx_ref: {tx_ref}) for booking #{booking_id} was successful. Thank you!"
    send_mail(subject, message, None, [email], fail_silently=True)
