from django.contrib import admin
from .models import Booking, Payment
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "listing_name", "user_email", "amount", "currency", "created_at")

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "tx_ref", "status", "amount", "currency", "booking", "updated_at")
    search_fields = ("tx_ref", "chapa_txn_id")
    list_filter = ("status",)
