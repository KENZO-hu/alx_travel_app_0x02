from django.db import models

class Booking(models.Model):
    user_email = models.EmailField()
    listing_name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default="ETB")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.listing_name} - {self.user_email} - {self.amount} {self.currency}"

class Payment(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Completed", "Completed"),
        ("Failed", "Failed"),
    ]
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default="ETB")
    tx_ref = models.CharField(max_length=64, unique=True)  # our reference
    chapa_txn_id = models.CharField(max_length=128, blank=True)  # Chapa transaction id
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="Pending")
    checkout_url = models.URLField(blank=True)
    raw_initialize = models.JSONField(default=dict, blank=True)
    raw_verify = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.tx_ref} - {self.status} - {self.amount} {self.currency}"
